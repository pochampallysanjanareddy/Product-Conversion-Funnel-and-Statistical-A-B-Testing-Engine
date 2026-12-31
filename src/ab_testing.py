"""Statistical A/B Testing, Hypothesis Testing, SRM Checks, and Power Analysis."""
import numpy as np
import pandas as pd
from scipy import stats
from typing import Dict, Any, Tuple, Optional
from src.sql_pipeline import SQLAnalyticsPipeline

class ABTestingEngine:
    """Rigorous experimentation framework for binary and continuous metrics."""

    def __init__(self, sql_pipeline: Optional[SQLAnalyticsPipeline] = None, alpha: float = 0.05):
        self.pipeline = sql_pipeline
        self.alpha = alpha

    def check_sample_ratio_mismatch(self, n_control: int, n_treatment: int, expected_ratio: float = 0.50) -> Dict[str, Any]:
        """
        Executes Chi-Square Goodness-of-Fit test to detect traffic allocation bias (SRM).
        Rejection threshold: p < 0.001
        """
        total = n_control + n_treatment
        expected_control = total * expected_ratio
        expected_treatment = total * (1.0 - expected_ratio)
        
        observed = np.array([n_control, n_treatment])
        expected = np.array([expected_control, expected_treatment])
        
        chi2_stat, p_value = stats.chisquare(f_obs=observed, f_exp=expected)
        has_srm = bool(p_value < 0.001)

        return {
            "n_control": n_control,
            "n_treatment": n_treatment,
            "chi2_statistic": round(float(chi2_stat), 4),
            "p_value": float(p_value),
            "has_srm_bias": has_srm,
            "status": "FAILED_SRM_DETECTED" if has_srm else "PASSED_VALID_ALLOCATION"
        }

    def evaluate_proportion_z_test(
        self,
        n_control: int,
        conversions_control: int,
        n_treatment: int,
        conversions_treatment: int
    ) -> Dict[str, Any]:
        """
        Two-Sample Pooled Z-Test for Binary Conversion Rates.
        Calculates test statistic, p-value, relative lift, and 95% confidence intervals.
        """
        p1 = conversions_control / n_control
        p2 = conversions_treatment / n_treatment
        
        # Pooled probability
        p_pool = (conversions_control + conversions_treatment) / (n_control + n_treatment)
        se_pool = np.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_control + 1.0 / n_treatment))
        
        # Z-statistic
        z_stat = (p2 - p1) / (se_pool + 1e-12)
        p_value = 2.0 * (1.0 - stats.norm.cdf(abs(z_stat)))

        # Relative and Absolute Lift
        absolute_diff = p2 - p1
        relative_lift_pct = (absolute_diff / (p1 + 1e-12)) * 100.0

        # 95% Confidence Interval for Difference
        z_critical = stats.norm.ppf(1.0 - self.alpha / 2.0)
        se_diff = np.sqrt((p1 * (1.0 - p1) / n_control) + (p2 * (1.0 - p2) / n_treatment))
        ci_lower = (absolute_diff - z_critical * se_diff) * 100.0
        ci_upper = (absolute_diff + z_critical * se_diff) * 100.0

        is_significant = bool(p_value < self.alpha)

        return {
            "control_conversion_rate_pct": round(p1 * 100.0, 4),
            "treatment_conversion_rate_pct": round(p2 * 100.0, 4),
            "absolute_lift_pct": round(absolute_diff * 100.0, 4),
            "relative_lift_pct": round(relative_lift_pct, 2),
            "z_statistic": round(float(z_stat), 4),
            "p_value": float(p_value),
            "ci_95_lower_pct": round(float(ci_lower), 4),
            "ci_95_upper_pct": round(float(ci_upper), 4),
            "is_statistically_significant": is_significant,
            "decision": "ACCEPT_TREATMENT_ROLLOUT" if (is_significant and relative_lift_pct > 0) else "RETAIN_CONTROL_NO_SIGNIFICANT_LIFT"
        }

    def evaluate_continuous_metric(
        self,
        values_control: np.ndarray,
        values_treatment: np.ndarray,
        metric_name: str = "Average_Order_Value"
    ) -> Dict[str, Any]:
        """
        Evaluates continuous revenue metrics using Welch's t-test and Mann-Whitney U test.
        """
        vals_c = np.asarray(values_control, dtype=float)
        vals_t = np.asarray(values_treatment, dtype=float)

        mean_c, mean_t = float(np.mean(vals_c)), float(np.mean(vals_t))
        median_c, median_t = float(np.median(vals_c)), float(np.median(vals_t))

        # Welch's t-test (unequal variance)
        t_stat, t_pval = stats.ttest_ind(vals_t, vals_c, equal_var=False)

        # Mann-Whitney U test (non-parametric rank sum)
        u_stat, u_pval = stats.mannwhitneyu(vals_t, vals_c, alternative="two-sided")

        rel_lift_pct = ((mean_t - mean_c) / (mean_c + 1e-12)) * 100.0
        is_significant = bool(t_pval < self.alpha)

        return {
            "metric": metric_name,
            "control_mean": round(mean_c, 2),
            "treatment_mean": round(mean_t, 2),
            "control_median": round(median_c, 2),
            "treatment_median": round(median_t, 2),
            "relative_lift_pct": round(rel_lift_pct, 2),
            "welch_t_statistic": round(float(t_stat), 4),
            "welch_p_value": float(t_pval),
            "mann_whitney_p_value": float(u_pval),
            "is_statistically_significant": is_significant
        }

    def calculate_required_sample_size(
        self,
        baseline_rate: float = 0.05,
        mde_relative: float = 0.10,
        power: float = 0.80,
        alpha: float = 0.05
    ) -> int:
        """
        Calculates required sample size per variant for two-tailed proportion testing:
        n = [Z_(alpha/2)*sqrt(2*p_bar*(1-p_bar)) + Z_beta*sqrt(p1*(1-p1) + p2*(1-p2))]^2 / (p2 - p1)^2
        """
        p1 = baseline_rate
        p2 = p1 * (1.0 + mde_relative)
        delta = abs(p2 - p1)
        
        z_alpha = stats.norm.ppf(1.0 - alpha / 2.0)
        z_beta = stats.norm.ppf(power)
        
        p_bar = (p1 + p2) / 2.0
        
        numerator = (
            z_alpha * np.sqrt(2 * p_bar * (1.0 - p_bar)) + 
            z_beta * np.sqrt(p1 * (1.0 - p1) + p2 * (1.0 - p2))
        ) ** 2
        
        n_per_variant = numerator / (delta ** 2)
        return int(np.ceil(n_per_variant))
