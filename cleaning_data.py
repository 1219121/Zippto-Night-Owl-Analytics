'''import pandas as pd
from pathlib import Path

# Load original orders data
file_path = Path(__file__).parent / "orders.csv"

df = pd.read_csv(file_path, low_memory=False)

print("========== DATA QUALITY REPORT ==========")

# 1. Total raw records
print("\n1. TOTAL RAW ROWS:")
print(len(df))

# 2. Column information
print("\n2. COLUMN NAMES:")
print(df.columns.tolist())

# 3. Duplicate records
print("\n3. EXACT DUPLICATE ROWS:")
print(df.duplicated().sum())

# 4. Missing values
print("\n4. MISSING VALUES:")
print(df.isnull().sum().to_string())

# 5. City names
if "city" in df.columns:
    print("\n5. UNIQUE CITY NAMES:")
    print(df["city"].value_counts(dropna=False).to_string())

# 6. Order status
if "status" in df.columns:
    print("\n6. ORDER STATUS:")
    print(df["status"].value_counts(dropna=False).to_string())

# 7. Timestamp source
if "source_system" in df.columns:
    print("\n7. TIMESTAMP SOURCE:")
    print(df["source_system"].value_counts(dropna=False).to_string())

# 8. Test order indicators
print("\n8. POSSIBLE TEST ORDER COLUMNS:")
print([
    col for col in df.columns
    if "test" in col.lower()
])

print("\n========== REPORT COMPLETED ==========")'''

'''import pandas as pd
from pathlib import Path

# Load dataset
file_path = Path(__file__).parent / "orders.csv"

df = pd.read_csv(file_path, low_memory=False)

print("========== DATA CLEANING AUDIT ==========")

# Total records
print("\n1. Original Rows:", len(df))

# Exact duplicates
print("\n2. Exact Duplicate Rows:")
print(df.duplicated().sum())

# Repeated order IDs
print("\n3. Repeated Order IDs:")
print(df.duplicated(subset=["order_id"]).sum())

# Check whether the same order ID has multiple statuses
status_counts = df.groupby("order_id")["status"].nunique()

print("\n4. Order IDs With Multiple Statuses:")
print((status_counts > 1).sum())

# Test orders
print("\n5. Test Order Values:")
print(df["is_test"].value_counts(dropna=False))

# Check duplicated rows by status
print("\n6. Exact Duplicates by Status:")
print(
    df.loc[df.duplicated()]
    ["status"].value_counts()
)

# Check timestamp source samples
print("\n7. Timestamp Samples:")
for source, group in df.groupby("source_system"):
    print(f"\nSource: {source}")
    print(group["created_at"].head(5).to_string(index=False))

# Refund examples
print("\n8. Refund Records:")
print(
    df.loc[df["status"] == "REFUNDED",
           ["order_id", "gmv", "discount", "created_at"]]
    .head(5)
    .to_string(index=False)
)

print("\n========== AUDIT COMPLETED ==========")'''

import pandas as pd
from pathlib import Path

path = Path(__file__).parent / "orders.csv"

df = pd.read_csv(path, low_memory=False)

print("========== VALIDATION REPORT ==========")

# Remove only exact duplicates in memory
unique_rows = df.drop_duplicates().copy()

print("\n1. Rows after exact deduplication:")
print(len(unique_rows))

# Find Order IDs that still repeat
repeated = unique_rows[
    unique_rows.duplicated("order_id", keep=False)
]

print("\n2. Repeated Order IDs remaining:")
print(repeated["order_id"].nunique())

print("\n3. Additional rows sharing an Order ID:")
print(unique_rows.duplicated("order_id").sum())

print("\n4. Sample repeated records:")
print(
    repeated.sort_values("order_id")
    .head(10)
    .to_string(index=False)
)

# Verify refund linkage
refunds = unique_rows[
    unique_rows["status"] == "REFUNDED"
].copy()

refunds["original_order_id"] = (
    refunds["order_id"]
    .str.replace(r"-R$", "", regex=True)
)

delivered = unique_rows[
    unique_rows["status"] == "DELIVERED"
]

matched = refunds["original_order_id"].isin(
    delivered["order_id"]
)

print("\n5. Refund rows:", len(refunds))
print("Refunds linked to delivered orders:", matched.sum())
print("Unmatched refunds:", (~matched).sum())

# Check UTC timestamps
utc_rows = df["created_at"].astype(str).str.endswith("Z")

print("\n6. Raw UTC-stamped rows:")
print(utc_rows.sum())

print("\n7. UTC stamps by source:")
print(
    pd.crosstab(
        df["source_system"],
        utc_rows
    )
)

print("\n========== VALIDATION COMPLETE ==========")