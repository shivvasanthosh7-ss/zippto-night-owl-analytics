
-- ZIP PTO NIGHT OWL
-- Mandatory Requirement M3
-- Author: Shivva Santhosh
-- SQL Engine: DuckDB

-- Q1: Cleaned delivered orders
SELECT
    COUNT(*) AS delivered_orders
FROM orders;

-- Q2: Net GMV by city since launch, ranked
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

-- Q3: Night order share since launch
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

-- Q4: Average order value
SELECT
    hour_band,
    ROUND(AVG(gmv), 2) AS aov
FROM orders
WHERE since_launch
GROUP BY hour_band
ORDER BY hour_band;

-- Q5: On-time delivery percentage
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

-- Q6: Contribution margin per order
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

-- Q7: City with lowest night margin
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

-- Q8: Night customer repeat rate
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

-- Q9: Refunded GMV as percentage of GMV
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

-- Q10: Duplicate order rows removed
SELECT
    exact_duplicates_removed,
    logical_duplicates_removed,
    duplicate_rows_removed
FROM cleaning_metrics;

-- Q11: Raw rows containing UTC timestamps
SELECT
    raw_utc_rows
FROM cleaning_metrics;

-- Q12: Experiment frequency and percentage lift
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