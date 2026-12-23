
"""
Zippto Night Owl - Unit Economics
Mandatory Requirement M2
Author: Shivva Santhosh
"""

from pathlib import Path
import pandas as pd
import numpy as np
import json

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUT = ROOT / "outputs"

# 1. Load cleaned data and business costs
orders = pd.read_parquet(
    PROCESSED / "cleaned_orders.parquet"
)

stores = pd.read_csv(RAW / "stores.csv")
rider_costs = pd.read_csv(
    RAW / "cost_rider_by_hour.csv"
)

with open(RAW / "cost_sheet.json") as f:
    costs = json.load(f)

gross_margin = costs["gross_margin_on_goods"]
packaging = costs["packaging_cost_per_order"]
night_cost = costs[
    "night_store_cost_per_store_per_night_inr"
]

launch = pd.Timestamp("2026-09-28")
end_date = pd.Timestamp("2026-11-22")

# 2. Attach hourly rider costs
orders = orders.merge(
    rider_costs,
    on="hour",
    how="left",
    validate="many_to_one"
)

assert orders["rider_cost_per_order"].notna().all()

# 3. Calculate order-level revenue and variable costs
orders["net_revenue"] = (
    gross_margin *
    (orders["gmv"] - orders["discount"])
    + orders["delivery_fee"]
)

orders["packaging_cost"] = packaging

orders["variable_margin"] = (
    orders["net_revenue"]
    - orders["rider_cost_per_order"]
    - orders["packaging_cost"]
)

orders["order_date"] = pd.to_datetime(
    orders["order_date"]
)

# 4. Identify all post-launch night orders
night_orders = orders.loc[
    orders["since_launch"] &
    orders["is_night"]
].copy()

night_stores = stores.loc[
    stores["night_enabled"],
    ["store_id", "city"]
].copy()

assert night_orders["store_id"].isin(
    night_stores["store_id"]
).all()

# 5. Create every scheduled store-night
dates = pd.DataFrame({
    "order_date": pd.date_range(
        launch, end_date, freq="D"
    )
})

store_nights = night_stores.merge(
    dates, how="cross"
)

# 6. Count delivered orders per store-night
night_counts = (
    night_orders.groupby(
        ["store_id", "order_date"]
    )
    .size()
    .reset_index(name="night_order_count")
)

store_nights = store_nights.merge(
    night_counts,
    on=["store_id", "order_date"],
    how="left",
    validate="one_to_one"
)

store_nights["night_order_count"] = (
    store_nights["night_order_count"]
    .fillna(0)
    .astype(int)
)

store_nights["fixed_night_cost"] = night_cost

store_nights["zero_order_night"] = (
    store_nights["night_order_count"].eq(0)
)

# 7. Allocate fixed cost on active nights
store_nights["cost_per_order"] = (
    night_cost /
    store_nights["night_order_count"].replace(
        0, np.nan
    )
).fillna(0)

orders = orders.merge(
    store_nights[
        ["store_id", "order_date", "cost_per_order"]
    ],
    on=["store_id", "order_date"],
    how="left",
    validate="many_to_one"
)

orders["allocated_night_cost"] = np.where(
    orders["since_launch"] & orders["is_night"],
    orders["cost_per_order"].fillna(0),
    0
)

orders.drop(columns="cost_per_order", inplace=True)

orders["contribution_margin"] = (
    orders["variable_margin"]
    - orders["allocated_night_cost"]
)

# 8. Track zero-order store-night costs separately
zero_nights = store_nights.loc[
    store_nights["zero_order_night"]
].copy()

zero_cost_by_city = (
    zero_nights.groupby("city")["fixed_night_cost"]
    .sum()
)

total_fixed_cost = store_nights[
    "fixed_night_cost"
].sum()

zero_order_cost = zero_nights[
    "fixed_night_cost"
].sum()

# Validate fixed cost reconciliation
assert np.isclose(
    orders["allocated_night_cost"].sum()
    + zero_order_cost,
    total_fixed_cost
)

# 9. Post-launch analysis
post = orders.loc[
    orders["since_launch"]
].copy()

# 10. Profitability by city and hour band
summary = (
    post.groupby(["city", "hour_band"])
    .agg(
        orders=("order_id", "size"),
        gmv=("gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        allocated_store_cost=(
            "allocated_night_cost", "sum"
        ),
        order_margin=("contribution_margin", "sum")
    )
    .reset_index()
)

summary["zero_order_store_cost"] = np.where(
    summary["hour_band"].eq("Night"),
    summary["city"].map(
        zero_cost_by_city
    ).fillna(0),
    0
)

summary["total_store_cost"] = (
    summary["allocated_store_cost"]
    + summary["zero_order_store_cost"]
)

summary["total_contribution_margin"] = (
    summary["order_margin"]
    - summary["zero_order_store_cost"]
)

summary["margin_per_order"] = (
    summary["total_contribution_margin"]
    / summary["orders"]
)

# 11. Overall night vs day profitability
overall = (
    summary.groupby("hour_band")
    .agg(
        orders=("orders", "sum"),
        gmv=("gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        store_cost=("total_store_cost", "sum"),
        total_margin=(
            "total_contribution_margin", "sum"
        )
    )
    .reset_index()
)

overall["margin_per_order"] = (
    overall["total_margin"] / overall["orders"]
)

overall["aov"] = (
    overall["gmv"] / overall["orders"]
)

# 12. Hourly profitability
hourly = (
    post.groupby(["city", "hour"])
    .agg(
        orders=("order_id", "size"),
        gmv=("gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        store_cost=("allocated_night_cost", "sum"),
        total_margin=("contribution_margin", "sum")
    )
    .reset_index()
)

# Allocate zero-order night costs equally across
# the four night hours for hourly reporting.
hourly["idle_store_cost"] = np.where(
    hourly["hour"].between(0, 3),
    hourly["city"].map(
        zero_cost_by_city
    ).fillna(0) / 4,
    0
)

hourly["total_margin"] -= hourly["idle_store_cost"]

hourly["margin_per_order"] = (
    hourly["total_margin"] / hourly["orders"]
)

# 13. Validate financial calculations
assert np.isclose(
    overall["store_cost"].sum(),
    total_fixed_cost
)

assert np.isclose(
    overall["total_margin"].sum(),
    post["variable_margin"].sum()
    - total_fixed_cost
)

assert np.isclose(
    hourly["total_margin"].sum(),
    overall["total_margin"].sum()
)

assert len(orders) == orders["order_id"].nunique()

# 14. Save analytical datasets
orders.to_parquet(
    PROCESSED / "orders_with_economics.parquet",
    index=False
)

store_nights.to_parquet(
    PROCESSED / "store_nights.parquet",
    index=False
)

summary.round(4).to_csv(
    OUTPUT / "city_profitability.csv",
    index=False
)

overall.round(4).to_csv(
    OUTPUT / "day_night_profitability.csv",
    index=False
)

hourly.round(4).to_csv(
    OUTPUT / "hourly_profitability.csv",
    index=False
)

# 15. Display business results
print("=" * 70)
print("ZIP PTO NIGHT OWL - UNIT ECONOMICS")
print("=" * 70)

print("\nNIGHT STORE OPERATIONS")
print("Night-enabled stores:", len(night_stores))
print("Total scheduled store-nights:", len(store_nights))
print("Zero-order store-nights:", len(zero_nights))
print(f"Total fixed night cost: INR {total_fixed_cost:,.2f}")
print(f"Zero-order night cost: INR {zero_order_cost:,.2f}")

print("\nDAY VS NIGHT PROFITABILITY")
print(overall.round(2).to_string(index=False))

print("\nCITY-WISE NIGHT PROFITABILITY")
city_night = summary.loc[
    summary["hour_band"].eq("Night")
].sort_values("margin_per_order")

print(
    city_night[
        ["city", "orders",
         "total_contribution_margin",
         "margin_per_order"]
    ].round(2).to_string(index=False)
)

worst = city_night.iloc[0]

print("\nLOWEST NIGHT MARGIN CITY")
print(worst["city"])
print(f"INR {worst['margin_per_order']:,.2f} per order")

night_margin = overall.loc[
    overall["hour_band"].eq("Night"),
    "margin_per_order"
].iloc[0]

print("\nBUSINESS FINDING")

if night_margin < 0:
    print("Night orders are contribution-margin negative.")
else:
    print("Night orders are contribution-margin non-negative.")

print("\nALL FINANCIAL VALIDATION CHECKS PASSED")
print("UNIT ECONOMICS COMPLETED SUCCESSFULLY")
