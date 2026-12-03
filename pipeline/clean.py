import pandas as pd

# ---------- Settings ----------
pd.set_option("display.float_format", "{:,.2f}".format)
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

PATH = "data/inbox/search_contracts_7b19d702b2d101ebe5dd56df8aedba34ca2b8cc5_en.csv"

DROP_COLUMNS = [
    "Total Contract Value.1",
    "Original Contract Value.1",
    "Amendment Value",
    "Trade Agreement Exceptions",
    "Socio-Economic Indicator",
    "Agreement Type",
]

RENAME_COLUMNS = {
    "procurement_identification_number": "procurement_id",
    "description_of_work_english": "description",
    "contract_period_start_date": "start_date",
    "contract_period_end_date_or_delivery_date": "end_date",
    "total_contract_value": "total_value",
    "original_contract_value": "original_value",
    "contract_amendment_value": "amendment_value",
    "comments_english": "comments",
    "additional_comments_english": "additional_comments",
    "indigenous_business_excluding_psib_formerly_psab_incidental_indicator": "indigenous_business",
    "minister_s_office_contracts": "ministers_office",
    "standing_offer_or_supply_arrangement_number": "standing_offer_number",
    "section_6_government_contracts_regulations_exceptions": "section_6_exception",
    "procurement_strategy_for_indigenous_business": "psib",
    "organization": "department",
}

DATE_COLUMNS = ["contract_date", "start_date", "end_date"]

NUMBER_COLUMNS = [
    "total_value", "original_value", "amendment_value",
    "aggregate_total", "number_of_bids", "amendment_no", "procurement_count",
]

REQUIRED_COLUMNS = ["id", "procurement_id", "vendor_name", "department", "contract_date", "total_value"]

VENDOR_SUFFIXES = r"(\s+(INCORPORATED|INC|LIMITED|LIMITEE|LTD|LTEE|CORPORATION|CORP|COMPANY|CO|LLC|LLP|ULC|LP))+$"


# ---------- Cleaning functions ----------

# Read the CSV and turn '-' placeholders into real missing values
def load_data(path):
    df = pd.read_csv(path, na_values="-", low_memory=False)
    return df


# Remove columns that are empty or almost empty
def drop_columns(df):
    df = df.drop(columns=DROP_COLUMNS)
    return df


# Make column names snake_case, then shorten the long ones
def rename_columns(df):
    df.columns = (
        df.columns.str.lower()
        .str.replace(r"[^a-z0-9]+", "_", regex=True)
        .str.strip("_")
    )
    df = df.rename(columns=RENAME_COLUMNS)
    return df


# Convert text dates to real dates; impossible dates become missing
def clean_dates(df):
    for col in DATE_COLUMNS:
        df[col] = pd.to_datetime(df[col].str[:10], format="%Y-%m-%d", errors="coerce")
        bad = (df[col] < "1990-01-01") | (df[col] > "2050-12-31")
        print(f"{col}: {bad.sum():,} dates outside 1990-2050 set to missing")
        df.loc[bad, col] = pd.NaT
    return df


# Convert number columns stored as text into real numbers
def clean_numbers(df):
    for col in NUMBER_COLUMNS:
        before = df[col].notna().sum()
        df[col] = pd.to_numeric(df[col], errors="coerce")
        after = df[col].notna().sum()
        print(f"{col}: {before - after:,} values couldn't be read as numbers")
    return df


# Rows with no procurement ID can't be linked to amendments, so each one
# becomes its own contract, keyed by its reference number
def fill_missing_ids(df):
    missing = df["procurement_id"].isna()
    print(f"procurement_id: {missing.sum():,} missing, filled with reference_number")
    df.loc[missing, "procurement_id"] = df.loc[missing, "reference_number"]
    return df


# One row per contract: keep the highest amendment number
def latest_version(df):
    df = df.sort_values(
        ["department", "procurement_id", "amendment_no", "reporting_period"],
        kind="stable",
    )
    contracts = df.drop_duplicates(subset=["department", "procurement_id"], keep="last")
    print(f"{len(df):,} rows -> {len(contracts):,} contracts")
    return contracts


# Make one clean vendor name so spelling variants count as the same vendor
def standardize_vendors(df):
    df["vendor_clean"] = (
        df["vendor_name"].str.upper()
        .str.normalize("NFKD").str.encode("ascii", "ignore").str.decode("ascii")
        .str.replace("&", " AND ", regex=False)
        .str.replace(r"[^\w\s]", " ", regex=True)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
        .str.replace(r"\bJOINT VENTURE\b", "JV", regex=True)
        .str.replace(VENDOR_SUFFIXES, "", regex=True)
        .str.strip()
    )
    before = df["vendor_name"].nunique()
    after = df["vendor_clean"].nunique()
    print(f"Vendors: {before:,} spellings -> {after:,} after cleaning")
    return df


# Federal fiscal year runs Apr 1 - Mar 31, e.g. 2023-05-10 -> "2023-24"
def add_fiscal_year(df):
    year = df["contract_date"].dt.year
    month = df["contract_date"].dt.month
    start_year = year.where(month >= 4, year - 1)
    df["fiscal_year"] = start_year.astype(str) + "-" + (start_year + 1).astype(str).str[-2:]
    return df


# Columns the business questions need: sole-sourcing, growth after award, red flags
def add_flags(df):
    df["is_sole_source"] = df["solicitation_procedure"].isin(
        ["Non-Competitive", "Advance Contract Award Notice"]
    )
    df["value_growth"] = df["total_value"] - df["original_value"]
    df["growth_pct"] = (df["value_growth"] / df["original_value"]).where(df["original_value"] > 0)
    df["negative_total"] = df["total_value"] < 0
    return df


# Rows missing a required field are set aside instead of loaded
def split_rejects(df):
    missing = df[REQUIRED_COLUMNS].isna().any(axis=1)
    rejects = df[missing]
    good = df[~missing]
    print(f"Rejected {len(rejects):,} rows missing a required field")
    return good, rejects


# Run every cleaning step on one file, in order
def clean_file(path):
    df = load_data(path)
    rows_read = len(df)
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
    return contracts, rejects, rows_read


# ---------- Run (only when this file is run directly) ----------
if __name__ == "__main__":
    contracts, rejects, rows_read = clean_file(PATH)