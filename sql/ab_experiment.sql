-- =========================================================================
-- A/B Experimentation Aggregation Query (Control vs Treatment Variant)
-- =========================================================================

WITH user_experiment_summary AS (
    SELECT
        user_id,
        experiment_variant,
        device_category,
        traffic_source,
        MAX(CASE WHEN event_name = 'purchase_complete' THEN 1 ELSE 0 END) AS has_converted,
        SUM(COALESCE(purchase_amount_usd, 0.0)) AS total_revenue_usd,
        COUNT(DISTINCT session_id) AS total_sessions,
        COUNT(event_name) AS total_events
    FROM clickstream_events
    WHERE experiment_variant IN ('control', 'treatment')
    GROUP BY
        user_id,
        experiment_variant,
        device_category,
        traffic_source
)

SELECT
    experiment_variant,
    COUNT(DISTINCT user_id) AS sample_size,
    SUM(has_converted) AS total_conversions,
    ROUND(CAST(SUM(has_converted) AS FLOAT) / COUNT(DISTINCT user_id) * 100.0, 4) AS conversion_rate_pct,
    ROUND(SUM(total_revenue_usd), 2) AS total_gross_revenue_usd,
    ROUND(AVG(total_revenue_usd), 2) AS arpu_usd,
    ROUND(AVG(CASE WHEN has_converted = 1 THEN total_revenue_usd END), 2) AS aov_usd,
    ROUND(AVG(total_sessions), 2) AS avg_sessions_per_user
FROM user_experiment_summary
GROUP BY experiment_variant
ORDER BY experiment_variant ASC;
