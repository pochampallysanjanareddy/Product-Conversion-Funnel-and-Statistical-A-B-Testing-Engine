"""FastAPI REST Service for Product Analytics, Funnel Analysis, and A/B Testing."""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
import pandas as pd

from src.config import AnalyticsConfig
from src.data_generator import ClickstreamDataGenerator
from src.sql_pipeline import SQLAnalyticsPipeline
from src.funnel import FunnelAnalyzer
from src.cohort import CohortAnalyzer
from src.ab_testing import ABTestingEngine

app = FastAPI(
    title="Product Analytics & Statistical A/B Testing API",
    description="Multi-stage conversion funnel analytics, cohort retention matrices, and hypothesis testing.",
    version="1.0.0"
)

config = AnalyticsConfig()
data_gen = ClickstreamDataGenerator(config)
df_events = data_gen.load_dataset()

sql_pipe = SQLAnalyticsPipeline(config)
sql_pipe.initialize_database(df_events)

funnel_analyzer = FunnelAnalyzer(sql_pipe)
cohort_analyzer = CohortAnalyzer(sql_pipe)
ab_engine = ABTestingEngine(sql_pipe, alpha=config.alpha)

class PowerCalcRequest(BaseModel):
    baseline_conversion_rate: float = Field(0.05, ge=0.001, le=0.99, example=0.05)
    minimum_detectable_effect_pct: float = Field(10.0, ge=1.0, le=100.0, example=10.0)
    statistical_power: float = Field(0.80, ge=0.50, le=0.99, example=0.80)
    alpha: float = Field(0.05, ge=0.001, le=0.10, example=0.05)

@app.get("/health")
def health_check():
    return {
        "status": "operational",
        "total_clickstream_events": len(df_events),
        "unique_users": int(df_events["user_id"].nunique()),
        "unique_sessions": int(df_events["session_id"].nunique())
    }

@app.get("/funnel/aggregate")
def get_funnel_metrics(variant: Optional[str] = None):
    """Computes overall funnel progression and step-by-step drop-off percentages."""
    try:
        df_funnel = funnel_analyzer.get_aggregate_funnel(variant=variant)
        return df_funnel.to_dict(orient="records")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/funnel/segmented")
def get_segmented_funnel(segment_by: str = "device_category"):
    """Returns funnel conversion rates segmented by device, traffic source, or country."""
    valid_segments = {"device_category", "traffic_source", "country"}
    if segment_by not in valid_segments:
        raise HTTPException(status_code=400, detail=f"Invalid segment_by. Must be one of {valid_segments}")

    try:
        df_seg = funnel_analyzer.get_segmented_funnel(segment_col=segment_by)
        return df_seg.to_dict(orient="records")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/cohorts/retention-matrix")
def get_cohort_matrix():
    """Generates weekly user acquisition cohort retention matrix."""
    try:
        df_cohort = cohort_analyzer.build_retention_matrix()
        return df_cohort.to_dict(orient="records")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/ab-test/evaluate")
def evaluate_ab_experiment():
    """Aggregates experiment variants and executes Z-test, SRM test, and Welch t-test."""
    try:
        res = sql_pipe.execute_sql_file("ab_experiment.sql")
        df_ab = res["data"]
        
        c_row = df_ab[df_ab["experiment_variant"] == "control"].iloc[0]
        t_row = df_ab[df_ab["experiment_variant"] == "treatment"].iloc[0]

        # SRM Test
        srm_result = ab_engine.check_sample_ratio_mismatch(
            n_control=int(c_row["sample_size"]),
            n_treatment=int(t_row["sample_size"])
        )

        # Proportion Z-Test
        z_test_result = ab_engine.evaluate_proportion_z_test(
            n_control=int(c_row["sample_size"]),
            conversions_control=int(c_row["total_conversions"]),
            n_treatment=int(t_row["sample_size"]),
            conversions_treatment=int(t_row["total_conversions"])
        )

        return {
            "experiment_summary": df_ab.to_dict(orient="records"),
            "sample_ratio_mismatch_check": srm_result,
            "conversion_rate_hypothesis_test": z_test_result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ab-test/sample-size-calculator")
def calculate_sample_size(req: PowerCalcRequest):
    """Calculates required sample size per variant for statistical power planning."""
    n_required = ab_engine.calculate_required_sample_size(
        baseline_rate=req.baseline_conversion_rate,
        mde_relative=req.minimum_detectable_effect_pct / 100.0,
        power=req.statistical_power,
        alpha=req.alpha
    )
    return {
        "required_sample_size_per_variant": n_required,
        "total_required_sample_size": n_required * 2,
        "parameters": req.dict()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
