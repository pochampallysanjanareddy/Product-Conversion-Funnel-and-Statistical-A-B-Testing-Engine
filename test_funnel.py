"""Tests for Funnel Conversion Rates, Monotonicity, and Segment Breakdown."""
import pytest
import pandas as pd
from src.config import AnalyticsConfig
from src.data_generator import ClickstreamDataGenerator
from src.sql_pipeline import SQLAnalyticsPipeline
from src.funnel import FunnelAnalyzer

@pytest.fixture
def funnel_setup():
    config = AnalyticsConfig()
    gen = ClickstreamDataGenerator(config)
    df = gen.generate_events(num_users=3000, random_state=42)
    
    pipe = SQLAnalyticsPipeline(config)
    pipe.initialize_database(df)
    return FunnelAnalyzer(pipe)

def test_aggregate_funnel_monotonicity(funnel_setup):
    df_funnel = funnel_setup.get_aggregate_funnel()
    
    assert len(df_funnel) == 5
    sessions = df_funnel["sessions"].tolist()
    # Step-by-step count must be non-increasing
    for i in range(len(sessions) - 1):
        assert sessions[i] >= sessions[i+1], f"Funnel count increased from step {i} to {i+1}"

def test_segmented_funnel(funnel_setup):
    df_seg = funnel_setup.get_segmented_funnel("device_category")
    
    assert len(df_seg) > 0
    assert "device_category" in df_seg.columns
    assert "overall_conversion_rate_pct" in df_seg.columns
