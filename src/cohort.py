"""User Acquisition Cohort Retention Matrix and Churn Analytics."""
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
from src.sql_pipeline import SQLAnalyticsPipeline

class CohortAnalyzer:
    """Constructs dynamic retention matrices and tracks longitudinal customer engagement."""

    def __init__(self, sql_pipeline: SQLAnalyticsPipeline):
        self.pipeline = sql_pipeline

    def build_retention_matrix(self) -> pd.DataFrame:
        """
        Executes cohort retention query returning cohort sizes and percentage retention
        across Day 0, 1, 7, 14, 30, and 60.
        """
        query = """
        WITH user_first_date AS (
            SELECT
                user_id,
                MIN(event_timestamp) AS first_event_time
            FROM clickstream_events
            GROUP BY user_id
        ),
        user_activity AS (
            SELECT DISTINCT
                e.user_id,
                DATE_TRUNC('week', f.first_event_time) AS cohort_week,
                CAST(DATE_DIFF('day', f.first_event_time, e.event_timestamp) AS INTEGER) AS day_diff
            FROM clickstream_events e
            JOIN user_first_date f ON e.user_id = f.user_id
        ),
        cohort_counts AS (
            SELECT
                cohort_week,
                COUNT(DISTINCT user_id) AS cohort_size,
                COUNT(DISTINCT CASE WHEN day_diff = 0 THEN user_id END) AS day_0,
                COUNT(DISTINCT CASE WHEN day_diff = 1 THEN user_id END) AS day_1,
                COUNT(DISTINCT CASE WHEN day_diff BETWEEN 6 AND 8 THEN user_id END) AS day_7,
                COUNT(DISTINCT CASE WHEN day_diff BETWEEN 13 AND 15 THEN user_id END) AS day_14,
                COUNT(DISTINCT CASE WHEN day_diff BETWEEN 28 AND 32 THEN user_id END) AS day_30,
                COUNT(DISTINCT CASE WHEN day_diff BETWEEN 55 AND 65 THEN user_id END) AS day_60
            FROM user_activity
            GROUP BY cohort_week
        )
        SELECT
            STRFTIME(cohort_week, '%Y-W%W') AS cohort_period,
            cohort_size,
            ROUND(CAST(day_0 AS FLOAT) / cohort_size * 100.0, 1) AS "Day 0 (%)",
            ROUND(CAST(day_1 AS FLOAT) / cohort_size * 100.0, 1) AS "Day 1 (%)",
            ROUND(CAST(day_7 AS FLOAT) / cohort_size * 100.0, 1) AS "Day 7 (%)",
            ROUND(CAST(day_14 AS FLOAT) / cohort_size * 100.0, 1) AS "Day 14 (%)",
            ROUND(CAST(day_30 AS FLOAT) / cohort_size * 100.0, 1) AS "Day 30 (%)",
            ROUND(CAST(day_60 AS FLOAT) / cohort_size * 100.0, 1) AS "Day 60 (%)"
        FROM cohort_counts
        ORDER BY cohort_week ASC;
        """
        result = self.pipeline.execute_query(query)
        return result["data"]

    def compute_average_retention_curve(self, retention_df: pd.DataFrame) -> Dict[str, float]:
        """Calculates global average retention benchmark per period."""
        cols = ["Day 0 (%)", "Day 1 (%)", "Day 7 (%)", "Day 14 (%)", "Day 30 (%)", "Day 60 (%)"]
        avg_curve = {}
        for col in cols:
            if col in retention_df.columns:
                avg_curve[col] = round(float(retention_df[col].mean()), 2)
        return avg_curve
