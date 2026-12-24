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

