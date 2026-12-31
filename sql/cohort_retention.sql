-- =========================================================================
-- User Acquisition Cohort Retention Matrix with Date Truncation & Indexing
-- =========================================================================

WITH user_first_activity AS (
    SELECT
        user_id,
        MIN(DATE(event_timestamp)) AS acquisition_date,
        STRFTIME(MIN(DATE(event_timestamp)), '%Y-%W') AS cohort_week
    FROM clickstream_events
    GROUP BY user_id
),

user_activity_days AS (
    SELECT DISTINCT
        e.user_id,
        DATE(e.event_timestamp) AS activity_date,
        f.cohort_week,
        f.acquisition_date,
        JULIANDAY(DATE(e.event_timestamp)) - JULIANDAY(f.acquisition_date) AS day_diff
    FROM clickstream_events e
    INNER JOIN user_first_activity f ON e.user_id = f.user_id
),

cohort_sizes AS (
    SELECT
        cohort_week,
        COUNT(DISTINCT user_id) AS total_cohort_users
    FROM user_first_activity
    GROUP BY cohort_week
)

SELECT
    a.cohort_week,
    c.total_cohort_users,
    COUNT(DISTINCT CASE WHEN a.day_diff = 0 THEN a.user_id END) AS day_0,
    COUNT(DISTINCT CASE WHEN a.day_diff = 1 THEN a.user_id END) AS day_1,
    COUNT(DISTINCT CASE WHEN a.day_diff = 7 THEN a.user_id END) AS day_7,
    COUNT(DISTINCT CASE WHEN a.day_diff = 14 THEN a.user_id END) AS day_14,
    COUNT(DISTINCT CASE WHEN a.day_diff = 30 THEN a.user_id END) AS day_30,
    COUNT(DISTINCT CASE WHEN a.day_diff = 60 THEN a.user_id END) AS day_60,
    ROUND(CAST(COUNT(DISTINCT CASE WHEN a.day_diff = 1 THEN a.user_id END) AS FLOAT) / c.total_cohort_users * 100.0, 2) AS ret_day_1_pct,
    ROUND(CAST(COUNT(DISTINCT CASE WHEN a.day_diff = 7 THEN a.user_id END) AS FLOAT) / c.total_cohort_users * 100.0, 2) AS ret_day_7_pct,
    ROUND(CAST(COUNT(DISTINCT CASE WHEN a.day_diff = 14 THEN a.user_id END) AS FLOAT) / c.total_cohort_users * 100.0, 2) AS ret_day_14_pct,
    ROUND(CAST(COUNT(DISTINCT CASE WHEN a.day_diff = 30 THEN a.user_id END) AS FLOAT) / c.total_cohort_users * 100.0, 2) AS ret_day_30_pct,
    ROUND(CAST(COUNT(DISTINCT CASE WHEN a.day_diff = 60 THEN a.user_id END) AS FLOAT) / c.total_cohort_users * 100.0, 2) AS ret_day_60_pct
FROM user_activity_days a
INNER JOIN cohort_sizes c ON a.cohort_week = c.cohort_week
GROUP BY a.cohort_week, c.total_cohort_users
ORDER BY a.cohort_week ASC;
