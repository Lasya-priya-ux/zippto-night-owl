"""
Zippto Night Owl - Unit Economics (M2)
=========================================
Builds the contribution margin waterfall per order:
  GMV -> net revenue (after discount) -> minus rider/packaging/night-store
  costs -> contribution margin
Then aggregates by hour band x city to answer: are night orders
margin-positive?

Run: python3 sql/02_unit_economics.py
"""
import pandas as pd
import json
import os

ORDERS_PATH = "clean_data/orders_clean.csv"
STORES_PATH = "raw_data/stores.csv"
RIDER_COST_PATH = "raw_data/cost_rider_by_hour.csv"
COST_SHEET_PATH = "raw_data/cost_sheet.json"
OUT_PATH = "clean_data/orders_with_margin.csv"
SUMMARY_PATH = "clean_data/margin_summary.csv"

NIGHT_HOURS = {0, 1, 2, 3}  # 00:00-03:59, i.e. the 00:00-04:00 IST window


def main():
    orders = pd.read_csv(ORDERS_PATH, parse_dates=["created_at_ist"])
    stores = pd.read_csv(STORES_PATH)
    rider_cost = pd.read_csv(RIDER_COST_PATH)
    with open(COST_SHEET_PATH) as f:
        cost_sheet = json.load(f)

    gross_margin_pct = cost_sheet["gross_margin_on_goods"]
    packaging_cost = cost_sheet["packaging_cost_per_order"]
    night_store_cost_flat = cost_sheet["night_store_cost_per_store_per_night_inr"]

    # Only DELIVERED orders count toward margin (cancelled never charged,
    # refunded orders: we still incurred rider/packaging cost but net
    # revenue is wiped out by the refund -> net revenue must subtract
    # refund_amount too)
    df = orders.copy()
    df["hour"] = df["created_at_ist"].dt.hour
    df["date"] = df["created_at_ist"].dt.date
    df["is_night"] = df["hour"].isin(NIGHT_HOURS)
    df["hour_band"] = df["is_night"].map({True: "Night (12-4am)", False: "Day"})

    # Net revenue: 22% of (GMV - discount), plus delivery fee, minus any
    # refunded amount (refund_amount is stored negative -> add it, i.e.
    # subtract the refund value)
    df["net_revenue"] = (
        gross_margin_pct * (df["gmv"] - df["discount"])
        + df["delivery_fee"]
        + df["refund_amount"]  # refund_amount <= 0, so this subtracts
    )

    # Rider cost by hour
    df = df.merge(rider_cost, on="hour", how="left")

    # Packaging cost - flat per order, applies to all non-cancelled orders
    # (cancelled orders never got packed/picked)
    df["packaging_cost"] = packaging_cost
    df.loc[df["status"] == "CANCELLED", ["rider_cost_per_order", "packaging_cost"]] = 0.0

    # Night store cost: flat 2300 per night-enabled store per calendar
    # night, spread across that store's orders that night. Join store
    # night_enabled flag.
    df = df.merge(stores[["store_id", "night_enabled"]], on="store_id", how="left")

    night_orders = df[df["is_night"] & df["night_enabled"]].copy()
    store_night_order_counts = (
        night_orders.groupby(["store_id", "date"]).size().rename("n_orders_that_night")
    )
    df = df.merge(
        store_night_order_counts, left_on=["store_id", "date"], right_index=True, how="left"
    )
    df["night_store_cost_alloc"] = 0.0
    night_mask = df["is_night"] & df["night_enabled"] & df["n_orders_that_night"].notna()
    df.loc[night_mask, "night_store_cost_alloc"] = (
        night_store_cost_flat / df.loc[night_mask, "n_orders_that_night"]
    )

    df["total_cost"] = (
        df["rider_cost_per_order"].fillna(0)
        + df["packaging_cost"].fillna(0)
        + df["night_store_cost_alloc"].fillna(0)
    )
    df["contribution_margin"] = df["net_revenue"] - df["total_cost"]

    os.makedirs("clean_data", exist_ok=True)
    df.to_csv(OUT_PATH, index=False)

    # ---- Summary by hour band x city ----
    summary = (
        df.groupby(["hour_band", "city"])
        .agg(
            n_orders=("order_id", "count"),
            total_gmv=("gmv", "sum"),
            total_net_revenue=("net_revenue", "sum"),
            total_cost=("total_cost", "sum"),
            total_margin=("contribution_margin", "sum"),
            avg_margin_per_order=("contribution_margin", "mean"),
        )
        .reset_index()
    )
    summary["margin_pct_of_net_revenue"] = (
        summary["total_margin"] / summary["total_net_revenue"] * 100
    )
    summary.to_csv(SUMMARY_PATH, index=False)

    print("=== Margin summary by hour band x city ===")
    print(summary.to_string(index=False))

    print("\n=== Margin summary by hour band only ===")
    overall = (
        df.groupby("hour_band")
        .agg(
            n_orders=("order_id", "count"),
            avg_margin_per_order=("contribution_margin", "mean"),
            total_margin=("contribution_margin", "sum"),
        )
        .reset_index()
    )
    print(overall.to_string(index=False))

    print(f"\nSaved order-level margin to {OUT_PATH}")
    print(f"Saved summary to {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
