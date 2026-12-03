"""The automated pipeline. Drop a CSV in data/inbox/, then run:

    python pipeline/run.py              process every new file in the inbox once
    python pipeline/run.py --watch 60   keep checking the inbox every 60 seconds
"""
import argparse
import hashlib
import logging
import shutil
import time
from datetime import datetime
from pathlib import Path

from sqlalchemy import text

from clean import clean_file
from load import create_tables, get_engine, load_contracts
from quality_checks import run_checks

# ---------- Settings ----------
INBOX_DIR = Path("data/inbox")
RAW_DIR = Path("data/raw")
REJECTS_DIR = Path("data/rejects")
LOG_FILE = Path("logs/pipeline.log")

log = logging.getLogger("pipeline")


# Print messages to the screen AND save them to logs/pipeline.log
def setup_logging():
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(LOG_FILE, encoding="utf-8")],
    )


# A fingerprint of the file's contents: same file = same hash, even if renamed
def file_hash(path):
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


# Hashes of every file that was already loaded successfully
def loaded_hashes(engine):
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT file_hash FROM pipeline_runs WHERE status = 'success'"))
        return {row[0] for row in rows}


# How many contracts the last successful run loaded (for the row-count check)
def last_row_count(engine):
    with engine.connect() as conn:
        return conn.execute(text(
            "SELECT rows_loaded FROM pipeline_runs WHERE status = 'success' "
            "ORDER BY run_id DESC LIMIT 1"
        )).scalar()


# Add a 'running' row to pipeline_runs and return its run_id
def start_run(engine, path, hash_):
    with engine.begin() as conn:
        return conn.execute(text(
            "INSERT INTO pipeline_runs (source_file, file_hash, status) "
            "VALUES (:file, :hash, 'running') RETURNING run_id"
        ), {"file": path.name, "hash": hash_}).scalar()


# Fill in the results of a run when it finishes (success or failed)
def finish_run(engine, run_id, **fields):
    sets = ", ".join(f"{key} = :{key}" for key in fields)
    with engine.begin() as conn:
        conn.execute(text(
            f"UPDATE pipeline_runs SET finished_at = now(), {sets} WHERE run_id = :run_id"
        ), {**fields, "run_id": run_id})


# Clean -> check -> load -> save rejects -> archive one file, logging the run
def process_file(engine, path, hash_):
    run_id = start_run(engine, path, hash_)
    log.info(f"Run {run_id}: processing {path.name}")
    try:
        contracts, rejects, rows_read = clean_file(path)
        run_checks(contracts, last_count=last_row_count(engine))
        added, updated = load_contracts(engine, contracts)

        if len(rejects) > 0:
            REJECTS_DIR.mkdir(parents=True, exist_ok=True)
            rejects.to_csv(REJECTS_DIR / f"rejects_run{run_id}.csv", index=False)

        RAW_DIR.mkdir(parents=True, exist_ok=True)
        archived = RAW_DIR / f"{datetime.now():%Y-%m-%d}_{path.name}"
        shutil.move(path, archived)

        finish_run(engine, run_id, status="success", rows_read=rows_read,
                   rows_rejected=len(rejects), rows_loaded=len(contracts),
                   rows_added=added, rows_updated=updated)
        log.info(f"Run {run_id}: SUCCESS - {added:,} new, {updated:,} updated, "
                 f"{len(rejects):,} rejected, file moved to {archived}")

    except Exception as e:
        finish_run(engine, run_id, status="failed", message=str(e)[:1000])
        log.exception(f"Run {run_id}: FAILED - {e}. File left in the inbox.")


# Look for new CSVs in the inbox and process each one
def process_inbox(engine):
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    done = loaded_hashes(engine)
    files = sorted(INBOX_DIR.glob("*.csv"))
    if not files:
        log.info("No files in the inbox")
    for path in files:
        hash_ = file_hash(path)
        if hash_ in done:
            log.info(f"Skipping {path.name}: this exact file was already loaded")
            continue
        process_file(engine, path, hash_)


# ---------- Run ----------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Gov contracts pipeline")
    parser.add_argument("--watch", type=int, metavar="SECONDS",
                        help="keep checking the inbox every N seconds")
    args = parser.parse_args()

    setup_logging()
    engine = get_engine()
    create_tables(engine)

    if args.watch:
        log.info(f"Watching {INBOX_DIR} every {args.watch}s (Ctrl+C to stop)")
        try:
            while True:
                process_inbox(engine)
                time.sleep(args.watch)
        except KeyboardInterrupt:
            log.info("Stopped watching")
    else:
        process_inbox(engine)