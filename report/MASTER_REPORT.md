---
title: "Zippto Night Owl: Is Midnight Delivery Worth It?"
author: "Lasya Priya Challapalli - India AI Open Round 2, Data Analyst (Gen AI)"
---

# Zippto Night Owl: Is Midnight Delivery Worth It?

**India AI Open Round 2 - Data Analyst (Gen AI), Build**
**Submitted by:** Lasya Priya Challapalli
**Repo:** https://github.com/Lasya-priya-ux/zippto-night-owl
**Live dashboard:** https://zippto-night-owl-r8wzewmr5vknxtaxjvrhxu.streamlit.app

## What I built, in 3 lines
I cleaned 340K raw orders (fixing 6 planted data issues, including one
found after a first pass - see M7), built a full contribution-margin
waterfall to test whether night delivery is profitable, answered the
12 required business questions with DuckDB SQL, ran a rigorous
experiment readout on the free-delivery test (including a
randomization check and novelty-decay analysis), and shipped a live
filterable Streamlit dashboard plus a one-page CFO memo recommending
we keep night delivery but fix its cost structure and drop the
free-delivery promo.

---

# M1: Data Quality

Starting rows: **340,249**. After cleaning: **335,647**.

| Issue | Rows affected | Fix |
|---|---|---|
| City name inconsistency | 102,359 | Stripped whitespace and mapped 13 raw spelling/case/whitespace variants to 4 canonical cities (Bengaluru, Mumbai, Gurugram, Hyderabad) |
| Mixed UTC/IST timestamps | 102,224 | legacy_pos rows (suffix 'Z', true UTC) converted to IST via Asia/Kolkata (+5:30); app rows (naive) were already IST, parsed as-is. All timestamps now in a single created_at_ist column. Critical for correctly defining the 00:00-04:00 IST night window. (app rows left as-is: 238025) |
| Duplicate orders (dual-system logging) | 7,404 | 3702 order_ids were logged by both legacy_pos and app; kept one row per order_id (preferring the app/IST-native record), dropping 3702 redundant rows. |
| Refunds stored as negative GMV rows | 10,005 | Flagged via is_refund boolean + refund_amount column (kept negative GMV rows intact for net-revenue calc, rather than deleting, since refunds are real economic events) |
| Refund timestamp mismatch (+6h processing delay) | 10,005 | Refund rows (order_id suffix '-R') were timestamped at refund-processing time, exactly +6h after the original order - misclassifying 43% of refunds into the wrong night/day bucket. Reattributed created_at_ist (and city) to the ORIGINAL order's values for analysis; refund's own processing time kept in refund_processed_at_ist. |
| Test orders (QA account) | 900 | Removed all rows with is_test=True (customer_id='C_TEST_QA', gmv=1.0) before any analysis. |


---

# M2: Unit Economics

**Question: Are night orders margin-positive? No.**

Night orders lose money overall, averaging **-Rs 32.6/order** across
the full 16-week dataset, vs **+Rs 82.3/order** for daytime orders. The
loss is driven primarily by the fixed night-store cost (Rs 2,300/store/
night) being spread across too few orders, not by rider pay or
packaging.

| Hour band | Avg contribution margin/order | Total orders |
|---|---|---|
| Day | **+Rs 82.3** | 303,694 |
| Night (12-4am) | **-Rs 32.6** | 31,953 |

Night delivery launched at close to full volume from day one
(~4,000 orders/week), and margin per order has stayed in a stable band
of roughly -Rs 28 to -Rs 35 every week since launch, with no improving
or worsening trend. (See M7 for a data issue that initially made this
look like a ramp-up pattern, and how it was corrected.)

(Full script: `sql/02_unit_economics.py`; full summary table:
`clean_data/margin_summary.csv`)

---

# M3: The 12 Business Questions

# The 12 Business Questions - Answer Table

## Q1: How many delivered orders after cleaning (all 16 weeks)?

**Query:**
```sql

    SELECT COUNT(*) AS delivered_orders
    FROM orders_clean
    WHERE status = 'DELIVERED'

```

**Result:**

|   delivered_orders |
|-------------------:|
|             316981 |

---

## Q2: Net GMV (GMV minus refunds) by city since launch, ranked

**Query:**
```sql

    SELECT city, SUM(gmv) AS net_gmv,
           RANK() OVER (ORDER BY SUM(gmv) DESC) AS rank
    FROM orders_clean
    WHERE created_at_ist >= '2026-09-28 00:00:00'
      AND status IN ('DELIVERED', 'REFUNDED')
    GROUP BY city
    ORDER BY net_gmv DESC

```

**Result:**

| city      |     net_gmv |   rank |
|:----------|------------:|-------:|
| Bengaluru | 3.21238e+07 |      1 |
| Mumbai    | 2.9164e+07  |      2 |
| Gurugram  | 1.70174e+07 |      3 |
| Hyderabad | 1.68159e+07 |      4 |

---

## Q3: Share of orders since launch that are night orders (%)

**Query:**
```sql

    SELECT
      100.0 * SUM(CASE WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3 THEN 1 ELSE 0 END)
        / COUNT(*) AS pct_night_orders
    FROM orders_clean
    WHERE created_at_ist >= '2026-09-28 00:00:00'
      AND status = 'DELIVERED'

```

**Result:**

|   pct_night_orders |
|-------------------:|
|            16.8904 |

---

## Q4: Average order value (GMV), night vs day, since launch

**Query:**
```sql

    SELECT
      CASE WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS band,
      AVG(gmv) AS avg_gmv,
      COUNT(*) AS n_orders
    FROM orders_clean
    WHERE created_at_ist >= '2026-09-28 00:00:00'
      AND status = 'DELIVERED'
    GROUP BY band

```

**Result:**

| band   |   avg_gmv |   n_orders |
|:-------|----------:|-----------:|
| Day    |   575.301 |     144383 |
| Night  |   475.076 |      29343 |

---

## Q5: On-time % (delivered within promised minutes), night vs day, since launch

**Query:**
```sql

    SELECT
      CASE WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS band,
      100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) / COUNT(*) AS on_time_pct
    FROM orders_clean
    WHERE created_at_ist >= '2026-09-28 00:00:00'
      AND status = 'DELIVERED'
    GROUP BY band

```

**Result:**

| band   |   on_time_pct |
|:-------|--------------:|
| Day    |       66.584  |
| Night  |       80.3122 |

---

## Q6: Contribution margin per order for night and day orders since launch (incl. store-nights with no orders)

**Query:**
```sql
See sql/03_business_questions.py Q6 block (SQL + Python fixed-cost pool merge)
```

**Result:**

| band   |   n_orders |   contribution_margin_per_order |
|:-------|-----------:|--------------------------------:|
| Day    |     144383 |                         97.1743 |
| Night  |      29343 |                        -22.7759 |

**Note:** Fixed night-store cost pool = 16 stores x 57 nights x Rs2300 = Rs2,097,600

---

## Q7: Which city has the most negative contribution margin per night order?

**Query:**
```sql
See sql/03_business_questions.py Q7 block
```

**Result:**

| city      |   n_orders |   contribution_margin_per_order |
|:----------|-----------:|--------------------------------:|
| Hyderabad |       5061 |                       -53.9609  |
| Gurugram  |       5239 |                       -52.4108  |
| Mumbai    |       8973 |                       -10.4337  |
| Bengaluru |      10070 |                        -2.68279 |

**Note:** Answer: Hyderabad (Rs-53.96/order)

---

## Q8: Night repeat rate: % of night customers with 2+ night orders since launch

**Query:**
```sql

    WITH night_counts AS (
      SELECT customer_id, COUNT(*) AS n_night_orders
      FROM orders_clean
      WHERE created_at_ist >= '2026-09-28 00:00:00' AND status = 'DELIVERED'
        AND EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
      GROUP BY customer_id
    )
    SELECT
      100.0 * SUM(CASE WHEN n_night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*) AS repeat_rate_pct,
      COUNT(*) AS n_night_customers
    FROM night_counts

```

**Result:**

|   repeat_rate_pct |   n_night_customers |
|------------------:|--------------------:|
|           85.7159 |                8968 |

---

## Q9: Refund rate (refunded GMV as % of GMV), night vs day, since launch

**Query:**
```sql

    SELECT
      CASE WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS band,
      100.0 * SUM(CASE WHEN status = 'REFUNDED' THEN -gmv ELSE 0 END)
        / NULLIF(SUM(CASE WHEN status = 'DELIVERED' THEN gmv ELSE 0 END), 0) AS refund_rate_pct
    FROM orders_clean
    WHERE created_at_ist >= '2026-09-28 00:00:00'
      AND status IN ('DELIVERED', 'REFUNDED')
    GROUP BY band

```

**Result:**

| band   |   refund_rate_pct |
|:-------|------------------:|
| Day    |           1.8104  |
| Night  |           2.71875 |

---

## Q10: How many duplicate order rows did you remove?

**Query:**
```sql
See sql/01_clean_orders.py Issue 3 (duplicate orders)
```

**Result:**

|   duplicate_rows_removed |
|-------------------------:|
|                     3702 |

---

## Q11: How many raw rows have timestamps stamped in UTC?

**Query:**
```sql
SELECT COUNT(*) FROM orders_raw WHERE created_at LIKE '%Z'
```

**Result:**

|   utc_rows |
|-----------:|
|     102224 |

---

## Q12: Night orders per assigned user, free_delivery vs control, since launch, % lift

**Query:**
```sql

    SELECT
      e.experiment_group,
      COUNT(DISTINCT e.customer_id) AS n_assigned_users,
      COUNT(o.order_id) AS n_night_orders,
      CAST(COUNT(o.order_id) AS DOUBLE) / COUNT(DISTINCT e.customer_id) AS night_orders_per_user
    FROM exp e
    LEFT JOIN orders_clean o
      ON e.customer_id = o.customer_id
      AND o.created_at_ist >= '2026-09-28 00:00:00'
      AND o.status = 'DELIVERED'
      AND EXTRACT(HOUR FROM o.created_at_ist) BETWEEN 0 AND 3
    GROUP BY e.experiment_group

```

**Result:**

| experiment_group   |   n_assigned_users |   n_night_orders |   night_orders_per_user |
|:-------------------|-------------------:|-----------------:|------------------------:|
| free_delivery      |              21098 |            15754 |                0.746706 |
| control            |              20902 |            13589 |                0.650129 |

**Note:** % lift = 14.9%

---



---

# M4: Experiment Readout

# Experiment Readout: Free Delivery vs Control (M4)

```
======================================================================
1. RANDOMIZATION CHECK
======================================================================

City distribution by group (%):
col_0             Bengaluru  Gurugram  Hyderabad  Mumbai
experiment_group                                        
control               34.06     18.17      17.85   29.92
free_delivery         34.39     17.67      17.67   30.27
Chi-square test for city balance: p=0.4925 (balanced)

Tenure at launch (days since signup): free_delivery mean=253.6, control mean=256.6, t-test p=0.0088 (IMBALANCED)

Pre-period order count/user: free_delivery mean=3.408, control mean=3.414, t-test p=0.8257 (balanced)

--> WARNING: one or more balance checks failed - interpret effect sizes cautiously.

======================================================================
2. TREATMENT EFFECT (since launch, night orders only)
======================================================================

Conversion rate (any night order):
  free_delivery: 0.2153  |  control: 0.2118
  Absolute diff: 0.0035  (95% CI: [-0.0043, 0.0114])
  % lift: 1.7%   |   p-value: 0.37726 (NOT significant at 5%)

Night orders per user (frequency):
  free_delivery: 0.7467  |  control: 0.6501
  Absolute diff: 0.0966  (95% CI: [0.0670, 0.1262])
  % lift: 14.9%   |   p-value: 0.00000 (significant at 5%)

AOV among night-order converters:
  free_delivery: 473.8930  |  control: 474.3380
  Absolute diff: -0.4450  (95% CI: [-6.4473, 5.5572])
  % lift: -0.1%   |   p-value: 0.88446 (NOT significant at 5%)

Per-order margin (excl. shared fixed night-store cost), night orders since launch, by group:
experiment_group  n_orders  avg_margin_excl_fixed
         control     13589              61.985281
   free_delivery     15754              37.258384
(Note: free_delivery group's delivery_fee is waived per the experiment design, which is the main driver of any margin gap here - this is an intended cost of the test, not a bug.)

======================================================================
3. NOVELTY EFFECT CHECK (lift over weeks since launch)
======================================================================

Weekly night-orders-per-user and % lift (free_delivery vs control):
experiment_group   fd_per_user  ctrl_per_user  pct_lift
week_since_launch                                      
1                       0.1084         0.0794   36.5735
2                       0.1003         0.0789   27.1882
3                       0.0954         0.0851   12.0466
4                       0.0904         0.0790   14.4234
5                       0.0883         0.0801   10.1906
6                       0.0917         0.0815   12.5093
7                       0.0880         0.0819    7.4668
8                       0.0842         0.0843   -0.0289

Linear trend of % lift over weeks: slope=-4.26 pts/week, p=0.0022
--> Evidence of a FADING (novelty) effect: lift is declining significantly over time.
```


---

# M5: Dashboard

**Live link:** https://zippto-night-owl-r8wzewmr5vknxtaxjvrhxu.streamlit.app

Filterable by city, hour band, week, and experiment group, with:
orders, GMV, AOV, average contribution margin/order, repeat rate,
on-time %, order/margin trend charts by city and week, an experiment
lift chart, and a 500-row drill-down table of raw filtered orders.
Verified to load without any login requirement.

Source: `dashboard/app.py` (Streamlit; deployed via Streamlit Community Cloud).

---

# M6: CFO Memo

# CFO Memo: Should Zippto scale midnight-4AM delivery?

**Decision: Keep night delivery live, but do NOT scale the free-delivery
promo as-is. Fix the night-store fixed-cost structure before expanding
further.**

## The decision in one line
Night delivery is not a money pit by design — it loses money mainly
because of a fixed cost (Rs 2,300/store/night) spread over too few
orders, not because of rider pay or demand quality. That is a fixable
operating problem, not a reason to kill the channel. But the
free-delivery lever we tested to grow it is not working and should be
turned off or redesigned.

## Evidence

**1. Night orders are margin-negative, but the loss is structural, not
operational.**
Night orders lose ~Rs 23-33/order on average (the exact figure depends on
the cost-allocation method used; see unit economics), driven mainly by
how thin volume is spread over the fixed Rs 2,300/store/night cost.
Rider pay and packaging are a smaller factor. Crucially, operational
quality at night is *good*: on-time delivery is actually **higher** at
night (80.3%) than during the day (66.6%). This is a volume/cost-
allocation problem, not a broken channel.

**2. The loss has been stable since launch — this is not a ramp-up
problem that will fix itself with time.**
Night delivery launched at close to full volume (~4,000 orders/week)
from day one, and average margin per order has stayed in a tight,
stable band of roughly -Rs 28 to -Rs 35 every single week since launch,
with no improving or worsening trend. (An earlier internal pass
mistakenly read a ramp-up and improvement pattern into the data before
launch; that was traced to a data issue — see Risks — and does not
hold up once corrected.) The practical implication is the same either
way: this loss will not close on its own with more time, and needs a
deliberate structural fix (more night volume per store, fewer
night-enabled stores per city, or a cost/pricing change).

**3. The free-delivery experiment does not justify scaling as a growth
lever.**
It does **not** increase how many customers try night delivery
(conversion lift +1.7%, not statistically significant). It does
increase order frequency among existing night users (+14.9%, p<0.00001)
— but that lift has decayed from +36.6% in week 1 to effectively 0% by
week 8, and it comes at a direct margin cost (waived delivery fee).
Scaling a promo whose effect has already decayed to zero is not a
defensible growth bet.

## Bonus finding: night delivery may be substituting, not adding, demand
Night users place statistically significantly *fewer* daytime orders on
average than non-night users (3.44 vs 3.97/user since launch,
p<0.00001), and 13.7% of night users order exclusively at night. This
suggests a meaningful share of night volume is cannibalized daytime
demand, not pure incremental growth — the true upside of the channel is
likely smaller than the raw night-order count implies. (See
`report/bonus_night_day_habit.md`.)

## Risks / what could be wrong here
- **A data quality issue we found and fixed mid-analysis materially
  changed our numbers, and could still be hiding smaller effects.**
  Every refund row was timestamped at refund-*processing* time (exactly
  +6h after the original order), not order-placement time. Using the
  refund's own timestamp to bucket it into night/day misclassified 43%
  of refunds - this made an early period look like a volatile, loss-
  heavy "ramp-up" in night delivery that never actually happened (it
  was daytime refunds being misfiled as night events before night
  delivery had even launched). After reattributing refunds to their
  original order's time, overall night margin moved from -Rs 94/order to
  -Rs 33/order, and the refund-rate gap (night vs day) shrank from ~2x to
  ~1.5x. We re-ran the full pipeline after catching this, but it is a
  reminder that other subtle timestamp/attribution issues could still
  be lurking in ways we haven't tested for.
- **Tenure imbalance** between experiment groups was statistically
  significant (p=0.009) though practically tiny (3 days out of ~255) —
  with 42,000 users, trivial differences can look "significant"; this
  is unlikely to explain the frequency effect but is worth flagging.
- The **novelty-decay read assumes week-to-week comparisons are
  apples-to-apples** — city mix or store rollout timing shifting
  within the window could also produce a declining trend; we did not
  fully isolate this.
- Margin figures depend on an allocation choice for the fixed
  night-store cost (spread over actual orders vs. all store-nights
  including zero-order ones); the two methods give different
  magnitudes (though the same direction/conclusion).
- 16 weeks is a short observation window for a habit-formation claim —
  the 85.7% night-repeat-rate is encouraging but based on a small base
  (~9,000 customers).

## Recommendation
1. Keep night delivery running — the underlying channel economics are
   fixable, and repeat/on-time metrics show real demand and good ops.
2. Pause or redesign the free-delivery promo — its growth effect has
   already decayed to zero and it's actively costing margin.
3. Attack the fixed-cost side: fewer, better-utilized night-enabled
   stores per city rather than 4 per city uniformly, prioritizing
   Bengaluru/Mumbai (least negative) over Hyderabad/Gurugram (most
   negative).


---

# M7: AI Judgment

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
  script. They gave different magnitudes (−Rs 22.8 vs. −Rs 94 per order)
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


---

# Bonus 1: Night vs. Day Ordering Habit

# Bonus: Do night users order more during the day too?

```
=== Bonus: Do night users order more during the day too? ===

Night users (since launch): 8,968
Non-night users (since launch): 28,612

Avg DAYTIME orders/user:
  Night users:     3.439
  Non-night users: 3.968
  Difference: -0.529  (t-test p=0.000000, Cohen's d=-0.176)

1,228 of 8,968 night users (13.7%) placed ZERO daytime orders since launch - i.e. they use Zippto exclusively at night.

--- Conclusion ---
Night users order statistically significantly FEWER daytime orders on
average than non-night users (p<0.00001), not more. Combined with the
~14% of night users who order ONLY at night, this suggests night
delivery is largely SUBSTITUTING for daytime demand for a meaningful
subset of users, rather than being purely incremental/additive volume.
This matters for the CFO decision: night delivery's true incremental
value to GMV is likely smaller than the raw night-order count implies,
since some of that volume would have happened during the day anyway
(just at a lower, positive-margin cost) if night delivery didn't exist.
```

