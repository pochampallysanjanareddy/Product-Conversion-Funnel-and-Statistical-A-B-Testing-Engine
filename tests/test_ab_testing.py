"""Tests for Sample Ratio Mismatch (SRM), Proportion Z-Test, and Sample Sizing."""
import pytest
import numpy as np
from src.ab_testing import ABTestingEngine

def test_srm_check_passing():
    engine = ABTestingEngine(alpha=0.05)
    # Balanced 50/50 allocation with slight noise
    srm_res = engine.check_sample_ratio_mismatch(n_control=10020, n_treatment=9980)
    
    assert not srm_res["has_srm_bias"]
    assert srm_res["p_value"] > 0.05

def test_srm_check_failing():
    engine = ABTestingEngine(alpha=0.05)
    # Heavily biased allocation (e.g. 60/40)
    srm_res = engine.check_sample_ratio_mismatch(n_control=12000, n_treatment=8000)
    
    assert srm_res["has_srm_bias"]
    assert srm_res["p_value"] < 0.001

def test_proportion_z_test_significance():
    engine = ABTestingEngine(alpha=0.05)
    # 5.0% Control vs 6.0% Treatment on 20k users
    res = engine.evaluate_proportion_z_test(
        n_control=20000, conversions_control=1000,
        n_treatment=20000, conversions_treatment=1200
    )
    
    assert res["is_statistically_significant"]
    assert res["relative_lift_pct"] == 20.0
    assert res["z_statistic"] > 2.0
    assert res["p_value"] < 0.01

def test_sample_size_calculator():
    engine = ABTestingEngine()
    n_required = engine.calculate_required_sample_size(
        baseline_rate=0.05,
        mde_relative=0.10,
        power=0.80,
        alpha=0.05
    )
    
    assert n_required > 10000
    assert isinstance(n_required, int)
