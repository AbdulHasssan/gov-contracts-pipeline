# Federal Contract Spending: Pipeline & Dashboard

An automated pipeline that cleans and validates six years of Government of Canada contract data, loads it into PostgreSQL, and feeds SQL analysis and a Power BI dashboard.

![Dashboard overview](powerbi/screenshots/overview.png)

## Why I built this

The federal government publishes every contract over $10,000, but the raw file is messy: placeholder values, impossible dates, inconsistent vendor names, and amended contracts repeated as new rows. I wanted to build something that turns that file into numbers people can trust, automatically, every time a new quarter is released.

## What I found

Covering fiscal years 2019-20 to 2024-25 ($198B across about 412,000 contracts):

- **Adding up the raw file overstates spending by about $300B.** Every amendment repeats the contract's running total, so a naive sum gives $517B instead of $216B. The pipeline keeps only the latest version of each contract.
- **Spending is concentrated.** The top 10 of about 67,000 vendors received 34% of the money, and National Defence alone accounted for 47%.
- **The 2024-25 spike is a few contracts, not a trend.** Spending jumped 68% to $58.7B, but nine shipbuilding, aircraft and pilot-training contracts made up about $39.8B of it.
- **24% of spending was sole-sourced.** Most of it is small and routine, but the Canadian Space Agency sole-sourced 81% of its spend, and one supplier received 75% of its contract money.

The full write-up for a non-technical reader is in [memo/findings.md](memo/findings.md).

## How the pipeline works

```mermaid
flowchart LR
    A[New CSV in data/inbox] --> B{Already loaded?}
    B -- yes --> S[Skip]
    B -- no --> C[Clean]
    C --> R[Rejected rows to data/rejects]
    C --> D{Quality checks}
    D -- fail --> F[Log failure, keep file in inbox]
    D -- pass --> E[Upsert into PostgreSQL]
    E --> G[Archive file + log run]
    G --> H[SQL analysis + Power BI]
```

One command runs everything: `python pipeline/run.py`

1. **Detect** new files in `data/inbox/`, skipping any already loaded (matched by a SHA-256 hash of the contents, so renaming a file doesn't fool it).
2. **Clean** in 11 steps: missing-value placeholders, empty columns, column names, dates (including year-0001 and year-9999 placeholders), numbers, vendor name standardization (103,813 spellings down to 75,236), fiscal year, and analysis flags.
3. **Deduplicate** amended contracts down to their latest version (593,691 rows to 485,461 contracts).
4. **Check** the data with 6 automated tests. Any failure stops the run before anything is loaded.
5. **Load** with an upsert, so new contracts are added, changed ones updated, and reloading the same file never creates duplicates.
6. **Log** every run (rows read, rejected, added, updated, status) in a `pipeline_runs` table.

### Data-quality checks

| Check | Why it matters |
| --- | --- |
| File has rows | Catches empty or broken downloads |
| No duplicate contracts | Confirms deduplication worked |
| Required fields filled | Every contract needs an ID, vendor, department, date and value |
| Dates within 2019-2025 | Catches parsing errors |
| Negative totals under 0.1% | A sudden rise would signal an upstream problem |
| Row count at least 90% of last load | Each release is cumulative, so a big drop means a partial file |

## SQL analysis

Seven queries in [sql/analysis/](sql/analysis/), each answering a business question:

| # | Question | Techniques |
| --- | --- | --- |
| 1 | How much was spent each year, and what caused the 2024-25 spike? | GROUP BY, aggregates |
| 2 | Which departments sole-source the most? | CASE WHEN, WHERE vs HAVING |
| 3 | How did each department's spending change year over year? | CTEs, LAG |
| 4 | What share goes to the top 10 vendors? | RANK, running totals |
| 5 | Which departments depend most on one vendor? | ROW_NUMBER, PARTITION BY |
| 6 | Which contracts grew most after they were signed? | Subqueries, COALESCE, NULLIF |
| 7 | Which contracts are unusually large for their department? | Views, JOINs |

## Dashboard

Three pages in Power BI, connected directly to PostgreSQL, with a fiscal-year filter synced across pages.

| Vendors | Departments |
| --- | --- |
| ![Vendors](powerbi/screenshots/vendors.png) | ![Departments](powerbi/screenshots/departments.png) |

## Tech stack

Python (pandas, SQLAlchemy, psycopg) · PostgreSQL · SQL · Power BI (DAX) · Git

## Run it yourself

1. Clone the repo and set up the environment:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Install PostgreSQL and create a database called `contracts`.
3. Create a `.env` file in the project root:
   ```
   DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/contracts
   ```
4. Download the contracts CSV from [search.open.canada.ca/ct](https://search.open.canada.ca/ct/) and put it in `data/inbox/`.
5. Run the pipeline: `python pipeline/run.py` (or `--watch 300` to keep checking the inbox every 5 minutes).
6. Open `powerbi/gov_contracts.pbix` and click Refresh.

## Project structure

```
pipeline/         clean.py, quality_checks.py, load.py, run.py
sql/              schema.sql + analysis/ (7 queries)
powerbi/          dashboard file + screenshots
memo/             findings write-up
data/, logs/      created at runtime (not in the repo)
```

## Notes and limitations

- Figures are only as accurate as what departments disclose.
- 2025-26 is incomplete in the source file and is excluded. When new fiscal years arrive, update the year filter in Power BI.
- Large percentage growth after award often reflects phased projects rather than overruns; the data can't tell them apart.

**Author:** Abdul Hassan · Statistics, University of Manitoba
