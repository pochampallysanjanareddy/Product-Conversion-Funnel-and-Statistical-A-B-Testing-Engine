"""Tests verifying SQL file execution, syntax, and schema correctness in DuckDB."""
import pytest
import pandas as pd
from src.config import AnalyticsConfig
from src.data_generator import ClickstreamDataGenerator
from src.sql_pipeline import SQLAnalyticsPipeline

@pytest.fixture
def initialized_pipeline():
    config = AnalyticsConfig()
    gen = ClickstreamDataGenerator(config)
    df = gen.generate_events(num_users=2000, random_state=42)
    
    pipe = SQLAnalyticsPipeline(config)
    pipe.initialize_database(df)
    return pipe

def test_conversion_funnel_sql_execution(initialized_pipeline):
    res = initialized_pipeline.execute_sql_file("conversion_funnel.sql")
    df = res["data"]
    
    assert len(df) > 0
    assert "total_sessions" in df.columns
    assert "count_view_item" in df.columns
    assert "count_purchase" in df.columns
    assert "overall_funnel_conversion_rate" in df.columns

def test_ab_experiment_sql_execution(initialized_pipeline):
    res = initialized_pipeline.execute_sql_file("ab_experiment.sql")
    df = res["data"]
    
    assert len(df) == 2  # Control and Treatment
    assert set(df["experiment_variant"].tolist()) == {"control", "treatment"}
    assert "sample_size" in df.columns
    assert "conversion_rate_pct" in df.columns
