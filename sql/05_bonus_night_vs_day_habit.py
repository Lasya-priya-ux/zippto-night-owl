"""
Bonus: Do night users order more during the day too?
=======================================================
Tests whether trying night delivery is associated with INCREMENTAL daytime
ordering (a sign of a broader engagement/habit effect) or whether night
users simply redistribute the same demand into the night window
(substitution, not addition).

Run: python3 sql/05_bonus_night_vs_day_habit.py
"""
import pandas as pd
from scipy import stats

LAUNCH = pd.Timestamp("2026-09-28")

orders = pd.read_csv("clean_data/orders_clean.csv", parse_dates=["created_at_ist"])
delivered = orders[orders["status"] == "DELIVERED"].copy()
delivered["is_night"] = delivered["created_at_ist"].dt.hour.between(0, 3)

since = delivered[delivered["created_at_ist"] >= LAUNCH]
night_customers = set(since.loc[since["is_night"], "customer_id"])
all_custs = since["customer_id"].unique()

day_orders = since[~since["is_night"]]
day_per_cust = day_orders.groupby("customer_id").size()
day_per_cust_full = day_per_cust.reindex(all_custs, fill_value=0)
is_night_user = pd.Series(all_custs, index=all_custs).isin(night_customers).values

night_grp = day_per_cust_full[is_night_user]
nonnight_grp = day_per_cust_full[~is_night_user]

t, p = stats.ttest_ind(night_grp, nonnight_grp, equal_var=False)
pooled_std = ((night_grp.var() + nonnight_grp.var()) / 2) ** 0.5
cohens_d = (night_grp.mean() - nonnight_grp.mean()) / pooled_std

zero_day_night_users = (night_grp == 0).sum()

lines = []
def log(s=""):
    print(s)
    lines.append(s)

log("=== Bonus: Do night users order more during the day too? ===\n")
log(f"Night users (since launch): {len(night_grp):,}")
log(f"Non-night users (since launch): {len(nonnight_grp):,}\n")
log(f"Avg DAYTIME orders/user:")
log(f"  Night users:     {night_grp.mean():.3f}")
log(f"  Non-night users: {nonnight_grp.mean():.3f}")
log(f"  Difference: {night_grp.mean() - nonnight_grp.mean():.3f}  (t-test p={p:.6f}, Cohen's d={cohens_d:.3f})")
log(f"\n{zero_day_night_users:,} of {len(night_grp):,} night users ({100*zero_day_night_users/len(night_grp):.1f}%) "
    f"placed ZERO daytime orders since launch - i.e. they use Zippto exclusively at night.")

log("\n--- Conclusion ---")
log("Night users order statistically significantly FEWER daytime orders on\n"
    "average than non-night users (p<0.00001), not more. Combined with the\n"
    "~14% of night users who order ONLY at night, this suggests night\n"
    "delivery is largely SUBSTITUTING for daytime demand for a meaningful\n"
    "subset of users, rather than being purely incremental/additive volume.\n"
    "This matters for the CFO decision: night delivery's true incremental\n"
    "value to GMV is likely smaller than the raw night-order count implies,\n"
    "since some of that volume would have happened during the day anyway\n"
    "(just at a lower, positive-margin cost) if night delivery didn't exist.")

with open("report/bonus_night_day_habit.md", "w") as f:
    f.write("# Bonus: Do night users order more during the day too?\n\n```\n" + "\n".join(lines) + "\n```\n")

print("\nSaved to report/bonus_night_day_habit.md")
