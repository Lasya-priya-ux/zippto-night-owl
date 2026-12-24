"""
Zippto Night Owl Dashboard
Run locally: streamlit run dashboard/app.py
Deployed via Streamlit Community Cloud (see README for steps).
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(page_title="Zippto Night Owl Dashboard", layout="wide")

LAUNCH = pd.Timestamp("2026-09-28")


@st.cache_data
def load_data():
    df = pd.read_parquet("clean_data/orders_with_margin.parquet")
    df["created_at_ist"] = pd.to_datetime(df["created_at_ist"])
    df["week"] = df["created_at_ist"].dt.isocalendar().week.astype(int)
    df["week_since_launch"] = np.where(
        df["created_at_ist"] >= LAUNCH,
        ((df["created_at_ist"] - LAUNCH).dt.days // 7) + 1,
        np.nan,
    )

    exp = pd.read_csv("reference_data/experiment_assignment.csv")
    df = df.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")
    df["experiment_group"] = df["experiment_group"].fillna("not assigned")
    return df


df = load_data()
delivered = df[df["status"] == "DELIVERED"].copy()

st.title("🌙 Zippto Night Owl — Is midnight delivery worth it?")
st.caption("Data Analyst (Gen AI) · India AI Open Round 2")

# ---------------- Sidebar filters ----------------
st.sidebar.header("Filters")
cities = st.sidebar.multiselect("City", sorted(delivered["city"].unique()), default=sorted(delivered["city"].unique()))
hour_bands = st.sidebar.multiselect("Hour band", ["Day", "Night (12-4am)"], default=["Day", "Night (12-4am)"])
weeks = sorted(delivered["week"].dropna().unique())
week_range = st.sidebar.select_slider("Week (of 16)", options=weeks, value=(weeks[0], weeks[-1]))
exp_groups = st.sidebar.multiselect(
    "Experiment group", ["free_delivery", "control", "not assigned"],
    default=["free_delivery", "control", "not assigned"],
)

mask = (
    delivered["city"].isin(cities)
    & delivered["hour_band"].isin(hour_bands)
    & delivered["week"].between(week_range[0], week_range[1])
    & delivered["experiment_group"].isin(exp_groups)
)
f = delivered[mask]

# ---------------- Top metrics ----------------
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Orders", f"{len(f):,}")
col2.metric("GMV", f"₹{f['gmv'].sum():,.0f}")
col3.metric("AOV", f"₹{f['gmv'].mean():,.0f}" if len(f) else "—")
col4.metric("Avg margin/order", f"₹{f['contribution_margin'].mean():,.1f}" if len(f) else "—")
on_time = 100 * (f["delivered_minutes"] <= f["promised_minutes"]).mean() if len(f) else 0
col5.metric("On-time %", f"{on_time:.1f}%")

# repeat rate (customers with 2+ orders in filtered set)
if len(f):
    order_counts = f.groupby("customer_id").size()
    repeat_rate = 100 * (order_counts >= 2).mean()
else:
    repeat_rate = 0
st.caption(f"Repeat rate (2+ orders in current filter): **{repeat_rate:.1f}%** of {f['customer_id'].nunique():,} customers")

st.divider()

# ---------------- Charts ----------------
c1, c2 = st.columns(2)

with c1:
    st.subheader("Orders & margin by hour band × city")
    agg = f.groupby(["city", "hour_band"]).agg(
        orders=("order_id", "count"), avg_margin=("contribution_margin", "mean")
    ).reset_index()
    fig = px.bar(agg, x="city", y="orders", color="hour_band", barmode="group",
                 title="Order volume")
    st.plotly_chart(fig, use_container_width=True)

with c2:
    st.subheader("Avg contribution margin/order by hour band × city")
    fig2 = px.bar(agg, x="city", y="avg_margin", color="hour_band", barmode="group")
    fig2.add_hline(y=0, line_dash="dash", line_color="red")
    st.plotly_chart(fig2, use_container_width=True)

st.subheader("Weekly trend: orders & margin (night only)")
night_weekly = f[f["hour_band"] == "Night (12-4am)"].groupby("week").agg(
    orders=("order_id", "count"), avg_margin=("contribution_margin", "mean")
).reset_index()
if len(night_weekly):
    fig3 = px.line(night_weekly, x="week", y="orders", markers=True, title="Night orders per week")
    st.plotly_chart(fig3, use_container_width=True)
    fig4 = px.line(night_weekly, x="week", y="avg_margin", markers=True, title="Night avg margin/order per week")
    fig4.add_hline(y=0, line_dash="dash", line_color="red")
    st.plotly_chart(fig4, use_container_width=True)
else:
    st.info("No night orders in current filter selection.")

# ---------------- Experiment view ----------------
st.subheader("Experiment: free delivery vs control (night orders, since launch)")
exp_f = f[(f["hour_band"] == "Night (12-4am)") & (f["created_at_ist"] >= LAUNCH) & (f["experiment_group"].isin(["free_delivery", "control"]))]
if len(exp_f):
    exp_agg = exp_f.groupby(["week_since_launch", "experiment_group"]).size().reset_index(name="orders")
    fig5 = px.line(exp_agg, x="week_since_launch", y="orders", color="experiment_group", markers=True,
                   title="Night orders per week since launch, by experiment group")
    st.plotly_chart(fig5, use_container_width=True)
else:
    st.info("No experiment data in current filter selection.")

# ---------------- Bonus: 4-week forecast ----------------
st.subheader("Bonus: 4-week night demand forecast")
try:
    hist = delivered[delivered["hour_band"] == "Night (12-4am)"].copy()
    hist = hist[hist["created_at_ist"] >= LAUNCH]
    hist["week_num"] = ((hist["created_at_ist"] - LAUNCH).dt.days // 7) + 1
    hist_weekly = hist.groupby("week_num").size().reset_index(name="orders")
    hist_weekly["type"] = "Observed"

    fcst = pd.read_csv("clean_data/night_demand_forecast.csv")
    fcst_plot = fcst.rename(columns={"forecast_orders": "orders"})[["week_num", "orders"]]
    fcst_plot["type"] = "Forecast"

    combined = pd.concat([hist_weekly[["week_num", "orders", "type"]], fcst_plot])
    fig6 = px.line(combined, x="week_num", y="orders", color="type", markers=True,
                   title="Night orders/week: observed (8wk) + 4-week forecast")
    # add CI band for forecast
    fig6.add_scatter(x=fcst["week_num"], y=fcst["ci_high"], mode="lines", line=dict(width=0),
                      showlegend=False, hoverinfo="skip")
    fig6.add_scatter(x=fcst["week_num"], y=fcst["ci_low"], mode="lines", line=dict(width=0),
                      fill="tonexty", fillcolor="rgba(255,165,0,0.2)", name="95% interval")
    st.plotly_chart(fig6, use_container_width=True)
    st.caption("Linear trend on 8 clean post-launch weeks (pre-launch weeks excluded - "
               "see report for why). Mild but significant declining trend (p=0.007).")
except FileNotFoundError:
    st.info("Forecast data not found - run sql/07_bonus_forecast.py first.")

# ---------------- Bonus: Ask the data ----------------
st.subheader("Bonus: Ask the data")
st.caption("Try: 'margin in Mumbai at night', 'refund rate during the day', "
           "'on-time % in Hyderabad', 'orders in Bengaluru since launch'")

ASK_METRICS = {
    "margin": ("contribution_margin", "mean", "Avg contribution margin/order"),
    "gmv": ("gmv", "mean", "Avg GMV/order"),
    "orders": ("order_id", "count", "Orders"),
    "on-time": ("_on_time", "mean_pct", "On-time %"),
    "ontime": ("_on_time", "mean_pct", "On-time %"),
    "refund": ("_is_refund", "mean_pct", "Refund rate (% of orders)"),
    "repeat": (None, "repeat", "Repeat rate"),
}
CITY_NAMES = ["bengaluru", "mumbai", "gurugram", "hyderabad", "gurgaon", "bangalore"]
CITY_MAP = {"bangalore": "Bengaluru", "gurgaon": "Gurugram"}


def answer_question(q, full_data):
    """full_data should include ALL statuses (DELIVERED, REFUNDED, CANCELLED),
    so refund-rate questions have refund rows to count. Other metrics
    (margin, GMV, orders, on-time, repeat) restrict to DELIVERED internally,
    since those only make sense for completed orders."""
    ql = q.lower()
    is_refund_question = "refund" in ql

    d = full_data if is_refund_question else full_data[full_data["status"] == "DELIVERED"]
    d = d.copy()

    # hour band
    if "night" in ql:
        d = d[d["hour_band"] == "Night (12-4am)"]
        band_txt = "at night"
    elif "day" in ql and "today" not in ql:
        d = d[d["hour_band"] == "Day"]
        band_txt = "during the day"
    else:
        band_txt = "overall"

    # since launch
    if "since launch" in ql or "launch" in ql:
        d = d[d["created_at_ist"] >= LAUNCH]
        launch_txt = " since launch"
    else:
        launch_txt = ""

    # city
    found_city = None
    for name in CITY_NAMES:
        if name in ql:
            found_city = CITY_MAP.get(name, name.capitalize())
            d = d[d["city"] == found_city]
            break
    city_txt = f" in {found_city}" if found_city else ""

    if len(d) == 0:
        return "No matching orders found for that filter combination."

    # metric
    for key, (col, agg, label) in ASK_METRICS.items():
        if key in ql:
            if agg == "mean":
                val = d[col].mean()
                return f"**{label}{city_txt}, {band_txt}{launch_txt}:** Rs {val:,.1f} (n={len(d):,} orders)"
            elif agg == "count":
                return f"**{label}{city_txt}, {band_txt}{launch_txt}:** {len(d):,}"
            elif agg == "mean_pct":
                if col == "_on_time":
                    val = 100 * (d["delivered_minutes"] <= d["promised_minutes"]).mean()
                elif col == "_is_refund":
                    gross_gmv = d.loc[d["status"] == "DELIVERED", "gmv"].sum()
                    refunded_gmv = -d.loc[d["status"] == "REFUNDED", "gmv"].sum()
                    val = 100 * refunded_gmv / gross_gmv if gross_gmv else 0
                    return (f"**{label}{city_txt}, {band_txt}{launch_txt}:** {val:.1f}% "
                            f"(refunded GMV as % of gross GMV, n={len(d):,} orders)")
                return f"**{label}{city_txt}, {band_txt}{launch_txt}:** {val:.1f}% (n={len(d):,} orders)"
            elif agg == "repeat":
                counts = d.groupby("customer_id").size()
                val = 100 * (counts >= 2).mean()
                return f"**{label}{city_txt}, {band_txt}{launch_txt}:** {val:.1f}% of {d['customer_id'].nunique():,} customers"

    return ("I couldn't find a metric keyword I recognize. Try one of: margin, GMV, "
            "orders, on-time, refund, repeat rate - optionally with a city name, "
            "'night'/'day', and 'since launch'.")


user_q = st.text_input("Ask a question about the data:", key="ask_data_input")
if user_q:
    st.markdown(answer_question(user_q, df))

# ---------------- Drill-down table ----------------
st.subheader("Drill-down: raw order rows")
st.dataframe(
    f[["order_id", "city", "created_at_ist", "hour_band", "gmv", "contribution_margin",
       "experiment_group", "status", "delivered_minutes", "promised_minutes"]]
    .sort_values("created_at_ist", ascending=False)
    .head(500),
    use_container_width=True,
)
st.caption("Showing most recent 500 of {:,} filtered rows.".format(len(f)))
