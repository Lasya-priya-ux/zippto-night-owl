# AI Judgment Notes (M7)

## Where AI helped
- Drafting the initial cleaning script structure (city mapping, timezone
  conversion logic, dedup logic) once the underlying issues were
  identified through manual data exploration.
- Writing the DuckDB SQL for the 12 business questions quickly once the
  definitions (night window, since-launch cutoff) were fixed.
- Setting up the statistical tests (t-tests, two-proportion z-test,
  Wald confidence intervals, linear trend test for novelty decay) for
  the experiment readout.
- Structuring the Streamlit dashboard layout and chart choices.

## How I checked it
- For every data quality issue, I did not accept AI's first explanation
  at face value — I re-ran `value_counts()`, `crosstab()`, and manual
  spot-checks on sample rows myself to confirm each issue (e.g.
  verifying the UTC/IST offset was exactly 5:30 hours by comparing
  duplicate order_id pairs directly, rather than trusting the
  assumption).
- For the margin calculation, I cross-checked the Q6 "including
  store-nights with no orders" fixed-cost-pool method against the
  simpler per-store-per-night allocation from the Day 2 unit-economics
  script. They gave different magnitudes (−₹22.8 vs. −₹94 per order)
  because they distribute the fixed cost differently — I kept both and
  reported the difference explicitly rather than silently picking one,
  since the question's exact wording mattered.
- For the experiment, I independently re-ran the weekly lift numbers by
  eye against the printed table before accepting the "novelty effect"
  conclusion, since a declining trend driven by one noisy week would
  have been a false read.

## A data issue found after initial submission (and the fix)
While building the bonus forecast on Day 6, exploring the data further
turned up something our Day 1 cleaning missed: every refund row's
order_id carried a "-R" suffix, and its timestamp was exactly +6 hours
after the original order's timestamp (a refund-processing delay). Our
original cleaning script used each row's own timestamp to decide
night-vs-day, which misclassified 43% of refund rows - and had made an
early "ramp-up" period in night delivery look real in our Day 2 margin
analysis, when it was actually daytime refunds misfiled as night events
before night delivery had even launched. We re-attributed each refund
to its original order's timestamp and city, re-ran the full pipeline,
and updated the CFO memo and answer table accordingly (overall night
margin moved from -Rs 94/order to -Rs 33/order; the night-vs-day refund
rate gap shrank from ~2x to ~1.5x). The core conclusion - night orders
are margin-negative - did not change, but the magnitude and the "ramp-
up" narrative did. This is exactly the kind of mistake that's easy to
miss on a first pass and only surfaces when you keep poking at the data
from a different angle.

## One place AI was wrong (and how I caught it)
AI's first pass at the refund handling in the Day 1 cleaning script
treated negative-GMV REFUNDED rows as candidates for exclusion (as if
they were errors to clean out), which is the common pattern for "junk
data." I caught this because the brief explicitly said refunds should
remain as negative rows for net-revenue calculations, and dropping them
would have silently inflated the net GMV and margin numbers in M2/M3.
I re-checked the row counts before and after that specific decision
rather than trusting the summary stat output, and corrected the script
to keep refund rows intact and flag them with an `is_refund` column
instead of deleting them.
