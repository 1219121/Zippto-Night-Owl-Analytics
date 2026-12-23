import pandas as pd
from pathlib import Path

base = Path(__file__).parent
df = pd.read_csv(base / "orders.csv", low_memory=False)

print("ORIGINAL ROWS:", len(df))

# STEP 1: Remove exact duplicates
before = len(df)
df = df.drop_duplicates().copy()

print("Exact duplicates removed:", before - len(df))

# STEP 2: Standardize city names

# Preserve original city names for auditing
df["city_original"] = df["city"]

# Remove spaces and standardize capitalization
city_clean = df["city"].astype("string").str.strip().str.lower()

# Standardize known city names
city_map = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",

    "mumbai": "Mumbai",
    "bombay": "Mumbai",

    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",

    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

# Check unrecognized cities before mapping
unknown = df.loc[
    ~city_clean.isin(city_map.keys()),
    "city_original"
]

print("\nUnknown City Names:")
print(unknown.value_counts(dropna=False))

# Apply city mapping
df["city"] = city_clean.map(city_map)

print("\nCity Names After Cleaning:")
print(df["city"].value_counts(dropna=False))

# Verify all cities were mapped
assert df["city"].notna().all(), "Unknown city found"

# STEP 3: Convert timestamps to IST
utc_mask = df["created_at"].astype(str).str.endswith("Z")

df["created_at_ist"] = pd.NaT

utc_times = pd.to_datetime(
    df.loc[utc_mask, "created_at"],
    utc=True,
    errors="raise"
).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)

local_times = pd.to_datetime(
    df.loc[~utc_mask, "created_at"],
    errors="raise"
)

df["created_at_ist"] = pd.to_datetime(
    df["created_at_ist"]
)

df.loc[utc_mask, "created_at_ist"] = utc_times
df.loc[~utc_mask, "created_at_ist"] = local_times

assert df["created_at_ist"].notna().all()

# STEP 4: Verify cross-system duplicates
# Compare business fields after city/time normalization
check_columns = [
    "customer_id", "store_id", "rider_id",
    "city", "status", "gmv", "discount",
    "delivery_fee", "promo_code",
    "promised_minutes", "delivered_minutes",
    "is_test", "created_at_ist"
]

conflicts = df.groupby("order_id")[check_columns].nunique(
    dropna=False
)

conflicting_ids = conflicts.index[
    (conflicts > 1).any(axis=1)
]

if len(conflicting_ids) > 0:
    print("Conflicting Order IDs:", len(conflicting_ids))
    print(df[df["order_id"].isin(conflicting_ids)].head(10))
    raise ValueError("Review conflicting orders before deduplication")

before = len(df)

# Keep one record per order ID
df = df.drop_duplicates(
    subset=["order_id"],
    keep="first"
).copy()

print("Cross-system duplicates removed:", before - len(df))

# STEP 5: Remove test orders
before = len(df)

df["is_test"] = df["is_test"].astype(str).str.lower()

df = df[df["is_test"] == "false"].copy()

print("Test rows removed:", before - len(df))

# STEP 6: Separate refunds and delivered orders
refunds = df[df["status"] == "REFUNDED"].copy()

delivered = df[df["status"] == "DELIVERED"].copy()

# Link refunds to their original delivered order
refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

assert refunds["original_order_id"].isin(
    delivered["order_id"]
).all(), "Unmatched refunds found"

# Refund GMV is stored as a negative amount
refund_totals = (
    refunds.groupby("original_order_id")["gmv"]
    .sum()
    .rename("refund_gmv")
)

delivered = delivered.merge(
    refund_totals,
    left_on="order_id",
    right_index=True,
    how="left"
)

delivered["refund_gmv"] = (
    delivered["refund_gmv"].fillna(0)
)

delivered["net_gmv"] = (
    delivered["gmv"] + delivered["refund_gmv"]
)

# STEP 7: Create night/day classification
delivered["hour_ist"] = delivered["created_at_ist"].dt.hour

delivered["hour_band"] = delivered["hour_ist"].apply(
    lambda hour: "Night" if 0 <= hour < 4 else "Day"
)

# STEP 8: Save cleaned datasets
delivered.to_csv(
    base / "clean_orders.csv",
    index=False
)

refunds.to_csv(
    base / "clean_refunds.csv",
    index=False
)

print("\n========== FINAL CLEANING REPORT ==========")

print("Cleaned delivered orders:", len(delivered))
print("Cleaned refund records:", len(refunds))

print("\nCities:")
print(delivered["city"].value_counts())

print("\nHour bands:")
print(delivered["hour_band"].value_counts())

print("\nCleaned datasets saved successfully!")
