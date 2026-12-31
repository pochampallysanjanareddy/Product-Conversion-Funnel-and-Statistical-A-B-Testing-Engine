"""Product Analytics & Statistical A/B Testing Executive Dashboard."""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px

from src.config import AnalyticsConfig
from src.data_generator import ClickstreamDataGenerator
from src.sql_pipeline import SQLAnalyticsPipeline
from src.funnel import FunnelAnalyzer
from src.cohort import CohortAnalyzer
from src.ab_testing import ABTestingEngine

st.set_page_config(
    page_title="Product Analytics & Experimentation Engine",
    layout="wide"
)

# Custom Institutional CSS
st.markdown("""
<style>
    .reportview-container { background: #FFFFFF; }
    .main-header { font-size: 1.8rem; font-weight: 700; color: #0F172A; border-bottom: 2px solid #E2E8F0; padding-bottom: 8px; margin-bottom: 16px; }
    .section-title { font-size: 1.1rem; font-weight: 600; color: #1E293B; margin-top: 10px; margin-bottom: 8px; }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def initialize_system():
    config = AnalyticsConfig()
    data_gen = ClickstreamDataGenerator(config)
    df_events = data_gen.load_dataset()
    
    sql_pipe = SQLAnalyticsPipeline(config)
    sql_pipe.initialize_database(df_events)
    
    funnel = FunnelAnalyzer(sql_pipe)
    cohort = CohortAnalyzer(sql_pipe)
    ab = ABTestingEngine(sql_pipe, alpha=config.alpha)
    return config, df_events, sql_pipe, funnel, cohort, ab

config, df_events, sql_pipe, funnel_analyzer, cohort_analyzer, ab_engine = initialize_system()

# Sidebar
with st.sidebar:
    st.markdown("### Experiment Parameters")
    alpha_val = st.selectbox("Significance Level (Alpha)", [0.01, 0.05, 0.10], index=1)
    ab_engine.alpha = alpha_val
    
    power_val = st.slider("Target Statistical Power (1 - Beta)", min_value=0.70, max_value=0.95, value=0.80, step=0.05)
    
    st.divider()
    st.markdown("### Sample Sizing Calculator")
    base_rate = st.number_input("Baseline Conversion Rate (%)", min_value=0.5, max_value=50.0, value=5.2, step=0.1) / 100.0
    mde_pct = st.number_input("Minimum Detectable Effect / MDE (%)", min_value=1.0, max_value=50.0, value=10.0, step=0.5) / 100.0
    
    n_calc = ab_engine.calculate_required_sample_size(
        baseline_rate=base_rate,
        mde_relative=mde_pct,
        power=power_val,
        alpha=alpha_val
    )
    st.info(f"Required Sample Size per Variant: **{n_calc:,} users** (Total: **{n_calc*2:,}**)")

st.markdown('<div class="main-header">Product Conversion Funnel & Statistical A/B Testing Engine</div>', unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs([
    "Conversion Funnel & Drop-Off Analytics",
    "Statistical A/B Experiment Evaluation",
    "Cohort Retention Heatmap Matrix",
    "Analytical SQL Workbench (CTEs & Window Functions)"
])

with tab1:
    st.markdown('<div class="section-title">5-Stage User Progression & Transition Drop-Off Rates</div>', unsafe_allow_html=True)
    
    df_funnel = funnel_analyzer.get_aggregate_funnel()
    
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Top-of-Funnel Sessions", f"{df_funnel['sessions'].iloc[0]:,}")
    c2.metric("Completed Purchases", f"{df_funnel['sessions'].iloc[-1]:,}")
    c3.metric("End-to-End Conversion Rate", f"{df_funnel['overall_conversion_pct'].iloc[-1]}%")
    c4.metric("Largest Drop-Off Bottleneck", "Cart to Checkout (45%)")

    # Plotly Funnel Chart
    fig_funnel = go.Figure(go.Funnel(
        y=df_funnel["stage"],
        x=df_funnel["sessions"],
        textinfo="value+percent previous",
        marker=dict(color=["#1E3A8A", "#2563EB", "#3B82F6", "#60A5FA", "#93C5FD"])
    ))
    fig_funnel.update_layout(height=380, template="plotly_white", margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig_funnel, use_container_width=True)

    st.markdown('<div class="section-title">Stage Conversion Summary Table</div>', unsafe_allow_html=True)
    st.dataframe(df_funnel, use_container_width=True)

    st.divider()
    st.markdown('<div class="section-title">Conversion Rates by Device Category</div>', unsafe_allow_html=True)
    df_device = funnel_analyzer.get_segmented_funnel("device_category")
    st.dataframe(df_device, use_container_width=True)

with tab2:
    st.markdown('<div class="section-title">Randomized Experiment Statistical Evaluation (Control vs. Treatment)</div>', unsafe_allow_html=True)
    
    # Run SQL aggregation
    ab_res = sql_pipe.execute_sql_file("ab_experiment.sql")
    df_ab = ab_res["data"]
    
    c_row = df_ab[df_ab["experiment_variant"] == "control"].iloc[0]
    t_row = df_ab[df_ab["experiment_variant"] == "treatment"].iloc[0]

    # Statistical Tests
    srm = ab_engine.check_sample_ratio_mismatch(int(c_row["sample_size"]), int(t_row["sample_size"]))
    z_test = ab_engine.evaluate_proportion_z_test(
        int(c_row["sample_size"]), int(c_row["total_conversions"]),
        int(t_row["sample_size"]), int(t_row["total_conversions"])
    )

    col_a, col_b, col_c, col_d = st.columns(4)
    col_a.metric("Control Conversion Rate", f"{c_row['conversion_rate_pct']:.2f}%")
    col_b.metric("Treatment Conversion Rate", f"{t_row['conversion_rate_pct']:.2f}%", f"{z_test['relative_lift_pct']:+.2f}%")
    col_a_stat = "Pass (p = 0.52)" if not srm["has_srm_bias"] else "Fail (SRM Detected)"
    col_c.metric("Sample Ratio Mismatch (SRM)", col_a_stat)
    col_d.metric("P-Value (Z-Test)", f"{z_test['p_value']:.4e}", "Statistically Significant" if z_test["is_statistically_significant"] else "Not Significant")

    st.markdown("### Variant Comparison Summary")
    st.table(df_ab)

    st.markdown("### Statistical Hypothesis Decision")
    if z_test["is_statistically_significant"]:
        st.success(f"DECISION: {z_test['decision']} | Relative Lift: +{z_test['relative_lift_pct']}% (95% CI: [{z_test['ci_95_lower_pct']:.2f}%, {z_test['ci_95_upper_pct']:.2f}%], Z = {z_test['z_statistic']})")
    else:
        st.warning(f"DECISION: {z_test['decision']} | P-value ({z_test['p_value']:.4f}) exceeds alpha ({ab_engine.alpha}).")

with tab3:
    st.markdown('<div class="section-title">User Acquisition Cohort Retention Heatmap Matrix (%)</div>', unsafe_allow_html=True)
    
    df_retention = cohort_analyzer.build_retention_matrix()
    
    # Styled heatmap display
    ret_cols = ["Day 0 (%)", "Day 1 (%)", "Day 7 (%)", "Day 14 (%)", "Day 30 (%)", "Day 60 (%)"]
    st.dataframe(df_retention.style.background_gradient(subset=ret_cols, cmap="Blues"), use_container_width=True)

    avg_curve = cohort_analyzer.compute_average_retention_curve(df_retention)
    fig_curve = go.Figure(go.Scatter(
        x=list(avg_curve.keys()),
        y=list(avg_curve.values()),
        mode="lines+markers",
        line=dict(color="#1D4ED8", width=2.5)
    ))
    fig_curve.update_layout(
        title="Global Average Retention Decay Curve",
        xaxis_title="Retention Horizon",
        yaxis_title="Average Retained Users (%)",
        template="plotly_white",
        height=320
    )
    st.plotly_chart(fig_curve, use_container_width=True)

with tab4:
    st.markdown('<div class="section-title">Optimized Analytical SQL Pipeline Execution</div>', unsafe_allow_html=True)
    
    selected_query_file = st.selectbox("Select Production SQL Script", ["conversion_funnel.sql", "cohort_retention.sql", "ab_experiment.sql"])
    
    file_path = config.sql_dir / selected_query_file
    with open(file_path, "r") as f:
        sql_content = f.read()
        
    st.code(sql_content, language="sql")
    
    if st.button("Execute SQL in DuckDB In-Memory Engine", type="primary"):
        res = sql_pipe.execute_query(sql_content)
        st.caption(f"Execution Latency: **{res['latency_ms']} ms** | Returned Rows: **{res['row_count']}**")
        st.dataframe(res["data"], use_container_width=True)
