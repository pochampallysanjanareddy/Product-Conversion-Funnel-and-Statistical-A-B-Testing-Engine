-- =========================================================================
-- Multi-Stage E-Commerce Conversion Funnel with Window Functions & CTEs
-- Progression: view_item -> add_to_cart -> begin_checkout -> add_payment_info -> purchase_complete
-- =========================================================================

WITH session_events AS (
    SELECT
        user_id,
        session_id,
        device_category,
        traffic_source,
        experiment_variant,
        event_name,
        event_timestamp,
        ROW_NUMBER() OVER (
            PARTITION BY session_id, event_name 
            ORDER BY event_timestamp ASC
        ) AS event_sequence
    FROM clickstream_events
),

session_funnel_flags AS (
    SELECT
        session_id,
        user_id,
        device_category,
        traffic_source,
        experiment_variant,
        MAX(CASE WHEN event_name = 'view_item' THEN 1 ELSE 0 END) AS step1_view_item,
        MAX(CASE WHEN event_name = 'add_to_cart' THEN 1 ELSE 0 END) AS step2_add_to_cart,
        MAX(CASE WHEN event_name = 'begin_checkout' THEN 1 ELSE 0 END) AS step3_begin_checkout,
        MAX(CASE WHEN event_name = 'add_payment_info' THEN 1 ELSE 0 END) AS step4_add_payment_info,
        MAX(CASE WHEN event_name = 'purchase_complete' THEN 1 ELSE 0 END) AS step5_purchase_complete
    FROM session_events
    WHERE event_sequence = 1
    GROUP BY 
        session_id,
        user_id,
        device_category,
        traffic_source,
        experiment_variant
),

funnel_stages AS (
    SELECT
        session_id,
        user_id,
        device_category,
        traffic_source,
        experiment_variant,
        step1_view_item,
        CASE WHEN step1_view_item = 1 AND step2_add_to_cart = 1 THEN 1 ELSE 0 END AS reached_cart,
        CASE WHEN step1_view_item = 1 AND step2_add_to_cart = 1 AND step3_begin_checkout = 1 THEN 1 ELSE 0 END AS reached_checkout,
        CASE WHEN step1_view_item = 1 AND step2_add_to_cart = 1 AND step3_begin_checkout = 1 AND step4_add_payment_info = 1 THEN 1 ELSE 0 END AS reached_payment,
        CASE WHEN step1_view_item = 1 AND step2_add_to_cart = 1 AND step3_begin_checkout = 1 AND step4_add_payment_info = 1 AND step5_purchase_complete = 1 THEN 1 ELSE 0 END AS reached_purchase
    FROM session_funnel_flags
)

SELECT
    device_category,
    traffic_source,
    experiment_variant,
    COUNT(DISTINCT session_id) AS total_sessions,
    SUM(step1_view_item) AS count_view_item,
    SUM(reached_cart) AS count_add_to_cart,
    SUM(reached_checkout) AS count_begin_checkout,
    SUM(reached_payment) AS count_add_payment,
    SUM(reached_purchase) AS count_purchase,
    ROUND(CAST(SUM(reached_cart) AS FLOAT) / NULLIF(SUM(step1_view_item), 0) * 100.0, 2) AS cart_conversion_rate,
    ROUND(CAST(SUM(reached_checkout) AS FLOAT) / NULLIF(SUM(reached_cart), 0) * 100.0, 2) AS checkout_conversion_rate,
    ROUND(CAST(SUM(reached_payment) AS FLOAT) / NULLIF(SUM(reached_checkout), 0) * 100.0, 2) AS payment_conversion_rate,
    ROUND(CAST(SUM(reached_purchase) AS FLOAT) / NULLIF(SUM(reached_payment), 0) * 100.0, 2) AS purchase_conversion_rate,
    ROUND(CAST(SUM(reached_purchase) AS FLOAT) / NULLIF(SUM(step1_view_item), 0) * 100.0, 2) AS overall_funnel_conversion_rate
FROM funnel_stages
GROUP BY
    device_category,
    traffic_source,
    experiment_variant;
