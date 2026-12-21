"""
Zippto Night Owl - Data Quality Cleaning
==========================================
Documents every planted issue found in orders.csv, the fix applied, and
before/after row counts. Outputs cleaned_orders.csv for downstream analysis.

Run: python3 sql/01_clean_orders.py
"""
import pandas as pd
import json

RAW_PATH = "raw_data/orders.csv"
OUT_PATH = "clean_data/orders_clean.csv"
LOG_PATH = "clean_data/data_quality_log.json"

log = {"before_rows": None, "issues": []}

def record(issue, rows_affected, fix, note=""):
    log["issues"].append({
        "issue": issue,
        "rows_affected": int(rows_affected),
        "fix": fix,
        "note": note,
    })
    print(f"[{issue}] rows_affected={rows_affected} -> {fix}")


def main():
    df = pd.read_csv(RAW_PATH)
    log["before_rows"] = len(df)
    print(f"Loaded {len(df)} raw rows")

    # ------------------------------------------------------------------
    # ISSUE 1: City name inconsistency (13 raw strings -> 4 real cities)
    # ------------------------------------------------------------------
    city_map = {
        "Bengaluru": "Bengaluru", "bengaluru": "Bengaluru",
        "Bangalore": "Bengaluru", "BLR": "Bengaluru",
        "Mumbai": "Mumbai", "mumbai": "Mumbai", "Bombay": "Mumbai",
        "Gurugram": "Gurugram", "gurugram": "Gurugram", "Gurgaon": "Gurugram",
        "Hyderabad": "Hyderabad", "hyderabad": "Hyderabad", "Hyd": "Hyderabad",
    }
    before = df["city"].nunique()
    df["city"] = df["city"].str.strip()
    affected = (~df["city"].isin(["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"])).sum()
    df["city_clean"] = df["city"].map(city_map)
    assert df["city_clean"].isnull().sum() == 0, "Unmapped city value found!"
    record(
        "City name inconsistency",
        affected,
        f"Stripped whitespace and mapped {before} raw spelling/case/whitespace variants to 4 "
        f"canonical cities (Bengaluru, Mumbai, Gurugram, Hyderabad)",
    )

    # ------------------------------------------------------------------
    # ISSUE 2: UTC / IST timestamp mix
    # legacy_pos timestamps end in 'Z' and are true UTC.
    # app timestamps are naive and are ALREADY IST (verified: duplicate
    # order pairs show app_time - legacy_utc_time == exactly 5:30).
    # ------------------------------------------------------------------
    has_z = df["created_at"].str.endswith("Z")
    n_utc = has_z.sum()
    n_ist_naive = (~has_z).sum()

    ts_utc = pd.to_datetime(df.loc[has_z, "created_at"], utc=True)
    ts_ist_from_utc = ts_utc.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    ts_ist_naive = pd.to_datetime(df.loc[~has_z, "created_at"])

    df["created_at_ist"] = pd.NaT
    df.loc[has_z, "created_at_ist"] = ts_ist_from_utc
    df.loc[~has_z, "created_at_ist"] = ts_ist_naive
    df["created_at_ist"] = pd.to_datetime(df["created_at_ist"])

    record(
        "Mixed UTC/IST timestamps",
        n_utc,
        "legacy_pos rows (suffix 'Z', true UTC) converted to IST via Asia/Kolkata (+5:30); "
        "app rows (naive) were already IST, parsed as-is. All timestamps now in a single "
        "created_at_ist column. Critical for correctly defining the 00:00-04:00 IST night window.",
        note=f"app rows left as-is: {n_ist_naive}",
    )

    # ------------------------------------------------------------------
    # ISSUE 3: Duplicate orders (same order logged by both systems)
    # Verified: all dup pairs agree on status and gmv -> safe to drop one.
    # Keep the 'app' row when both exist (closer to source of truth / IST
    # native), else keep whichever single row exists.
    # ------------------------------------------------------------------
    dup_mask = df["order_id"].duplicated(keep=False)
    n_dup_rows = dup_mask.sum()
    n_dup_orders = df.loc[dup_mask, "order_id"].nunique()

    df["_pref"] = (df["source_system"] == "app").astype(int)
    df = df.sort_values(["order_id", "_pref"], ascending=[True, False])
    df = df.drop_duplicates(subset="order_id", keep="first").drop(columns="_pref")

    record(
        "Duplicate orders (dual-system logging)",
        n_dup_rows,
        f"{n_dup_orders} order_ids were logged by both legacy_pos and app; kept one row per "
        f"order_id (preferring the app/IST-native record), dropping {n_dup_rows - n_dup_orders} "
        f"redundant rows.",
    )

    # ------------------------------------------------------------------
    # ISSUE 4: Refunds encoded as negative GMV rows
    # negative gmv maps 1:1 onto status == REFUNDED (confirmed). Keep as
    # a flag + separate refund_amount column rather than deleting, since
    # refunds are real economic events needed for margin calc.
    # ------------------------------------------------------------------
    n_refund = (df["status"] == "REFUNDED").sum()
    assert ((df["gmv"] < 0) == (df["status"] == "REFUNDED")).all()
    df["is_refund"] = df["status"] == "REFUNDED"
    df["refund_amount"] = df["gmv"].where(df["is_refund"], 0.0)
    record(
        "Refunds stored as negative GMV rows",
        n_refund,
        "Flagged via is_refund boolean + refund_amount column (kept negative GMV rows intact "
        "for net-revenue calc, rather than deleting, since refunds are real economic events)",
    )

    # ------------------------------------------------------------------
    # ISSUE 5: Test orders
    # ------------------------------------------------------------------
    n_test = df["is_test"].sum()
    before_rows_pretest = len(df)
    df = df[~df["is_test"]].copy()
    record(
        "Test orders (QA account)",
        n_test,
        "Removed all rows with is_test=True (customer_id='C_TEST_QA', gmv=1.0) before any "
        "analysis.",
    )

    # ------------------------------------------------------------------
    # Save
    # ------------------------------------------------------------------
    df = df.drop(columns=["city"]).rename(columns={"city_clean": "city"})
    import os
    os.makedirs("clean_data", exist_ok=True)
    df.to_csv(OUT_PATH, index=False)

    log["after_rows"] = len(df)
    with open(LOG_PATH, "w") as f:
        json.dump(log, f, indent=2, default=str)

    print(f"\nBefore: {log['before_rows']} rows -> After: {log['after_rows']} rows")
    print(f"Saved cleaned data to {OUT_PATH}")
    print(f"Saved DQ log to {LOG_PATH}")


if __name__ == "__main__":
    main()
