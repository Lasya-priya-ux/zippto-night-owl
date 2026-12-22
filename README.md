# Zippto Night Owl — Data Analyst (Gen AI) Round 2

Analysis of whether Zippto's midnight-4AM delivery window is margin-positive,
and whether the free-delivery experiment builds a lasting habit.

## Repo structure
- `sql/` — cleaning & analysis scripts (run in order)
- `clean_data/` — cleaned outputs + data quality log
- `report/` — CFO memo, written answers, AI judgment notes
- `dashboard/` — dashboard source (if Streamlit) / link (if Looker Studio)

## Progress log
- **Day 1 (21 Dec):** Data quality cleaning complete (M1) — see `clean_data/data_quality_log.json`
- **Day 2 (21 Dec):** Unit economics complete (M2) — see `clean_data/margin_summary.csv`. Night orders are margin-negative (-₹94/order avg) across all 4 cities, driven mainly by fixed night-store cost spread over low volume. Losses shrink with scale (week 40+ ramp) but plateau around -₹35-40/order, not breakeven.
