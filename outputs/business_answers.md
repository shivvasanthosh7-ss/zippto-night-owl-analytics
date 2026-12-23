# Zippto Night Owl
## The 12 Business Questions

**Author:** Shivva Santhosh

**SQL Engine:** DuckDB

**Scope:** Cleaned delivered orders.

**Launch:** 28 September 2026, 00:00 IST.

**Night:** 00:00 to 04:00 IST.

## Summary Answer Table

| Question | Business question | Answer | SQL |
|---|---|---|---|
| Q1 | How many delivered orders are there after cleaning? | delivered_orders: 316981 | [Query](#q1) |
| Q2 | Net GMV by city since launch, ranked. | city_rank: 1; city: Bengaluru; net_gmv: 32123771.74<br>city_rank: 2; city: Mumbai; net_gmv: 29164027.49<br>city_rank: 3; city: Gurugram; net_gmv: 17017372.66<br>city_rank: 4; city: Hyderabad; net_gmv: 16815852.52 | [Query](#q2) |
| Q3 | Share of night orders since launch. | total_orders: 173726; night_orders: 29343; night_share_pct: 16.89 | [Query](#q3) |
| Q4 | Average order value for night and day. | hour_band: Day; aov: 575.3<br>hour_band: Night; aov: 475.08 | [Query](#q4) |
| Q5 | On-time delivery percentage for night and day. | hour_band: Day; on_time_pct: 66.58<br>hour_band: Night; on_time_pct: 80.31 | [Query](#q5) |
| Q6 | Contribution margin per order for night and day. | hour_band: Day; order_count: 144383; net_revenue: 20067264.76; rider_cost: 5026270.0; packaging_cost: 1010681.0; night_store_cost: 0.0; margin_per_order: 97.17<br>hour_band: Night; order_count: 29343; net_revenue: 3336581.57; rider_cost: 1701894.0; packaging_cost: 205401.0; night_store_cost: 2060800.0; margin_per_order: -21.52 | [Query](#q6) |
| Q7 | City with the most negative night margin. | city: Hyderabad; night_orders: 5061; margin_per_order: -52.14 | [Query](#q7) |
| Q8 | Night customer repeat rate. | night_customers: 8968; repeat_customers: 7687; repeat_rate_pct: 85.72 | [Query](#q8) |
| Q9 | Refunded GMV as percentage of GMV. | hour_band: Day; gross_gmv: 83063651.18; refunds: 1503782.75; refund_rate_pct: 1.81<br>hour_band: Night; gross_gmv: 13940154.26; refunds: 378998.28; refund_rate_pct: 2.72 | [Query](#q9) |
| Q10 | Number of duplicate order rows removed. | exact_duplicates_removed: 1133; logical_duplicates_removed: 2558; duplicate_rows_removed: 3691 | [Query](#q10) |
| Q11 | Number of raw UTC timestamp rows. | raw_utc_rows: 102224 | [Query](#q11) |
| Q12 | Experiment night orders per user and lift. | experiment_group: control; assigned_users: 20902; total_night_orders: 13589.0; night_orders_per_user: 0.650129; lift_vs_control_pct: 0.0<br>experiment_group: free_delivery; assigned_users: 21098; total_night_orders: 15754.0; night_orders_per_user: 0.746706; lift_vs_control_pct: 14.85 | [Query](#q12) |

## Q1

How many delivered orders are there after cleaning?

### Answer

| delivered_orders |
| --- |
| 316981 |

### SQL Query

```sql
SELECT
    COUNT(*) AS delivered_orders
FROM orders;
```


## Q2

Net GMV by city since launch, ranked.

### Answer

| city_rank | city | net_gmv |
| --- | --- | --- |
| 1 | Bengaluru | 32123771.74 |
| 2 | Mumbai | 29164027.49 |
| 3 | Gurugram | 17017372.66 |
| 4 | Hyderabad | 16815852.52 |

### SQL Query

```sql
SELECT
    DENSE_RANK() OVER (
        ORDER BY SUM(net_gmv) DESC
    ) AS city_rank,
    city,
    ROUND(SUM(net_gmv), 2) AS net_gmv
FROM orders
WHERE since_launch
GROUP BY city
ORDER BY city_rank;
```


## Q3

Share of night orders since launch.

### Answer

| total_orders | night_orders | night_share_pct |
| --- | --- | --- |
| 173726 | 29343 | 16.89 |

### SQL Query

```sql
SELECT
    COUNT(*) AS total_orders,
    COUNT(*) FILTER (
        WHERE is_night
    ) AS night_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE is_night
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS night_share_pct
FROM orders
WHERE since_launch;
```


## Q4

Average order value for night and day.

### Answer

| hour_band | aov |
| --- | --- |
| Day | 575.3 |
| Night | 475.08 |

### SQL Query

```sql
SELECT
    hour_band,
    ROUND(AVG(gmv), 2) AS aov
FROM orders
WHERE since_launch
GROUP BY hour_band
ORDER BY hour_band;
```


## Q5

On-time delivery percentage for night and day.

### Answer

| hour_band | on_time_pct |
| --- | --- |
| Day | 66.58 |
| Night | 80.31 |

### SQL Query

```sql
SELECT
    hour_band,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE on_time
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS on_time_pct
FROM orders
WHERE since_launch
GROUP BY hour_band
ORDER BY hour_band;
```


## Q6

Contribution margin per order for night and day.

### Answer

| hour_band | order_count | net_revenue | rider_cost | packaging_cost | night_store_cost | margin_per_order |
| --- | --- | --- | --- | --- | --- | --- |
| Day | 144383 | 20067264.76 | 5026270.0 | 1010681.0 | 0.0 | 97.17 |
| Night | 29343 | 3336581.57 | 1701894.0 | 205401.0 | 2060800.0 | -21.52 |

### SQL Query

```sql
-- Includes zero-order store-night costs
WITH order_summary AS (
    SELECT
        hour_band,
        COUNT(*) AS order_count,
        SUM(net_revenue) AS revenue,
        SUM(rider_cost_per_order) AS rider_cost,
        SUM(packaging_cost) AS packaging_cost
    FROM orders
    WHERE since_launch
    GROUP BY hour_band
),
fixed_cost AS (
    SELECT
        SUM(fixed_night_cost) AS store_cost
    FROM store_nights
)
SELECT
    hour_band,
    order_count,
    ROUND(revenue, 2) AS net_revenue,
    ROUND(rider_cost, 2) AS rider_cost,
    ROUND(packaging_cost, 2) AS packaging_cost,
    CASE
        WHEN hour_band = 'Night'
        THEN store_cost
        ELSE 0
    END AS night_store_cost,
    ROUND(
        (
            revenue
            - rider_cost
            - packaging_cost
            - CASE
                WHEN hour_band = 'Night'
                THEN store_cost
                ELSE 0
              END
        ) / NULLIF(order_count, 0),
        2
    ) AS margin_per_order
FROM order_summary
CROSS JOIN fixed_cost
ORDER BY hour_band;
```


## Q7

City with the most negative night margin.

### Answer

| city | night_orders | margin_per_order |
| --- | --- | --- |
| Hyderabad | 5061 | -52.14 |

### SQL Query

```sql
WITH night_summary AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(variable_margin) AS variable_margin
    FROM orders
    WHERE since_launch AND is_night
    GROUP BY city
),
city_cost AS (
    SELECT
        city,
        SUM(fixed_night_cost) AS store_cost
    FROM store_nights
    GROUP BY city
)
SELECT
    n.city,
    n.night_orders,
    ROUND(
        (
            n.variable_margin
            - COALESCE(c.store_cost, 0)
        ) / NULLIF(n.night_orders, 0),
        2
    ) AS margin_per_order
FROM night_summary n
LEFT JOIN city_cost c
    ON n.city = c.city
ORDER BY margin_per_order ASC
LIMIT 1;
```


## Q8

Night customer repeat rate.

### Answer

| night_customers | repeat_customers | repeat_rate_pct |
| --- | --- | --- |
| 8968 | 7687 | 85.72 |

### SQL Query

```sql
WITH customer_nights AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM orders
    WHERE since_launch AND is_night
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    COUNT(*) FILTER (
        WHERE night_orders >= 2
    ) AS repeat_customers,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE night_orders >= 2
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS repeat_rate_pct
FROM customer_nights;
```


## Q9

Refunded GMV as percentage of GMV.

### Answer

| hour_band | gross_gmv | refunds | refund_rate_pct |
| --- | --- | --- | --- |
| Day | 83063651.18 | 1503782.75 | 1.81 |
| Night | 13940154.26 | 378998.28 | 2.72 |

### SQL Query

```sql
SELECT
    hour_band,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunds,
    ROUND(
        100.0 * SUM(refund_amount)
        / NULLIF(SUM(gmv), 0),
        2
    ) AS refund_rate_pct
FROM orders
WHERE since_launch
GROUP BY hour_band
ORDER BY hour_band;
```


## Q10

Number of duplicate order rows removed.

### Answer

| exact_duplicates_removed | logical_duplicates_removed | duplicate_rows_removed |
| --- | --- | --- |
| 1133 | 2558 | 3691 |

### SQL Query

```sql
SELECT
    exact_duplicates_removed,
    logical_duplicates_removed,
    duplicate_rows_removed
FROM cleaning_metrics;
```


## Q11

Number of raw UTC timestamp rows.

### Answer

| raw_utc_rows |
| --- |
| 102224 |

### SQL Query

```sql
SELECT
    raw_utc_rows
FROM cleaning_metrics;
```


## Q12

Experiment night orders per user and lift.

### Answer

| experiment_group | assigned_users | total_night_orders | night_orders_per_user | lift_vs_control_pct |
| --- | --- | --- | --- | --- |
| control | 20902 | 13589.0 | 0.650129 | 0.0 |
| free_delivery | 21098 | 15754.0 | 0.746706 | 14.85 |

### SQL Query

```sql
-- Includes assigned users with zero night orders
WITH customer_nights AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM orders
    WHERE since_launch AND is_night
    GROUP BY customer_id
),
group_metrics AS (
    SELECT
        e.experiment_group,
        COUNT(*) AS assigned_users,
        SUM(
            COALESCE(n.night_orders, 0)
        ) AS total_night_orders,
        AVG(
            COALESCE(n.night_orders, 0)
        ) AS orders_per_user
    FROM experiment e
    LEFT JOIN customer_nights n
        ON e.customer_id = n.customer_id
    GROUP BY e.experiment_group
),
control AS (
    SELECT orders_per_user AS baseline
    FROM group_metrics
    WHERE experiment_group = 'control'
)
SELECT
    experiment_group,
    assigned_users,
    total_night_orders,
    ROUND(orders_per_user, 6)
        AS night_orders_per_user,
    ROUND(
        100.0 * (
            orders_per_user - baseline
        ) / NULLIF(baseline, 0),
        2
    ) AS lift_vs_control_pct
FROM group_metrics
CROSS JOIN control
ORDER BY experiment_group;
```

## Validation

All automated answer checks passed.

Night orders without experiment assignment: 0

Experiment lift uses all assigned users, including those with zero night orders.

Contribution margin includes scheduled store-nights with zero orders.