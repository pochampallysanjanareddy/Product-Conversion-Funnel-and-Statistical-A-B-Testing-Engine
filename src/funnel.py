"""Multi-Stage Conversion Funnel and Drop-Off Bottleneck Analyzer."""
import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional
from src.sql_pipeline import SQLAnalyticsPipeline

class FunnelAnalyzer:
    """Computes stage-by-stage user conversion, drop-off rates, and segment breakdowns."""

    def __init__(self, sql_pipeline: SQLAnalyticsPipeline):
        self.pipeline = sql_pipeline

    def get_aggregate_funnel(self, variant: Optional[str] = None) -> pd.DataFrame:
        """Computes total user and session counts across the 5 sequential funnel stages."""
        variant_filter = f"WHERE experiment_variant = '{variant}'" if variant else ""
        
        query = f"""
        WITH session_flags AS (
            SELECT
                session_id,
                MAX(CASE WHEN event_name = 'view_item' THEN 1 ELSE 0 END) AS s1,
                MAX(CASE WHEN event_name = 'add_to_cart' THEN 1 ELSE 0 END) AS s2,
                MAX(CASE WHEN event_name = 'begin_checkout' THEN 1 ELSE 0 END) AS s3,
                MAX(CASE WHEN event_name = 'add_payment_info' THEN 1 ELSE 0 END) AS s4,
                MAX(CASE WHEN event_name = 'purchase_complete' THEN 1 ELSE 0 END) AS s5
            FROM clickstream_events
            {variant_filter}
            GROUP BY session_id
        )
        SELECT
            SUM(s1) AS stage_1_view_item,
            SUM(CASE WHEN s1=1 AND s2=1 THEN 1 ELSE 0 END) AS stage_2_add_to_cart,
            SUM(CASE WHEN s1=1 AND s2=1 AND s3=1 THEN 1 ELSE 0 END) AS stage_3_begin_checkout,
            SUM(CASE WHEN s1=1 AND s2=1 AND s3=1 AND s4=1 THEN 1 ELSE 0 END) AS stage_4_add_payment_info,
            SUM(CASE WHEN s1=1 AND s2=1 AND s3=1 AND s4=1 AND s5=1 THEN 1 ELSE 0 END) AS stage_5_purchase_complete
        FROM session_flags;
        """
        result = self.pipeline.execute_query(query)
        row = result["data"].iloc[0]

        stages = [
            ("1. View Item", int(row["stage_1_view_item"])),
            ("2. Add to Cart", int(row["stage_2_add_to_cart"])),
            ("3. Begin Checkout", int(row["stage_3_begin_checkout"])),
            ("4. Add Payment", int(row["stage_4_add_payment_info"])),
            ("5. Purchase Complete", int(row["stage_5_purchase_complete"]))
        ]

        top_val = stages[0][1]
        funnel_records = []
        for i, (stage_name, count) in enumerate(stages):
            prev_count = stages[i-1][1] if i > 0 else count
            step_conv = (count / prev_count * 100.0) if prev_count > 0 else 0.0
            drop_off = (100.0 - step_conv) if i > 0 else 0.0
            overall_conv = (count / top_val * 100.0) if top_val > 0 else 0.0

            funnel_records.append({
                "stage": stage_name,
                "sessions": count,
                "step_conversion_pct": round(step_conv, 2),
                "step_drop_off_pct": round(drop_off, 2),
                "overall_conversion_pct": round(overall_conv, 2)
            })

        return pd.DataFrame(funnel_records)

    def get_segmented_funnel(self, segment_col: str = "device_category") -> pd.DataFrame:
        """Returns conversion rates grouped by demographic or technical segmentation."""
        query = f"""
        WITH session_flags AS (
            SELECT
                session_id,
                {segment_col},
                MAX(CASE WHEN event_name = 'view_item' THEN 1 ELSE 0 END) AS s1,
                MAX(CASE WHEN event_name = 'add_to_cart' THEN 1 ELSE 0 END) AS s2,
                MAX(CASE WHEN event_name = 'begin_checkout' THEN 1 ELSE 0 END) AS s3,
                MAX(CASE WHEN event_name = 'add_payment_info' THEN 1 ELSE 0 END) AS s4,
                MAX(CASE WHEN event_name = 'purchase_complete' THEN 1 ELSE 0 END) AS s5
            FROM clickstream_events
            GROUP BY session_id, {segment_col}
        )
        SELECT
            {segment_col},
            SUM(s1) AS total_view_items,
            SUM(CASE WHEN s1=1 AND s2=1 THEN 1 ELSE 0 END) AS total_cart,
            SUM(CASE WHEN s1=1 AND s2=1 AND s3=1 THEN 1 ELSE 0 END) AS total_checkout,
            SUM(CASE WHEN s1=1 AND s2=1 AND s3=1 AND s4=1 THEN 1 ELSE 0 END) AS total_payment,
            SUM(CASE WHEN s1=1 AND s2=1 AND s3=1 AND s4=1 AND s5=1 THEN 1 ELSE 0 END) AS total_purchases,
            ROUND(CAST(SUM(CASE WHEN s1=1 AND s2=1 AND s3=1 AND s4=1 AND s5=1 THEN 1 ELSE 0 END) AS FLOAT) / NULLIF(SUM(s1), 0) * 100.0, 2) AS overall_conversion_rate_pct
        FROM session_flags
        GROUP BY {segment_col}
        ORDER BY overall_conversion_rate_pct DESC;
        """
        result = self.pipeline.execute_query(query)
        return result["data"]
