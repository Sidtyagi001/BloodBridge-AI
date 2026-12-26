"""Page 06 — Interactive What-If Scenario Lab."""

from __future__ import annotations

import streamlit as st

from src.analytics.supply_intelligence import build_integrated_supply_plan
from src.config.settings import BLOOD_GROUPS, COLORS
from src.data.database import load_saved_scenarios, save_scenario
from src.models.demand_model import forecast_all_blood_groups
from src.models.inventory_engine import compute_inventory_summary
from src.simulation.scenario_simulator import ScenarioParams, run_what_if_scenario
from src.utils.formatting import fmt_int
from src.visualization.charts import chart_scenario_comparison
from src.visualization.ui_components import (
    apply_custom_css,
    get_active_datasets,
    get_active_thresholds,
    render_disclaimer_footer,
    render_hero,
    render_kpi,
    render_sidebar_brand,
)

st.set_page_config(page_title="Scenario Lab · BloodBridge AI", page_icon="🩸", layout="wide")
apply_custom_css()
render_sidebar_brand()

render_hero(
    "What-If Scenario Lab",
    "Explore hypothetical demand surges, shipment delays, and campaign disruptions — clearly separated from actual predictions.",
    badges=[("Hypothetical Simulation Only", "alert"), ("Synthetic Base Plan", "syn")],
)

datasets = get_active_datasets()
thresholds = get_active_thresholds()
if not (datasets["demand"].is_valid and datasets["inventory"].is_valid):
    st.error("Valid demand and inventory datasets are required.")
    st.stop()

horizon = st.sidebar.slider("Baseline Horizon (days)", 7, 30, 14)
preset = st.sidebar.selectbox(
    "Scenario Preset",
    [
        "Custom",
        "Demand Surge (+20%)",
        "Severe Surge (+50%)",
        "O- Acute Demand Spike (+45%)",
        "Holiday Drop & Delayed Shipment",
        "Campaign Postponed + Stock -15%",
    ],
)

# Defaults based on preset
d_inc, s_inc, sp_bg, sp_inc, st_dec, delay_u, drop_p, postponed = 0, 0, "None", 0, 0, 0, 0, False
if preset == "Demand Surge (+20%)":
    d_inc = 20
elif preset == "Severe Surge (+50%)":
    d_inc = 50
elif preset == "O- Acute Demand Spike (+45%)":
    sp_bg, sp_inc = "O-", 45
elif preset == "Holiday Drop & Delayed Shipment":
    s_inc, drop_p, delay_u = 15, 25, 90
elif preset == "Campaign Postponed + Stock -15%":
    postponed, st_dec = True, 15

with st.expander("Adjust Hypothetical Assumptions", expanded=True):
    c1, c2, c3 = st.columns(3)
    with c1:
        scenario_name = st.text_input("Scenario Name", value=preset if preset != "Custom" else "Custom Stress Test")
        demand_inc = st.slider("Global Demand Increase (%)", 0, 80, d_inc, step=5)
        seasonal_inc = st.slider("Seasonal Demand Uplift (%)", 0, 40, s_inc, step=5)
    with c2:
        spec_bg = st.selectbox("Specific Blood Group Surge", ["None"] + BLOOD_GROUPS, index=(["None"] + BLOOD_GROUPS).index(sp_bg))
        spec_surge = st.slider("Selected Group Surge (%)", 0, 100, sp_inc, step=5)
        stock_dec = st.slider("Available Stock Decrease (%)", 0, 50, st_dec, step=5)
    with c3:
        delayed_units = st.slider("Delayed Incoming Shipment (units)", 0, 300, delay_u, step=10)
        donor_drop = st.slider("Donor Participation Drop (%)", 0, 60, drop_p, step=5)
        postpone_cmp = st.checkbox("Campaign Postponed", value=postponed)
        planned_units = st.number_input("Hypothetical Planned Campaign Units", 0, 500, 60, step=10)

inv_summary = compute_inventory_summary(datasets["inventory"].cleaned_df, thresholds=thresholds)
fc_groups = forecast_all_blood_groups(datasets["demand"].cleaned_df, horizon_days=horizon)
base_plan = build_integrated_supply_plan(inv_summary, fc_groups, horizon_days=horizon)

params = ScenarioParams(
    name=scenario_name,
    demand_increase_pct=float(demand_inc),
    seasonal_increase_pct=float(seasonal_inc),
    specific_group=spec_bg,
    specific_group_surge_pct=float(spec_surge),
    stock_decrease_pct=float(stock_dec),
    delayed_shipment_units=int(delayed_units),
    donor_participation_drop_pct=float(donor_drop),
    campaign_postponed=bool(postpone_cmp),
    planned_campaign_units=int(planned_units),
)
sim_df, summary = run_what_if_scenario(base_plan, params)

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi(
        "Scenario Demand",
        fmt_int(summary["scenario_total_demand"]),
        f"Base: {fmt_int(summary['base_total_demand'])}",
        COLORS["crimson"],
    )
with k2:
    render_kpi(
        "Scenario Usable Stock",
        fmt_int(summary["scenario_usable_stock"]),
        f"Base: {fmt_int(summary['base_usable_stock'])}",
        COLORS["navy"],
    )
with k3:
    render_kpi(
        "Conservative Gap",
        fmt_int(summary["scenario_total_gap"]),
        f"Base gap: {fmt_int(summary['base_total_gap'])}",
        COLORS["critical"] if summary["scenario_total_gap"] > 0 else COLORS["healthy"],
    )
with k4:
    render_kpi(
        "Hypothetical Campaign Inflow",
        fmt_int(summary["hypothetical_campaign_inflow"]),
        "Shown separately from stock",
        COLORS["amber"],
    )

st.plotly_chart(chart_scenario_comparison(sim_df), use_container_width=True)

st.markdown("#### Scenario Impact by Blood Group")
display_cols = [
    "blood_group",
    "forecast_demand",
    "scenario_demand",
    "scenario_usable_stock",
    "hypothetical_campaign_inflow",
    "scenario_gap_conservative",
    "scenario_balance_with_campaign",
    "scenario_severity",
]
st.dataframe(sim_df[display_cols], use_container_width=True, hide_index=True)

col_s1, col_s2 = st.columns([1, 2])
with col_s1:
    if st.button("Save Scenario Snapshot to SQLite"):
        save_scenario(summary["scenario_name"], summary["assumptions"], summary)
        st.success(f"Saved scenario '{summary['scenario_name']}'.")
with col_s2:
    st.caption(summary["disclaimer"])

saved = load_saved_scenarios(limit=8)
if saved:
    with st.expander(f"Saved Scenario Snapshots ({len(saved)})"):
        for item in saved:
            st.markdown(
                f"- **{item['name']}** ({item['created_at'][:19]} UTC) — "
                f"Scenario Gap: `{item['summary'].get('scenario_total_gap', 'N/A')}` units · "
                f"Groups at risk: `{item['summary'].get('groups_at_risk_scenario', 'N/A')}`"
            )

render_disclaimer_footer(include_synthetic=True)
