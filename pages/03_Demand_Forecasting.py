"""Page 03 — Engine 2: Blood Demand Forecasting."""

from __future__ import annotations

import streamlit as st

from src.config.settings import BLOOD_GROUPS, COLORS
from src.models.demand_model import (
    FORECAST_MODELS,
    detect_demand_surges,
    forecast_all_blood_groups,
    forecast_demand,
)
from src.utils.formatting import fmt_float, fmt_int
from src.visualization.charts import chart_demand_by_group, chart_demand_forecast
from src.visualization.ui_components import (
    apply_custom_css,
    get_active_datasets,
    render_disclaimer_footer,
    render_hero,
    render_kpi,
    render_sidebar_brand,
)

st.set_page_config(page_title="Demand Forecasting · BloodBridge AI", page_icon="🩸", layout="wide")
apply_custom_css()
render_sidebar_brand()

datasets = get_active_datasets()
demand_res = datasets["demand"]
origin_label = "User Upload" if datasets["demand_origin"] == "USER_UPLOAD" else "Synthetic Demonstration Data"

render_hero(
    "Engine 2 · Blood Demand Forecasting",
    "Chronological time-series forecasting, expanding-window backtesting, surge detection & uncertainty intervals.",
    badges=[(origin_label, "real" if origin_label == "User Upload" else "syn")],
)

if not demand_res.is_valid:
    st.error("Valid demand data is required. Visit the Data Centre to inspect or upload records.")
    st.stop()

demand_df = demand_res.cleaned_df

f1, f2, f3 = st.columns([1.2, 1, 1.3])
selected_bg = f1.selectbox("Blood Group", ["ALL"] + BLOOD_GROUPS)
horizon = f2.slider("Forecast Horizon (days)", 7, 30, 14)
model_choice = f3.selectbox("Forecasting Model", ["Auto (Best CV MAE)"] + list(FORECAST_MODELS.keys()))

chosen_model = None if model_choice.startswith("Auto") else model_choice
res = forecast_demand(demand_df, blood_group=selected_bg, horizon_days=horizon, selected_model=chosen_model)

best_metrics = res.model_comparison.iloc[0] if not res.model_comparison.empty else None
c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi(f"{horizon}d Forecast Total", fmt_int(res.expected_total_demand), f"Series: {selected_bg}", COLORS["crimson"])
with c2:
    render_kpi("Daily Avg Forecast", fmt_float(res.expected_total_demand / max(horizon, 1), 1), f"Model: {res.best_model}", COLORS["navy"])
with c3:
    wape_str = f"{best_metrics['wape_pct']:.1f}%" if best_metrics is not None and best_metrics["wape_pct"] == best_metrics["wape_pct"] else "N/A"
    render_kpi("Best CV WAPE", wape_str, "Chronological expanding CV", COLORS["teal"])
with c4:
    surges = detect_demand_surges(demand_df, z_threshold=2.0)
    render_kpi("Historical Surges", str(len(surges)), "Days with z-score ≥ 2.0", COLORS["amber"])

st.plotly_chart(chart_demand_forecast(res.history, res.forecast, label=selected_bg), use_container_width=True)

tab1, tab2, tab3, tab4 = st.tabs(
    ["Model Comparison (CV)", "Blood-Group Forecast", "Seasonality & Surges", "Forecast Table"]
)

with tab1:
    st.markdown("#### Expanding-Window Chronological Cross-Validation (No Random Shuffling)")
    st.dataframe(res.model_comparison, use_container_width=True, hide_index=True)
    st.caption("Lower MAE, RMSE, and WAPE indicate stronger historical accuracy. Evaluation always respects chronological order.")

with tab2:
    fc_groups = forecast_all_blood_groups(demand_df, horizon_days=horizon)
    col1, col2 = st.columns([1.2, 1])
    with col1:
        st.dataframe(fc_groups, use_container_width=True, hide_index=True)
    with col2:
        st.plotly_chart(chart_demand_by_group(demand_df), use_container_width=True)

with tab3:
    st.markdown("#### Detected Demand Surge Days (z-score ≥ 2.0 vs. 14-day rolling mean)")
    if surges.empty:
        st.info("No historical surge days detected above the threshold.")
    else:
        st.dataframe(surges.head(15), use_container_width=True, hide_index=True)

with tab4:
    st.dataframe(res.forecast, use_container_width=True, hide_index=True)

render_disclaimer_footer(include_synthetic=(datasets["demand_origin"] != "USER_UPLOAD"))
