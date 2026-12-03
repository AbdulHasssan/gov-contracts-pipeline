import pandas as pd
import random
path = "data/inbox/search_contracts_7b19d702b2d101ebe5dd56df8aedba34ca2b8cc5_en.csv"
header=pd.read_csv(path,nrows=0)

#number of columns and names of the columns
print(f"Number of columns: {len(header.columns)}")
#print(f"Columns names {list(header)}")

# #Number of rows
# ids=pd.read_csv(path,usecols=["Reference Number"])
# print(f"Number of rows: {len(ids):,}")

# #Years of data
# years=pd.read_csv(path,usecols=["Contract Year"])
# print(years["Contract Year"].value_counts().sort_index())

pd.set_option("display.max_columns",None)
sample=pd.read_csv(path,nrows=1000)
# print(sample.head())
# print((sample == "-").sum())     
random.seed(42)
rand = pd.read_csv(path, skiprows=lambda i: i > 0 and random.random() > 0.02)
print(f"Random sample rows: {len(rand):,}")
print(((rand == "-").mean() * 100).round(1))
missing = rand.replace("-", pd.NA).isna().mean() * 100
print(missing.round(1).sort_values(ascending=False))