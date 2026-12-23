
"""
Zippto Night Owl - Data Cleaning Pipeline
Mandatory Requirement M1: Data Quality
Author: Shivva Santhosh
"""

from pathlib import Path
import pandas as pd

# ==========================================================
# 1. PROJECT CONFIGURATION
# ==========================================================

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUT = ROOT / "outputs"

PROCESSED.mkdir(parents=True, exist_ok=True)
OUTPUT.mkdir(parents=True, exist_ok=True)

LAUNCH_DATE = pd.Timestamp("2026-09-28")
START_DATE = pd.Timestamp("2026-08-03")

orders = pd.read_csv(RAW / "orders.csv")
stores = pd.read_csv(RAW / "stores.csv")

audit = []

def log(issue, before, affected, after, fix):
    audit.append({
        "issue": issue,
        "rows_before": before,
        "rows_affected": affected,
        "rows_after": after,
        "fix": fix
    })

print("=" * 70)
print("ZIP PTO NIGHT OWL - DATA CLEANING PIPELINE")
print("=" * 70)

# ==========================================================
# 2. RAW DATA PROFILING
# ==========================================================

raw_count = len(orders)

raw_utc = int(
    orders["source_system"].eq("legacy_pos").sum()
)

raw_test = int(orders["is_test"].sum())

raw_refunds = int(
    orders["status"].eq("REFUNDED").sum()
)

raw_cancelled = int(
    orders["status"].eq("CANCELLED").sum()
)

raw_city_variants = orders["city"].nunique()

log(
    "Raw dataset",
    raw_count,
    0,
    raw_count,
    "Original dataset preserved"
)

print(f"Raw rows: {raw_count:,}")
print(f"Raw UTC rows: {raw_utc:,}")

# ==========================================================
# 3. REMOVE EXACT DUPLICATES
# ==========================================================

before = len(orders)

orders = orders.drop_duplicates().copy()

exact_duplicates = before - len(orders)

log(
    "Exact duplicates",
    before,
    exact_duplicates,
    len(orders),
    "Removed identical records"
)

print(f"Exact duplicates removed: {exact_duplicates:,}")

# ==========================================================
# 4. REMOVE TEST ORDERS
# ==========================================================

before = len(orders)

orders = orders.loc[~orders["is_test"]].copy()

test_removed = before - len(orders)

log(
    "Test orders",
    before,
    test_removed,
    len(orders),
    "Excluded internal test transactions"
)

print(f"Test orders removed: {test_removed:,}")

# ==========================================================
# 5. STANDARDISE CITY NAMES
# ==========================================================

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

original_city = orders["city"].copy()

orders["city"] = (
    orders["city"]
    .str.strip()
    .str.lower()
    .map(city_map)
)

assert orders["city"].notna().all(), (
    "Unrecognised city names detected"
)

city_corrected = int(
    original_city.ne(orders["city"]).sum()
)

log(
    "City spellings",
    len(orders),
    city_corrected,
    len(orders),
    "Standardised city aliases into four cities"
)

print(f"City names corrected: {city_corrected:,}")

# ==========================================================
# 6. NORMALISE TIMESTAMPS TO IST
# ==========================================================

utc_mask = orders["source_system"].eq("legacy_pos")
ist_mask = orders["source_system"].eq("app")

assert (utc_mask | ist_mask).all(), (
    "Unknown timestamp source"
)

# Parse timestamps consistently.
# UTC records require a 330-minute offset.
# App records already represent IST local time.

parsed = pd.to_datetime(
    orders["created_at"],
    format="mixed",
    utc=True,
    errors="raise"
).dt.tz_localize(None)

orders["created_at_ist"] = (
    parsed
    + pd.to_timedelta(
        utc_mask.astype(int) * 330,
        unit="m"
    )
)

assert orders["created_at_ist"].notna().all()

utc_corrected = int(utc_mask.sum())

log(
    "UTC timestamps",
    len(orders),
    utc_corrected,
    len(orders),
    "Converted legacy UTC timestamps to IST"
)

print(f"UTC timestamps corrected: {utc_corrected:,}")

# ==========================================================
# 7. REMOVE LOGICAL DUPLICATES
# ==========================================================

before = len(orders)

key = ["order_id", "status"]

repeated = orders.loc[
    orders.duplicated(subset=key, keep=False)
].copy()

# Ignore original timestamp representation and source.
# Compare the standardised business attributes instead.

business_columns = [
    col for col in orders.columns
    if col not in [
        "created_at",
        "source_system",
        "order_id",
        "status"
    ]
]

conflicts = (
    repeated.groupby(key)[business_columns]
    .nunique(dropna=False)
    .gt(1)
)

if conflicts.any().any():

    conflict_keys = (
        conflicts.loc[conflicts.any(axis=1)]
        .reset_index()[key]
    )

    conflict_records = repeated.merge(
        conflict_keys,
        on=key,
        how="inner"
    )

    conflict_records.to_csv(
        PROCESSED / "duplicate_conflicts.csv",
        index=False
    )

    raise ValueError(
        "Conflicting duplicate transactions detected. "
        "Inspect duplicate_conflicts.csv."
    )

orders = orders.drop_duplicates(
    subset=key,
    keep="first"
).copy()

logical_duplicates = before - len(orders)

total_duplicates = (
    exact_duplicates + logical_duplicates
)

log(
    "Logical duplicates",
    before,
    logical_duplicates,
    len(orders),
    "Validated business attributes and deduplicated "
    "using order_id and status"
)

print(
    f"Logical duplicates removed: "
    f"{logical_duplicates:,}"
)

print(
    f"Total duplicates removed: "
    f"{total_duplicates:,}"
)

# ==========================================================
# 8. SEPARATE AND RECONCILE REFUNDS
# ==========================================================

refunds = orders.loc[
    orders["status"].eq("REFUNDED")
].copy()

assert refunds["gmv"].le(0).all(), (
    "Unexpected positive refund amount"
)

# Refund IDs contain a -R suffix.
# Preserve original refund ID for traceability.

refunds["refund_id"] = refunds["order_id"]

refunds["order_id"] = (
    refunds["order_id"]
    .str.replace(r"-R$", "", regex=True)
)

refund_summary = (
    refunds.groupby("order_id", as_index=False)["gmv"]
    .sum()
    .rename(columns={"gmv": "refund_amount"})
)

refund_summary["refund_amount"] = (
    -refund_summary["refund_amount"]
)

refund_count = len(refunds)

log(
    "Refund rows",
    len(orders),
    refund_count,
    len(orders) - refund_count,
    "Separated negative refund rows and linked "
    "them to original order IDs"
)

print(f"Refund rows separated: {refund_count:,}")

# ==========================================================
# 9. KEEP DELIVERED ORDERS
# ==========================================================

cancelled_count = int(
    orders["status"].eq("CANCELLED").sum()
)

delivered = orders.loc[
    orders["status"].eq("DELIVERED")
].copy()

log(
    "Cancelled orders",
    len(orders) - refund_count,
    cancelled_count,
    len(delivered),
    "Excluded cancelled transactions"
)

assert delivered["order_id"].is_unique, (
    "Delivered order IDs are not unique"
)

print(f"Cancelled orders removed: {cancelled_count:,}")

# ==========================================================
# 10. ATTACH REFUNDS TO DELIVERED ORDERS
# ==========================================================

orphan_refunds = refund_summary.loc[
    ~refund_summary["order_id"].isin(
        delivered["order_id"]
    )
].copy()

orphan_refunds.to_csv(
    PROCESSED / "unmatched_refunds.csv",
    index=False
)

assert orphan_refunds.empty, (
    "Unmatched refunds detected"
)

delivered = delivered.merge(
    refund_summary,
    on="order_id",
    how="left",
    validate="one_to_one"
)

delivered["refund_amount"] = (
    delivered["refund_amount"].fillna(0)
)

delivered["net_gmv"] = (
    delivered["gmv"]
    - delivered["refund_amount"]
).round(2)

assert abs(
    delivered["refund_amount"].sum()
    - refund_summary["refund_amount"].sum()
) < 0.01, "Refund reconciliation failed"

log(
    "Refund reconciliation",
    len(delivered),
    int(delivered["refund_amount"].gt(0).sum()),
    len(delivered),
    "Attached refund amounts without increasing "
    "the delivered order count"
)

# ==========================================================
# 11. HANDLE MISSING PROMO CODES
# ==========================================================

missing_promos = int(
    delivered["promo_code"].isna().sum()
)

delivered["promo_code"] = (
    delivered["promo_code"].fillna("NO_PROMO")
)

log(
    "Missing promo codes",
    len(delivered),
    missing_promos,
    len(delivered),
    "Represented missing promo codes as NO_PROMO"
)

# ==========================================================
# 12. CREATE ANALYTICAL TIME FEATURES
# ==========================================================

delivered["hour"] = (
    delivered["created_at_ist"].dt.hour
)

delivered["order_date"] = (
    delivered["created_at_ist"].dt.date
)

# Night: 00:00 inclusive to 04:00 exclusive

delivered["is_night"] = (
    delivered["hour"].between(0, 3)
)

delivered["hour_band"] = (
    delivered["is_night"].map({
        True: "Night",
        False: "Day"
    })
)

delivered["since_launch"] = (
    delivered["created_at_ist"] >= LAUNCH_DATE
)

delivered["week"] = (
    (
        delivered["created_at_ist"].dt.normalize()
        - START_DATE
    ).dt.days // 7 + 1
)

delivered["weekday"] = (
    delivered["created_at_ist"].dt.day_name()
)

delivered["on_time"] = (
    delivered["delivered_minutes"]
    <= delivered["promised_minutes"]
)

# ==========================================================
# 13. DATA VALIDATION
# ==========================================================

assert delivered["order_id"].is_unique
assert not delivered["is_test"].any()
assert delivered["status"].eq("DELIVERED").all()
assert delivered["created_at_ist"].notna().all()
assert delivered["delivered_minutes"].notna().all()
assert delivered["promised_minutes"].notna().all()
assert delivered["gmv"].ge(0).all()
assert delivered["refund_amount"].ge(0).all()
assert delivered["city"].nunique() == 4

assert delivered["week"].between(1, 16).all()

assert len(delivered) == (
    raw_count
    - exact_duplicates
    - test_removed
    - logical_duplicates
    - refund_count
    - cancelled_count
), "Row count reconciliation failed"

# Verify city against authoritative store dimension

store_city = delivered["store_id"].map(
    stores.set_index("store_id")["city"]
)

assert store_city.eq(delivered["city"]).all(), (
    "Store and order city mismatch"
)

print("\nALL VALIDATION CHECKS PASSED")

# ==========================================================
# 14. SAVE CLEANED DATA
# ==========================================================

delivered.to_parquet(
    PROCESSED / "cleaned_orders.parquet",
    index=False
)

refunds.to_parquet(
    PROCESSED / "cleaned_refunds.parquet",
    index=False
)

audit_df = pd.DataFrame(audit)

audit_df.to_csv(
    OUTPUT / "data_quality_audit.csv",
    index=False
)

# ==========================================================
# 15. SAVE CLEANING METRICS
# ==========================================================

metrics = pd.DataFrame([{
    "raw_rows": raw_count,
    "raw_utc_rows": raw_utc,
    "raw_test_rows": raw_test,
    "raw_refund_rows": raw_refunds,
    "raw_cancelled_rows": raw_cancelled,
    "exact_duplicates_removed": exact_duplicates,
    "logical_duplicates_removed": logical_duplicates,
    "duplicate_rows_removed": total_duplicates,
    "test_rows_removed": test_removed,
    "city_variants_before": raw_city_variants,
    "city_variants_after": delivered["city"].nunique(),
    "city_rows_corrected": city_corrected,
    "utc_rows_corrected": utc_corrected,
    "refund_rows_separated": refund_count,
    "cancelled_rows_removed": cancelled_count,
    "cleaned_delivered_orders": len(delivered),
    "unmatched_refund_ids": len(orphan_refunds)
}])

metrics.to_csv(
    OUTPUT / "cleaning_metrics.csv",
    index=False
)

# ==========================================================
# 16. FINAL CLEANING REPORT
# ==========================================================

print("\n" + "=" * 70)
print("FINAL DATA CLEANING REPORT")
print("=" * 70)

print(metrics.T.to_string(header=False))

print("\nDATA QUALITY AUDIT")
print(audit_df.to_string(index=False))

print("\nCITY DISTRIBUTION")
print(delivered["city"].value_counts())

print("\nDAY VS NIGHT DISTRIBUTION")
print(delivered["hour_band"].value_counts())

print("\nPOST-LAUNCH DISTRIBUTION")
print(
    delivered.loc[delivered["since_launch"]]
    ["hour_band"].value_counts()
)

print("\nTOTAL REFUNDS RECONCILED")
print(f"INR {delivered['refund_amount'].sum():,.2f}")

print("\nOUTPUT FILES")
print("data/processed/cleaned_orders.parquet")
print("data/processed/cleaned_refunds.parquet")
print("data/processed/unmatched_refunds.csv")
print("outputs/data_quality_audit.csv")
print("outputs/cleaning_metrics.csv")

print("\n" + "=" * 70)
print("DATA CLEANING COMPLETED SUCCESSFULLY")
print("=" * 70)
