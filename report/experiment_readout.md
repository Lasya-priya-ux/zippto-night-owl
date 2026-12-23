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
