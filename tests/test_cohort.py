"""Tests for Cohort Retention Matrix and Average Retention Decay."""
import pytest
import pandas as pd
from src.config import AnalyticsConfig
from src.data_generator import ClickstreamDataGenerator
from src.sql_pipeline import SQLAnalyticsPipeline
from src.cohort import CohortAnalyzer

@pytest.fixture
def cohort_setup():
    config = AnalyticsConfig()
    gen = ClickstreamDataGenerator(config)
    df = gen.generate_events(num_users=3000, random_state=42)
    
    pipe = SQLAnalyticsPipeline(config)
    pipe.initialize_database(df)
    return CohortAnalyzer(pipe)

def test_cohort_matrix_structure(cohort_setup):
    df_cohort = cohort_setup.build_retention_matrix()
    
    assert len(df_cohort) > 0
    assert "cohort_period" in df_cohort.columns
    assert "cohort_size" in df_cohort.columns
    assert "Day 0 (%)" in df_cohort.columns
    assert "Day 1 (%)" in df_cohort.columns

def test_average_retention_decay(cohort_setup):
    df_cohort = cohort_setup.build_retention_matrix()
    curve = cohort_setup.compute_average_retention_curve(df_cohort)
    
    assert "Day 0 (%)" in curve
    assert curve["Day 0 (%)"] == 100.0
    assert curve["Day 1 (%)"] <= 100.0
