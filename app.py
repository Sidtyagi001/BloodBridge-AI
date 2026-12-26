"""BloodBridge AI — Branded Landing & Supply Intelligence Navigation Hub."""

from __future__ import annotations

import streamlit as st

from src.config.settings import COLORS, DEFAULT_HORIZON_DAYS, ORIGINAL_REPO_URL, REPO_URL
from src.models.demand_model import forecast_all_blood_groups
from src.models.inventory_engine import compute_inventory_summary
from src.analytics.supply_intelligence import build_integrated_supply_plan
from src.utils.formatting import fmt_int, fmt_pct
from src.visualization.ui_components import (
    apply_custom_css,
    get_active_datasets,
    get_active_thresholds,
    render_disclaimer_footer,
    render_hero,
    render_kpi,
    render_sidebar_brand,
)

st.set_page_config(
    page_title="BloodBridge AI — Blood Supply Intelligence",
    page_icon="🩸",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_custom_css()
render_sidebar_brand()

render_hero(
    "BloodBridge AI",
    "Connecting donor intelligence, blood demand forecasting, and inventory analytics.",
    badges=[
        ("Real Data: UCI Donor Benchmark (748 records)", "real"),
        ("Synthetic Demo: Demand · Inventory · Movements · Campaigns", "syn"),
    ],
)

datasets = get_active_datasets()
thresholds = get_active_thresholds()

donor_res = datasets["donor"]
demand_res = datasets["demand"]
inv_res = datasets["inventory"]

# Compute top-level KPIs strictly from active loaded datasets
donor_count_str = fmt_int(donor_res.summary["rows"]) if donor_res.is_valid else "Data Required"
return_rate_str = fmt_pct(donor_res.summary["positive_rate"]) if donor_res.is_valid else "N/A"

if demand_res.is_valid and inv_res.is_valid:
    fc_groups = forecast_all_blood_groups(demand_res.cleaned_df, horizon_days=DEFAULT_HORIZON_DAYS)
    inv_sum = compute_inventory_summary(inv_res.cleaned_df, thresholds=thresholds)
    plan = build_integrated_supply_plan(inv_sum, fc_groups, horizon_days=DEFAULT_HORIZON_DAYS)
    total_fc = fmt_int(fc_groups["forecast_demand"].sum())
    total_usable = fmt_int(inv_sum["usable_units"].sum())
    groups_attention = int((plan["shortage_risk"] != "Healthy").sum())
else:
    total_fc, total_usable, groups_attention = "Data Required", "Data Required", 0

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    render_kpi("Donors in Dataset", donor_count_str, "UCI RFMTC benchmark (real)", COLORS["teal"])
with c2:
    render_kpi("Observed Return Rate", return_rate_str, "Historical March 2007 rate", COLORS["navy"])
with c3:
    render_kpi(f"{DEFAULT_HORIZON_DAYS}-Day Forecast Demand", total_fc, "Synthetic hospital demo", COLORS["crimson"])
with c4:
    render_kpi("Usable Inventory", total_usable, "Synthetic batch snapshot", COLORS["teal"])
with c5:
    render_kpi(
        "Groups Needing Attention",
        str(groups_attention),
        "Warning or Critical risk",
        COLORS["critical"] if groups_attention > 0 else COLORS["healthy"],
    )

st.markdown("### Integrated Intelligence Platform")
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown(
        """
        #### 1. Donor Intelligence
        **Real UCI Benchmark Data**  
        Behavioural RFM segmentation, engagement scoring, tenure cohorts, and calibrated
        return-propensity models with feature importance & SHAP explainability.
        """
    )
    st.page_link("pages/02_Donor_Intelligence.py", label="Open Donor Intelligence →")

with col2:
    st.markdown(
        """
        #### 2. Blood Demand Forecasting
        **Synthetic Demo / CSV Upload**  
        Daily, weekly & monthly blood-group trends, surge detection, chronological backtesting
        (Naive, Moving Avg, Exponential Smoothing, Ridge Lag ML), and prediction intervals.
        """
    )
    st.page_link("pages/03_Demand_Forecasting.py", label="Open Demand Forecasting →")

with col3:
    st.markdown(
        """
        #### 3. Inventory Intelligence
        **Synthetic Demo / CSV Upload**  
        Blood-group availability, configurable minimum thresholds persisted in SQLite,
        incoming/outgoing stock movements, and shelf-life expiry-risk monitoring.
        """
    )
    st.page_link("pages/04_Inventory_Intelligence.py", label="Open Inventory Intelligence →")

st.divider()

col_a, col_b, col_c = st.columns(3)
with col_a:
    st.markdown("**Unified Executive View**")
    st.caption("See all three engines connected together with shortage indicators.")
    st.page_link("pages/01_Overview.py", label="Open Overview Dashboard →")
with col_b:
    st.markdown("**Interactive What-If Lab**")
    st.caption("Stress-test surges, delayed shipments & campaign drops safely.")
    st.page_link("pages/06_Scenario_Lab.py", label="Open Scenario Lab →")
with col_c:
    st.markdown("**Model Lab & Data Centre**")
    st.caption("Inspect calibration, ROC curves, CSV validation & data dictionaries.")
    st.page_link("pages/07_Model_Lab.py", label="Open Model Lab →")
    st.page_link("pages/08_Data_Centre.py", label="Open Data Centre →")

st.markdown("---")
st.caption(
    f"Transformed from [Predict_Blood_Donations]({ORIGINAL_REPO_URL}) into "
    f"[BloodBridge AI]({REPO_URL}) · Original notebook preserved in repository root."
)
render_disclaimer_footer(include_synthetic=True)
