import pandas as pd
path = "data/inbox/search_contracts_7b19d702b2d101ebe5dd56df8aedba34ca2b8cc5_en.csv"

#Cleaning data

#Handling missing data
def load_data(path):
    df=pd.read_csv(path,low_memory=False)
    df=df.replace("-",pd.NA)
    return df



#Removing empty columns

DROP_COLUMNS = [
    "Total Contract Value.1",
    "Original Contract Value.1",
    "Amendment Value",
    "Trade Agreement Exceptions",
    "Socio-Economic Indicator",
    "Agreement Type",
]

def drop_columns(df):
    df=df.drop(columns=DROP_COLUMNS)
    return df

#Renaming for database

def rename_columns(df):
    df.columns=(df.columns.str.lower().str.replace(r"[^a-z0-9]+", "_", regex=True).str.strip("_"))
    df=df.rename(columns=RENAME_COLUMNS)
    return df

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


#Cleaning dates
DATE_COLUMNS = ["contract_date", "start_date", "end_date"]
NUMBER_COLUMNS = [
    "total_value", "original_value", "amendment_value",
    "aggregate_total", "number_of_bids", "amendment_no", "procurement_count",
]

def clean_dates(df):
    for col in DATE_COLUMNS:
        df[col] = pd.to_datetime(df[col].str[:10], format="%Y-%m-%d", errors="coerce")

        bad = (df[col] < "1990-01-01") | (df[col] > "2050-12-31")
        print(f"{col}: {bad.sum():,} dates outside 1990-2050 set to missing")
        df.loc[bad, col] = pd.NaT
    return df

def clean_numbers(df):
    for col in NUMBER_COLUMNS:
        before = df[col].notna().sum()
        df[col] = pd.to_numeric(df[col], errors="coerce")
        after = df[col].notna().sum()
        print(f"{col}: {before - after:,} values couldn't be read as numbers")
    return df

def latest_version(df):
    df = df.sort_values(["department", "procurement_id", "amendment_no"])
    contracts = df.drop_duplicates(subset=["department", "procurement_id"], keep="last")
    print(f"{len(df):,} rows -> {len(contracts):,} contracts")
    return contracts

df=load_data(path)
df=drop_columns(df)
df=rename_columns(df)
df=clean_dates(df)
df = clean_numbers(df)
print(df[NUMBER_COLUMNS].dtypes)
print(df[NUMBER_COLUMNS].describe())

pd.set_option("display.float_format", "{:,.2f}".format)
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

cols = ["vendor_name", "department", "contract_date", "total_value", "original_value", "amendment_value", "description"]

print(f"Negative totals: {(df['total_value'] < 0).sum():,}")
print(df[df["total_value"] < 0][cols].head(10))

print("\nTop 5 biggest contracts:")
print(df.nlargest(5, "total_value")[cols])

print(f"Duplicate ids: {df['id'].duplicated().sum():,}")

contracts = latest_version(df)
print(f"Spend, all rows:        ${df['total_value'].sum():,.0f}")
print(f"Spend, latest versions: ${contracts['total_value'].sum():,.0f}")