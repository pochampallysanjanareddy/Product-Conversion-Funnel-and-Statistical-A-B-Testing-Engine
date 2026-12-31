# Product Conversion Funnel & Statistical A/B Testing Engine

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111.0-009688.svg)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35.0-FF4B4B.svg)](https://streamlit.io)
[![DuckDB](https://img.shields.io/badge/DuckDB-1.0+-yellow.svg)](https://duckdb.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

An enterprise product analytics and experimentation platform designed for high-scale clickstream modeling, multi-step conversion funnel optimization, cohort retention analysis, and rigorous statistical hypothesis testing.

The system features embedded analytical SQL pipelines with **Common Table Expressions (CTEs)** and **Window Functions (`ROW_NUMBER`, `LAG`, `LEAD`)**, combined with a **Frequentist Experimentation Engine (SRM checks, Pooled Z-tests, Welch's t-tests, and Statistical Power calculators)**.

---

## Analytical Architecture

```mermaid
flowchart TD
    A["Clickstream Event Logs<br>500,000+ Sessions, Multi-Device, User Tracking"] --> B["DuckDB In-Memory SQL Engine"]
    
    subgraph SQL_Pipelines ["Analytical SQL Pipelines"]
        B --> B1["conversion_funnel.sql<br>CTEs and Window Functions (ROW_NUMBER, LAG, LEAD)"]
        B --> B2["cohort_retention.sql<br>Acquisition Grouping and Day 0-60 Decay"]
        B --> B3["ab_experiment.sql<br>Variant Conversion and ARPU Aggregations"]
    end
    
    SQL_Pipelines --> C["FunnelAnalyzer<br>Step-to-Step Drop-Off and Bottleneck Detection"]
    SQL_Pipelines --> D["CohortAnalyzer<br>Triangular Retention Heatmaps and LTV Estimation"]
    SQL_Pipelines --> E["ABTestingEngine<br>Statistical Hypothesis Testing and SRM Validation"]
    
    subgraph Experimentation_Math ["Statistical Validation Suite"]
        E --> E1["Sample Ratio Mismatch (Chi-Square Goodness-of-Fit)"]
        E --> E2["Two-Sample Pooled Z-Test for Binary Proportions"]
        E --> E3["Welch Two-Sample t-Test and Mann-Whitney U for ARPU"]
        E --> E4["Statistical Power and Sample Sizing Calculator"]
    end
    
    C --> F["FastAPI REST Backend Service and Streamlit Analytics Dashboard"]
    D --> F
    E --> F
```

---

## Statistical Formulations

### 1. Two-Sample Pooled Proportion Z-Test
To evaluate binary conversion lift between Control ($n_1, x_1$) and Treatment ($n_2, x_2$):

$$p_{\text{pooled}} = \frac{x_1 + x_2}{n_1 + n_2}, \quad \text{SE}_{\text{pool}} = \sqrt{p_{\text{pooled}}(1 - p_{\text{pooled}})\left(\frac{1}{n_1} + \frac{1}{n_2}\right)}$$

$$Z = \frac{p_2 - p_1}{\text{SE}_{\text{pool}}}, \quad p\text{-value} = 2 \cdot (1 - \Phi(|Z|))$$

### 2. Sample Ratio Mismatch (SRM) Detection
To detect traffic allocation bias via Chi-Square Goodness-of-Fit ($\text{df}=1$):

$$\chi^2 = \sum_{i \in \{\text{control}, \text{treatment}\}} \frac{(O_i - E_i)^2}{E_i}, \quad \text{Reject allocation if } p < 0.001$$

### 3. Required Sample Size Calculation (Statistical Power Planning)
For a two-tailed test with significance $\alpha$ and power $1 - \beta$:

$$n = \frac{\left(Z_{\alpha/2}\sqrt{2\bar{p}(1 - \bar{p})} + Z_{\beta}\sqrt{p_1(1 - p_1) + p_2(1 - p_2)}\right)^2}{(p_2 - p_1)^2}$$

---

## Repository Structure

```
product-analytics-ab-testing/
├── README.md                 # Project architecture & statistical overview
├── requirements.txt          # Production dependencies
├── .env.example              # Environment configuration template
├── Dockerfile                # Production container deployment
├── app.py                    # Streamlit Executive Dashboard
├── api/
│   └── main.py               # FastAPI REST Backend Service
├── sql/
│   ├── conversion_funnel.sql # Funnel CTE with window functions
│   ├── cohort_retention.sql  # Cohort retention matrix query
│   └── ab_experiment.sql     # Variant conversion and revenue aggregations
├── src/
│   ├── config.py             # Statistical thresholds & path settings
│   ├── data_generator.py     # Clickstream event log synthesizer
│   ├── sql_pipeline.py       # DuckDB analytical connection engine
│   ├── funnel.py             # Multi-stage conversion and drop-off analyzer
│   ├── cohort.py             # Cohort retention matrix builder
│   └── ab_testing.py         # Statistical tests, SRM & power calculations
├── data/
│   └── clickstream_logs.csv  # Clickstream event dataset
└── tests/
    ├── test_sql_queries.py   # SQL syntax & DuckDB query execution tests
    ├── test_funnel.py        # Funnel stage calculations & monotonicity tests
    ├── test_cohort.py        # Cohort matrix structure & decay tests
    └── test_ab_testing.py    # Statistical tests, p-values & SRM tests
```

---

## License
Distributed under the MIT License. See [LICENSE](LICENSE) for details.
