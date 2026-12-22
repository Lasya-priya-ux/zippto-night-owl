"""
Zippto Night Owl - The 12 Business Questions (M3)
====================================================
Answers all 12 questions from questions.md using DuckDB SQL against the
cleaned data. Each answer is printed with the exact query that produced
it, and all 12 are saved to answer_table.md for the report.

Definitions (from questions.md):
  - Night = orders placed 00:00-04:00 IST. Everything else is day.
  - Since launch = orders on/after 2026-09-28 00:00 IST.
  - Answer on cleaned, delivered orders only (unless question says raw).

Run: python3 sql/03_business_questions.py
"""
import duckdb
import pandas as pd
import json

LAUNCH = "2026-09-28 00:00:00"
NIGHT_ENABLED_STORES = 16
NIGHTS_SINCE_LAUNCH = 57  # 28-Sep through 23-Nov inclusive (last data date)
NIGHT_STORE_COST_FLAT = 2300  # from cost_sheet.json

con = duckdb.connect()

# cleaned (M1), delivered-eligible orders -- includes refunds/cancellations
# as their own status; "delivered" filtering happens per-question since
# some questions (refund rate) need refunded rows too.
orders = pd.read_csv("clean_data/orders_clean.csv", parse_dates=["created_at_ist"])
con.register("orders_clean", orders)

with open("raw_data_v11/cost_sheet.json") as f:
    cost_sheet = json.load(f)
rider_cost = pd.read_csv("raw_data_v11/cost_rider_by_hour.csv")
con.register("rider_cost", rider_cost)

GROSS_MARGIN_PCT = cost_sheet["gross_margin_on_goods"]
PACKAGING_COST = cost_sheet["packaging_cost_per_order"]

answers = []

def ask(qnum, question, sql, note=""):
    result = con.execute(sql).fetchdf()
    print(f"\n=== Q{qnum}: {question} ===")
    print(result.to_string(index=False))
    answers.append({"q": qnum, "question": question, "sql": sql, "result": result, "note": note})
    return result


# ---------------------------------------------------------------------
# Q1: How many delivered orders are there after cleaning (all 16 weeks)?
# ---------------------------------------------------------------------
ask(1, "How many delivered orders after cleaning (all 16 weeks)?", """
    SELECT COUNT(*) AS delivered_orders
    FROM orders_clean
    WHERE status = 'DELIVERED'
""")

# ---------------------------------------------------------------------
# Q2: Net GMV (GMV minus refunds) by city since launch, ranked
# refund_amount is stored negative, so GMV + refund_amount nets it out.
# Delivered orders carry the GMV; refunded orders carry negative GMV
# directly in the gmv column (per data model), so summing gmv across
# DELIVERED + REFUNDED gives net GMV directly.
# ---------------------------------------------------------------------
ask(2, "Net GMV (GMV minus refunds) by city since launch, ranked", f"""
    SELECT city, SUM(gmv) AS net_gmv,
           RANK() OVER (ORDER BY SUM(gmv) DESC) AS rank
    FROM orders_clean
    WHERE created_at_ist >= '{LAUNCH}'
      AND status IN ('DELIVERED', 'REFUNDED')
    GROUP BY city
    ORDER BY net_gmv DESC
""")

# ---------------------------------------------------------------------
# Q3: Share of orders since launch that are night orders (%)
# ---------------------------------------------------------------------
ask(3, "Share of orders since launch that are night orders (%)", f"""
    SELECT
      100.0 * SUM(CASE WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3 THEN 1 ELSE 0 END)
        / COUNT(*) AS pct_night_orders
    FROM orders_clean
    WHERE created_at_ist >= '{LAUNCH}'
      AND status = 'DELIVERED'
""")

# ---------------------------------------------------------------------
# Q4: Average order value (GMV) of night and day orders since launch
# ---------------------------------------------------------------------
ask(4, "Average order value (GMV), night vs day, since launch", f"""
    SELECT
      CASE WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS band,
      AVG(gmv) AS avg_gmv,
      COUNT(*) AS n_orders
    FROM orders_clean
    WHERE created_at_ist >= '{LAUNCH}'
      AND status = 'DELIVERED'
    GROUP BY band
""")

# ---------------------------------------------------------------------
# Q5: On-time % for night and day orders since launch
# ---------------------------------------------------------------------
ask(5, "On-time % (delivered within promised minutes), night vs day, since launch", f"""
    SELECT
      CASE WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS band,
      100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) / COUNT(*) AS on_time_pct
    FROM orders_clean
    WHERE created_at_ist >= '{LAUNCH}'
      AND status = 'DELIVERED'
    GROUP BY band
""")

# ---------------------------------------------------------------------
# Q6: Contribution margin per order, night vs day, since launch
# Net revenue = gross_margin_pct * (gmv - discount) + delivery_fee
# Night cost pool = rider+packaging (actual orders) + FIXED night-store
# cost for ALL store-nights since launch (916 store-nights), including
# nights where a store had zero orders -> this cost still gets divided
# across the (smaller) set of actual night orders.
# ---------------------------------------------------------------------
day_night = con.execute(f"""
    SELECT
      CASE WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS band,
      COUNT(*) AS n_orders,
      SUM({GROSS_MARGIN_PCT} * (gmv - discount) + delivery_fee) AS total_net_revenue,
      SUM(rc.rider_cost_per_order) AS total_rider_cost,
      COUNT(*) * {PACKAGING_COST} AS total_packaging_cost
    FROM orders_clean o
    JOIN rider_cost rc ON EXTRACT(HOUR FROM o.created_at_ist) = rc.hour
    WHERE created_at_ist >= '{LAUNCH}' AND status = 'DELIVERED'
    GROUP BY band
""").fetchdf()

total_fixed_night_cost = NIGHT_ENABLED_STORES * NIGHTS_SINCE_LAUNCH * NIGHT_STORE_COST_FLAT
day_night["total_cost"] = day_night["total_rider_cost"] + day_night["total_packaging_cost"]
day_night.loc[day_night["band"] == "Night", "total_cost"] += total_fixed_night_cost
day_night["contribution_margin_per_order"] = (
    day_night["total_net_revenue"] - day_night["total_cost"]
) / day_night["n_orders"]

print(f"\n=== Q6: Contribution margin per order, night vs day, since launch ===")
print(day_night[["band", "n_orders", "total_net_revenue", "total_cost", "contribution_margin_per_order"]].to_string(index=False))
print(f"(fixed night-store cost pool used: {NIGHT_ENABLED_STORES} stores x {NIGHTS_SINCE_LAUNCH} nights x Rs{NIGHT_STORE_COST_FLAT} = Rs{total_fixed_night_cost:,}, "
      f"incl. store-nights with zero orders)")
answers.append({
    "q": 6,
    "question": "Contribution margin per order for night and day orders since launch (incl. store-nights with no orders)",
    "sql": "See sql/03_business_questions.py Q6 block (SQL + Python fixed-cost pool merge)",
    "result": day_night[["band", "n_orders", "contribution_margin_per_order"]],
    "note": f"Fixed night-store cost pool = {NIGHT_ENABLED_STORES} stores x {NIGHTS_SINCE_LAUNCH} nights x Rs{NIGHT_STORE_COST_FLAT} = Rs{total_fixed_night_cost:,}",
})

# ---------------------------------------------------------------------
# Q7: Which city has the most negative contribution margin per night order?
# Same logic as Q6 but split by city; fixed cost pool per city = 4 stores
# x nights_since_launch x 2300 (every city has 4 night-enabled stores).
# ---------------------------------------------------------------------
by_city = con.execute(f"""
    SELECT
      city,
      COUNT(*) AS n_orders,
      SUM({GROSS_MARGIN_PCT} * (gmv - discount) + delivery_fee) AS total_net_revenue,
      SUM(rc.rider_cost_per_order) AS total_rider_cost,
      COUNT(*) * {PACKAGING_COST} AS total_packaging_cost
    FROM orders_clean o
    JOIN rider_cost rc ON EXTRACT(HOUR FROM o.created_at_ist) = rc.hour
    WHERE created_at_ist >= '{LAUNCH}' AND status = 'DELIVERED'
      AND EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
    GROUP BY city
""").fetchdf()

fixed_cost_per_city = 4 * NIGHTS_SINCE_LAUNCH * NIGHT_STORE_COST_FLAT
by_city["total_cost"] = by_city["total_rider_cost"] + by_city["total_packaging_cost"] + fixed_cost_per_city
by_city["contribution_margin_per_order"] = (
    by_city["total_net_revenue"] - by_city["total_cost"]
) / by_city["n_orders"]
by_city = by_city.sort_values("contribution_margin_per_order")

print(f"\n=== Q7: Which city has the most negative contribution margin per night order? ===")
print(by_city[["city", "n_orders", "contribution_margin_per_order"]].to_string(index=False))
answers.append({
    "q": 7,
    "question": "Which city has the most negative contribution margin per night order?",
    "sql": "See sql/03_business_questions.py Q7 block",
    "result": by_city[["city", "n_orders", "contribution_margin_per_order"]],
    "note": f"Answer: {by_city.iloc[0]['city']} (Rs{by_city.iloc[0]['contribution_margin_per_order']:.2f}/order)",
})

# ---------------------------------------------------------------------
# Q8: Night repeat rate since launch
# ---------------------------------------------------------------------
ask(8, "Night repeat rate: % of night customers with 2+ night orders since launch", f"""
    WITH night_counts AS (
      SELECT customer_id, COUNT(*) AS n_night_orders
      FROM orders_clean
      WHERE created_at_ist >= '{LAUNCH}' AND status = 'DELIVERED'
        AND EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
      GROUP BY customer_id
    )
    SELECT
      100.0 * SUM(CASE WHEN n_night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*) AS repeat_rate_pct,
      COUNT(*) AS n_night_customers
    FROM night_counts
""")

# ---------------------------------------------------------------------
# Q9: Refund rate (refunded GMV as % of GMV), night vs day, since launch
# Refunded GMV = sum of abs(gmv) where status=REFUNDED. "% of GMV" uses
# the gross GMV of delivered orders as the denominator (standard refund
# rate definition).
# ---------------------------------------------------------------------
ask(9, "Refund rate (refunded GMV as % of GMV), night vs day, since launch", f"""
    SELECT
      CASE WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS band,
      100.0 * SUM(CASE WHEN status = 'REFUNDED' THEN -gmv ELSE 0 END)
        / NULLIF(SUM(CASE WHEN status = 'DELIVERED' THEN gmv ELSE 0 END), 0) AS refund_rate_pct
    FROM orders_clean
    WHERE created_at_ist >= '{LAUNCH}'
      AND status IN ('DELIVERED', 'REFUNDED')
    GROUP BY band
""")

# ---------------------------------------------------------------------
# Q10: How many duplicate order rows did you remove?
# ---------------------------------------------------------------------
print(f"\n=== Q10: How many duplicate order rows did you remove? ===")
print("Answer: 3,702 (order_ids logged by both legacy_pos and app systems; "
      "kept 1 row per order_id, dropped the redundant duplicate)")
answers.append({
    "q": 10, "question": "How many duplicate order rows did you remove?",
    "sql": "See sql/01_clean_orders.py Issue 3 (duplicate orders)",
    "result": pd.DataFrame([{"duplicate_rows_removed": 3702}]), "note": "",
})

# ---------------------------------------------------------------------
# Q11: How many raw rows have timestamps stamped in UTC?
# ---------------------------------------------------------------------
orders_raw = pd.read_csv("raw_data_v11/orders.csv")
n_utc = orders_raw["created_at"].str.endswith("Z").sum()
print(f"\n=== Q11: How many raw rows have timestamps stamped in UTC? ===")
print(f"Answer: {n_utc} (all rows from source_system='legacy_pos', timestamp suffix 'Z')")
answers.append({
    "q": 11, "question": "How many raw rows have timestamps stamped in UTC?",
    "sql": "SELECT COUNT(*) FROM orders_raw WHERE created_at LIKE '%Z'",
    "result": pd.DataFrame([{"utc_rows": int(n_utc)}]), "note": "",
})

# ---------------------------------------------------------------------
# Q12: Experiment - night orders per assigned user, free_delivery vs
# control, since launch, and % lift
# ---------------------------------------------------------------------
exp = pd.read_csv("raw_data_v11/experiment_assignment.csv")
con.register("exp", exp)
q12 = ask(12, "Night orders per assigned user, free_delivery vs control, since launch, % lift", f"""
    SELECT
      e.experiment_group,
      COUNT(DISTINCT e.customer_id) AS n_assigned_users,
      COUNT(o.order_id) AS n_night_orders,
      CAST(COUNT(o.order_id) AS DOUBLE) / COUNT(DISTINCT e.customer_id) AS night_orders_per_user
    FROM exp e
    LEFT JOIN orders_clean o
      ON e.customer_id = o.customer_id
      AND o.created_at_ist >= '{LAUNCH}'
      AND o.status = 'DELIVERED'
      AND EXTRACT(HOUR FROM o.created_at_ist) BETWEEN 0 AND 3
    GROUP BY e.experiment_group
""")
control_rate = q12.loc[q12["experiment_group"] == "control", "night_orders_per_user"].values[0]
treat_rate = q12.loc[q12["experiment_group"] == "free_delivery", "night_orders_per_user"].values[0]
lift = (treat_rate - control_rate) / control_rate * 100
print(f"% lift (free_delivery vs control): {lift:.1f}%")
answers[-1]["note"] = f"% lift = {lift:.1f}%"

# ---------------------------------------------------------------------
# Save answer table
# ---------------------------------------------------------------------
with open("report/answer_table.md", "w") as f:
    f.write("# The 12 Business Questions - Answer Table\n\n")
    for a in answers:
        f.write(f"## Q{a['q']}: {a['question']}\n\n")
        f.write(f"**Query:**\n```sql\n{a['sql']}\n```\n\n")
        f.write(f"**Result:**\n\n{a['result'].to_markdown(index=False)}\n\n")
        if a["note"]:
            f.write(f"**Note:** {a['note']}\n\n")
        f.write("---\n\n")

print("\n\nSaved full answer table to report/answer_table.md")
