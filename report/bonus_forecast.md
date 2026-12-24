# Bonus: 4-Week Night Demand Forecast

Observed weekly night orders since launch (week 1 = week of 28 Sep 2026):

|   week_num |   orders |
|-----------:|---------:|
|          1 |     4293 |
|          2 |     4106 |
|          3 |     4115 |
|          4 |     3904 |
|          5 |     3839 |
|          6 |     3981 |
|          7 |     3878 |
|          8 |     3837 |

**Method:** OLS linear trend on the 8 clean post-launch weeks (pre-launch weeks excluded - see M1/M7 for why). Slope = -57.1 orders/week (p=0.0067). With only 8 data points, a simple linear model is more honest than a complex one that can't be meaningfully validated at this sample size.

**Forecast (weeks 9-12 since launch), with 95% prediction interval:**

|   week_num |   forecast_orders |   ci_low |   ci_high |
|-----------:|------------------:|---------:|----------:|
|          9 |              3737 |     3454 |      4020 |
|         10 |              3680 |     3377 |      3983 |
|         11 |              3623 |     3297 |      3949 |
|         12 |              3566 |     3215 |      3916 |

**Caveat:** the trend is mildly negative and only statistically significant (p=0.007) at n=8 - treat this as a wide-uncertainty directional estimate, not a precise prediction. A wider confidence interval reflects that honestly rather than overstating precision.
