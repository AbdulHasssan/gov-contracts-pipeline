import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# ---------- Settings ----------
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")
SCHEMA_FILE = "sql/schema.sql"

KEY_COLUMNS = ["department", "procurement_id"]

LOAD_COLUMNS = [
    "department", "procurement_id", "id", "reference_number",
    "vendor_name", "vendor_clean", "vendor_postal_code", "country_of_vendor",
    "contract_date", "fiscal_year", "start_date", "end_date",
    "description", "commodity", "commodity_code", "economic_object_code",
    "solicitation_procedure", "is_sole_source", "limited_tendering_reason",
    "number_of_bids", "instrument_type", "amendment_no",
    "original_value", "amendment_value", "total_value", "value_growth", "growth_pct",
    "negative_total", "standing_offer_number", "former_public_servant",
    "reporting_period", "comments",
]

# Columns that are codes, not quantities (stored as text in the database)
CODE_COLUMNS = ["procurement_id", "commodity_code", "economic_object_code"]


# Connect to Postgres using the URL from .env
def get_engine():
    return create_engine(DATABASE_URL)


# Create the tables from sql/schema.sql (safe to run again and again)
def create_tables(engine):
    with open(SCHEMA_FILE, encoding="utf-8") as f:
        sql = f.read()
    with engine.begin() as conn:
        conn.exec_driver_sql(sql)
    print("Tables ready")


# Turn the DataFrame into plain Python values the database understands
def prepare_rows(contracts):
    df = contracts[LOAD_COLUMNS].copy()
    for col in CODE_COLUMNS:
        if pd.api.types.is_float_dtype(df[col]):
            df[col] = df[col].astype("Int64")
        df[col] = df[col].astype("string")
    for col in ["contract_date", "start_date", "end_date"]:
        df[col] = df[col].dt.date
    df["number_of_bids"] = df["number_of_bids"].astype("Int64")
    df = df.astype(object).where(df.notna(), None)
    return df.to_dict("records")


# Insert new contracts and update changed ones (an "upsert")
def load_contracts(engine, contracts):
    rows = prepare_rows(contracts)

    columns = ", ".join(LOAD_COLUMNS)
    placeholders = ", ".join(f":{col}" for col in LOAD_COLUMNS)
    updates = ", ".join(f"{col} = EXCLUDED.{col}" for col in LOAD_COLUMNS if col not in KEY_COLUMNS)
    sql = text(f"""
        INSERT INTO contracts ({columns})
        VALUES ({placeholders})
        ON CONFLICT (department, procurement_id)
        DO UPDATE SET {updates}, loaded_at = now()
    """)

    with engine.begin() as conn:
        before = conn.execute(text("SELECT COUNT(*) FROM contracts")).scalar()
        conn.execute(sql, rows)
        after = conn.execute(text("SELECT COUNT(*) FROM contracts")).scalar()

    added = after - before
    updated = len(rows) - added
    print(f"Loaded {len(rows):,} contracts: {added:,} new, {updated:,} updated")
    return added, updated


# ---------- Run (only when this file is run directly) ----------
if __name__ == "__main__":
    from clean import (load_data, drop_columns, rename_columns, clean_dates,
                       clean_numbers, fill_missing_ids, latest_version, standardize_vendors,
                       add_fiscal_year, add_flags, split_rejects, PATH)
    from quality_checks import run_checks

    df = load_data(PATH)
    df = drop_columns(df)
    df = rename_columns(df)
    df = clean_dates(df)
    df = clean_numbers(df)
    df = fill_missing_ids(df)
    contracts = latest_version(df)
    contracts = standardize_vendors(contracts)
    contracts = add_fiscal_year(contracts)
    contracts = add_flags(contracts)
    contracts, rejects = split_rejects(contracts)
    run_checks(contracts)

    engine = get_engine()
    create_tables(engine)
    load_contracts(engine, contracts)