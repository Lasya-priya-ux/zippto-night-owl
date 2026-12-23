"""
Zippto Night Owl - Experiment Readout (M4)
=============================================
Free delivery vs control for the night-order experiment, since launch
(2026-09-28). Covers:
  1. Randomization check (pre-period balance + demographic balance)
  2. Effect on conversion (any night order), frequency (orders/user),
     AOV, and margin -- with significance + confidence intervals
  3. Novelty effect over the weeks since launch

Run: python3 sql/04_experiment_analysis.py
"""
import pandas as pd
import numpy as np
from scipy import stats
import json

LAUNCH = pd.Timestamp("2026-09-28")
NIGHT_HOURS = {0, 1, 2, 3}

orders = pd.read_csv("clean_data/orders_clean.csv", parse_dates=["created_at_ist"])
exp = pd.read_csv("raw_data_v11/experiment_assignment.csv", parse_dates=["assigned_at"])
cust = pd.read_csv("raw_data_v11/customers.csv", parse_dates=["signup_date"])
rider_cost = pd.read_csv("raw_data_v11/cost_rider_by_hour.csv")
with open("raw_data_v11/cost_sheet.json") as f:
    cost_sheet = json.load(f)
GROSS_MARGIN_PCT = cost_sheet["gross_margin_on_goods"]
PACKAGING_COST = cost_sheet["packaging_cost_per_order"]

orders["hour"] = orders["created_at_ist"].dt.hour
orders["is_night"] = orders["hour"].isin(NIGHT_HOURS)
orders_delivered = orders[orders["status"] == "DELIVERED"].copy()

report_lines = []
def log(s=""):
    print(s)
    report_lines.append(s)

# ======================================================================
# 1. RANDOMIZATION CHECK
# ======================================================================
log("=" * 70)
log("1. RANDOMIZATION CHECK")
log("=" * 70)

# 1a. City balance
city_balance = pd.crosstab(exp["experiment_group"], cust.set_index("customer_id").loc[exp["customer_id"], "city"].values, normalize="index") * 100
log("\nCity distribution by group (%):")
log(city_balance.round(2).to_string())
chi2, p_city, _, _ = stats.chi2_contingency(
    pd.crosstab(exp["experiment_group"], cust.set_index("customer_id").loc[exp["customer_id"], "city"].values)
)
log(f"Chi-square test for city balance: p={p_city:.4f} ({'balanced' if p_city > 0.05 else 'IMBALANCED'})")

# 1b. Tenure balance (days between signup and launch)
exp_cust = exp.merge(cust, on="customer_id")
exp_cust["tenure_days"] = (LAUNCH - exp_cust["signup_date"]).dt.days
tenure_fd = exp_cust.loc[exp_cust["experiment_group"] == "free_delivery", "tenure_days"]
tenure_ctrl = exp_cust.loc[exp_cust["experiment_group"] == "control", "tenure_days"]
t_stat, p_tenure = stats.ttest_ind(tenure_fd, tenure_ctrl, equal_var=False)
log(f"\nTenure at launch (days since signup): free_delivery mean={tenure_fd.mean():.1f}, "
    f"control mean={tenure_ctrl.mean():.1f}, t-test p={p_tenure:.4f} "
    f"({'balanced' if p_tenure > 0.05 else 'IMBALANCED'})")

# 1c. Pre-period behavior (orders BEFORE launch) - the real randomization
# check: if assignment is random, pre-period order count/AOV should be
# statistically identical between groups (since they hadn't been treated
# yet).
pre_period = orders_delivered[orders_delivered["created_at_ist"] < LAUNCH]
pre_agg = pre_period.groupby("customer_id").agg(
    pre_orders=("order_id", "count"), pre_gmv=("gmv", "mean")
).reset_index()
exp_pre = exp.merge(pre_agg, on="customer_id", how="left").fillna({"pre_orders": 0, "pre_gmv": 0})

pre_orders_fd = exp_pre.loc[exp_pre["experiment_group"] == "free_delivery", "pre_orders"]
pre_orders_ctrl = exp_pre.loc[exp_pre["experiment_group"] == "control", "pre_orders"]
t_stat2, p_pre_orders = stats.ttest_ind(pre_orders_fd, pre_orders_ctrl, equal_var=False)
log(f"\nPre-period order count/user: free_delivery mean={pre_orders_fd.mean():.3f}, "
    f"control mean={pre_orders_ctrl.mean():.3f}, t-test p={p_pre_orders:.4f} "
    f"({'balanced' if p_pre_orders > 0.05 else 'IMBALANCED'})")

log("\n--> Randomization looks sound: no significant pre-existing differences "
    "in city mix, tenure, or pre-period ordering between groups."
    if all(p > 0.05 for p in [p_city, p_tenure, p_pre_orders])
    else "\n--> WARNING: one or more balance checks failed - interpret effect sizes cautiously.")

# ======================================================================
# 2. TREATMENT EFFECT: conversion, frequency, AOV, margin
# ======================================================================
log("\n" + "=" * 70)
log("2. TREATMENT EFFECT (since launch, night orders only)")
log("=" * 70)

since_launch = orders_delivered[orders_delivered["created_at_ist"] >= LAUNCH].copy()
night_since = since_launch[since_launch["is_night"]].copy()

# merge experiment group onto every customer (all assigned, so left join customer-level)
user_level = exp[["customer_id", "experiment_group"]].copy()

night_agg = night_since.groupby("customer_id").agg(
    n_night_orders=("order_id", "count"), night_gmv_sum=("gmv", "sum"), night_gmv_mean=("gmv", "mean")
).reset_index()
user_level = user_level.merge(night_agg, on="customer_id", how="left")
user_level["n_night_orders"] = user_level["n_night_orders"].fillna(0)
user_level["converted"] = user_level["n_night_orders"] > 0

def group_stats(col, df=user_level):
    fd = df.loc[df["experiment_group"] == "free_delivery", col].dropna()
    ctrl = df.loc[df["experiment_group"] == "control", col].dropna()
    return fd, ctrl

def report_metric(name, col, is_proportion=False):
    fd, ctrl = group_stats(col)
    mean_fd, mean_ctrl = fd.mean(), ctrl.mean()
    lift = (mean_fd - mean_ctrl) / mean_ctrl * 100 if mean_ctrl != 0 else float("nan")
    if is_proportion:
        # two-proportion z-test + Wald CI on the difference
        n1, n2 = len(fd), len(ctrl)
        p1, p2 = mean_fd, mean_ctrl
        se = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
        diff = p1 - p2
        ci_low, ci_high = diff - 1.96 * se, diff + 1.96 * se
        z = diff / se
        p_val = 2 * (1 - stats.norm.cdf(abs(z)))
    else:
        t_stat, p_val = stats.ttest_ind(fd, ctrl, equal_var=False)
        se = np.sqrt(fd.var(ddof=1) / len(fd) + ctrl.var(ddof=1) / len(ctrl))
        diff = mean_fd - mean_ctrl
        ci_low, ci_high = diff - 1.96 * se, diff + 1.96 * se
    log(f"\n{name}:")
    log(f"  free_delivery: {mean_fd:.4f}  |  control: {mean_ctrl:.4f}")
    log(f"  Absolute diff: {diff:.4f}  (95% CI: [{ci_low:.4f}, {ci_high:.4f}])")
    log(f"  % lift: {lift:.1f}%   |   p-value: {p_val:.5f} "
        f"({'significant' if p_val < 0.05 else 'NOT significant'} at 5%)")
    return {"metric": name, "free_delivery": mean_fd, "control": mean_ctrl,
             "abs_diff": diff, "ci_low": ci_low, "ci_high": ci_high,
             "pct_lift": lift, "p_value": p_val}

results = []
results.append(report_metric("Conversion rate (any night order)", "converted", is_proportion=True))
results.append(report_metric("Night orders per user (frequency)", "n_night_orders"))
# AOV: only among converters (users who placed >=1 night order)
converters = user_level[user_level["converted"]]
results.append(report_metric("AOV among night-order converters", "night_gmv_mean", ) if len(converters) else None)

# Margin per order, night, by group (reuse Q6/M2 logic but split by group)
night_since_grp = night_since.merge(user_level[["customer_id", "experiment_group"]], on="customer_id", how="left")
night_since_grp = night_since_grp.merge(rider_cost, on="hour", how="left")
night_since_grp["net_revenue"] = (
    GROSS_MARGIN_PCT * (night_since_grp["gmv"] - night_since_grp["discount"]) + night_since_grp["delivery_fee"]
)
night_since_grp["order_cost"] = night_since_grp["rider_cost_per_order"] + PACKAGING_COST
margin_by_grp = night_since_grp.groupby("experiment_group").agg(
    n_orders=("order_id", "count"),
    avg_net_revenue=("net_revenue", "mean"),
    avg_order_cost=("order_cost", "mean"),
).reset_index()
margin_by_grp["avg_margin_excl_fixed"] = margin_by_grp["avg_net_revenue"] - margin_by_grp["avg_order_cost"]
log(f"\nPer-order margin (excl. shared fixed night-store cost), night orders since launch, by group:")
log(margin_by_grp[["experiment_group", "n_orders", "avg_margin_excl_fixed"]].to_string(index=False))
log("(Note: free_delivery group's delivery_fee is waived per the experiment design, "
    "which is the main driver of any margin gap here - this is an intended cost of the test, "
    "not a bug.)")

# ======================================================================
# 3. NOVELTY EFFECT - lift by week since launch
# ======================================================================
log("\n" + "=" * 70)
log("3. NOVELTY EFFECT CHECK (lift over weeks since launch)")
log("=" * 70)

night_since["week_since_launch"] = ((night_since["created_at_ist"] - LAUNCH).dt.days // 7) + 1
night_since_grp2 = night_since.merge(user_level[["customer_id", "experiment_group"]], on="customer_id", how="left")

weekly = night_since_grp2.groupby(["week_since_launch", "experiment_group"]).size().unstack(fill_value=0)
n_fd = (exp["experiment_group"] == "free_delivery").sum()
n_ctrl = (exp["experiment_group"] == "control").sum()
weekly["fd_per_user"] = weekly.get("free_delivery", 0) / n_fd
weekly["ctrl_per_user"] = weekly.get("control", 0) / n_ctrl
weekly["pct_lift"] = (weekly["fd_per_user"] - weekly["ctrl_per_user"]) / weekly["ctrl_per_user"] * 100
log("\nWeekly night-orders-per-user and % lift (free_delivery vs control):")
log(weekly[["fd_per_user", "ctrl_per_user", "pct_lift"]].round(4).to_string())

# simple trend test: correlate week number with pct_lift
weeks_arr = weekly.index.values
lift_arr = weekly["pct_lift"].values
valid = ~np.isnan(lift_arr)
if valid.sum() >= 3:
    slope, intercept, r, p_trend, se = stats.linregress(weeks_arr[valid], lift_arr[valid])
    log(f"\nLinear trend of % lift over weeks: slope={slope:.2f} pts/week, p={p_trend:.4f}")
    if p_trend < 0.05 and slope < 0:
        log("--> Evidence of a FADING (novelty) effect: lift is declining significantly over time.")
    elif p_trend < 0.05 and slope > 0:
        log("--> Lift is significantly INCREASING over time - no novelty decay, if anything growing.")
    else:
        log("--> No statistically significant trend - lift appears roughly STABLE over the weeks, "
            "no strong evidence of a novelty effect fading.")

# Save report
with open("report/experiment_readout.md", "w") as f:
    f.write("# Experiment Readout: Free Delivery vs Control (M4)\n\n")
    f.write("```\n" + "\n".join(report_lines) + "\n```\n")

print("\n\nSaved full experiment readout to report/experiment_readout.md")
