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
- **Day 3 (22 Dec):** 12 business questions answered (M3) — see `report/answer_table.md`. Key new findings: night on-time% is *higher* than day (80.3% vs 66.6%), night refund rate is 2x day's (3.7% vs 1.7%), free-delivery experiment shows +14.9% lift in night orders/user, Hyderabad is the worst-performing city at night.
- **Day 4 (22 Dec):** Experiment readout complete (M4) — see `report/experiment_readout.md`. Randomization confirmed sound (pre-period behavior balanced). Free delivery does NOT increase conversion (not significant) but DOES increase frequency among existing night users (+14.9%, p<0.00001) — however this lift decays from +36.6% in week 1 to ~0% by week 8 (significant novelty effect, p=0.002). Free-delivery group earns lower margin/order due to waived fee.
- **Day 5 (23 Dec):** Dashboard (M5), CFO memo (M6), AI judgment (M7) complete. Dashboard: `dashboard/app.py` (Streamlit). Memo: `report/cfo_memo.md`. AI judgment: `report/ai_judgment.md`.
- **Bonus:** Night-vs-day habit analysis (`report/bonus_night_day_habit.md`) — night users order FEWER daytime orders on average (3.44 vs 3.97, p<0.00001), and 13.7% order exclusively at night, suggesting night delivery partly substitutes rather than adds demand. Folded into the CFO memo.

## Report
Full consolidated report (all sections, M1-M7 + bonus): `report/MASTER_REPORT.pdf`
- **Day 6 (24 Dec):** Found and fixed a real data quality issue while building the 4-week forecast: every refund row was timestamped at refund-processing time (+6h after the original order), misclassifying 43% of refunds into the wrong night/day bucket. This had made an early "ramp-up" in night delivery look real in the Day 2 analysis - it never happened; night delivery launched at ~4,000 orders/week from day one with a stable margin (~-₹30/order) ever since. Re-ran the full pipeline after the fix: overall night margin moved from -₹94/order to -₹33/order; refund-rate gap (night vs day) shrank from ~2x to ~1.5x. Updated `clean_data/data_quality_log.json`, `report/cfo_memo.md`, `report/ai_judgment.md`, `report/MASTER_REPORT.pdf`. Also added bonus #2: a 4-week night demand forecast (`sql/07_bonus_forecast.py`, `report/bonus_forecast.md`), now visible on the live dashboard.
- **Bonus #3:** "Ask the data" box added to the dashboard - type a question (e.g. "margin in Mumbai at night since launch") and get a live computed answer. Self-contained keyword parser, no external API needed.
