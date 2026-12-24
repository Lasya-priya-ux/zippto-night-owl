"""
Bonus: 4-week night demand forecast
=====================================
Forecasts night order volume for the 4 weeks following the observed
data, using the 8 clean weeks since night delivery's actual launch
(week 40-47). We deliberately do NOT use the pre-launch weeks, since
night delivery did not exist yet before 2026-09-28 (any apparent
"night" activity before that date was a data artifact - see M1/M7).

With only 8 data points, we keep the model simple and transparent: an
OLS linear trend with a prediction interval, rather than a complex
model that would be overfit and uninspectable at this sample size.

Run: python3 sql/07_bonus_forecast.py
"""
import pandas as pd
import numpy as np
from scipy import stats

LAUNCH = pd.Timestamp("2026-09-28")

df = pd.read_csv("clean_data/orders_with_margin.csv", parse_dates=["created_at_ist"])
night = df[df["hour_band"] == "Night (12-4am)"].copy()
night = night[night["created_at_ist"] >= LAUNCH]
night["week_num"] = ((night["created_at_ist"] - LAUNCH).dt.days // 7) + 1

weekly = night.groupby("week_num").size().reset_index(name="orders")
print("Observed weekly night orders since launch:")
print(weekly.to_string(index=False))

x = weekly["week_num"].values.astype(float)
y = weekly["orders"].values.astype(float)

slope, intercept, r, p, se = stats.linregress(x, y)
n = len(x)
residuals = y - (slope * x + intercept)
resid_std = np.sqrt(np.sum(residuals**2) / (n - 2))
x_mean = x.mean()
ss_x = np.sum((x - x_mean) ** 2)

future_weeks = np.array([n + 1, n + 2, n + 3, n + 4])
forecast = slope * future_weeks + intercept

# 95% prediction interval for a new observation
t_crit = stats.t.ppf(0.975, df=n - 2)
pred_se = resid_std * np.sqrt(1 + 1 / n + (future_weeks - x_mean) ** 2 / ss_x)
ci_low = forecast - t_crit * pred_se
ci_high = forecast + t_crit * pred_se

print(f"\nLinear trend: slope={slope:.1f} orders/week, p={p:.4f} "
      f"({'significant downward trend' if p < 0.05 and slope < 0 else 'no significant trend' if p >= 0.05 else 'significant upward trend'})")

result = pd.DataFrame({
    "week_num": future_weeks,
    "forecast_orders": forecast.round(0).astype(int),
    "ci_low": ci_low.round(0).astype(int),
    "ci_high": ci_high.round(0).astype(int),
})
print("\n4-week forecast:")
print(result.to_string(index=False))

result.to_csv("clean_data/night_demand_forecast.csv", index=False)

with open("report/bonus_forecast.md", "w") as f:
    f.write("# Bonus: 4-Week Night Demand Forecast\n\n")
    f.write("Observed weekly night orders since launch (week 1 = week of 28 Sep 2026):\n\n")
    f.write(weekly.to_markdown(index=False) + "\n\n")
    f.write(f"**Method:** OLS linear trend on the 8 clean post-launch weeks (pre-launch "
            f"weeks excluded - see M1/M7 for why). Slope = {slope:.1f} orders/week "
            f"(p={p:.4f}). With only 8 data points, a simple linear model is more honest "
            f"than a complex one that can't be meaningfully validated at this sample size.\n\n")
    f.write("**Forecast (weeks 9-12 since launch), with 95% prediction interval:**\n\n")
    f.write(result.to_markdown(index=False) + "\n\n")
    f.write(f"**Caveat:** the trend is mildly negative and only {'statistically significant' if p<0.05 else 'NOT statistically significant'} "
            f"(p={p:.3f}) at n=8 - treat this as a wide-uncertainty directional estimate, "
            f"not a precise prediction. A wider confidence interval reflects that honestly "
            f"rather than overstating precision.\n")

print("\nSaved to report/bonus_forecast.md and clean_data/night_demand_forecast.csv")
