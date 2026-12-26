"""Page 05 — Connected Shortage Analysis & Operational Planning."""

from __future__ import annotations

import streamlit as st

from src.analytics.supply_intelligence import build_integrated_supply_plan
from src.config.settings import COLORS
from src.models.demand_model import forecast_all_blood_groups
from src.models.inventory_engine import compute_inventory_summary
from src.utils.formatting import fmt_int
from src.visualization.charts import chart_shortage_gap
from src.visualization.ui_components import (
    apply_custom_css,
    get_active_datasets,
    get_active_thresholds,
    render_disclaimer_footer,
    render_hero,
    render_kpi,
    render_sidebar_brand,
    train_cached_donor_model,
)

st.set_page_config(page_title="Shortage Analysis · BloodBridge AI", page_icon="🩸", layout="wide")
apply_custom_css()
render_sidebar_brand()

render_hero(
    "Shortage Analysis & Supply Planning",
    "Connects forecasted demand, usable inventory, and donor engagement context into actionable risk indicators.",
    badges=[("Synthetic Demo: Demand & Inventory", "syn"), ("Real: Donor Engagement Context", "real")],
)

horizon = st.sidebar.slider("Planning Horizon (days)", 7, 30, 14)

datasets = get_active_datasets()
thresholds = get_active_thresholds()
demand_res = datasets["demand"]
inv_res = datasets["inventory"]
donor_res = datasets["donor"]

if not (demand_res.is_valid and inv_res.is_valid):
    st.error("Demand and Inventory datasets are required for shortage analysis.")
    st.stop()

inv_summary = compute_inventory_summary(inv_res.cleaned_df, thresholds=thresholds)
fc_groups = forecast_all_blood_groups(demand_res.cleaned_df, horizon_days=horizon)

high_prop_count, avg_prop = None, None
if donor_res.is_valid:
    dm = train_cached_donor_model(donor_res.cleaned_df.to_json())
    high_prop_count = int((dm.all_probabilities >= 0.45).sum())
    avg_prop = float(dm.all_probabilities.mean())

plan = build_integrated_supply_plan(
    inv_summary,
    fc_groups,
    horizon_days=horizon,
    donor_high_propensity_count=high_prop_count,
    donor_avg_propensity=avg_prop,
)

crit_n = int((plan["shortage_risk"] == "Critical").sum())
warn_n = int((plan["shortage_risk"] == "Warning").sum())
total_gap = float(plan["projected_supply_gap"].sum())

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi("Critical Risk Groups", str(crit_n), f"Over next {horizon} days", COLORS["critical"] if crit_n else COLORS["healthy"])
with c2:
    render_kpi("Warning Risk Groups", str(warn_n), "Below threshold or tight buffer", COLORS["amber"] if warn_n else COLORS["healthy"])
with c3:
    render_kpi("Total Projected Gap", fmt_int(total_gap), "Units (conservative view)", COLORS["crimson"])
with c4:
    render_kpi(
        "High-Propensity Donors",
        fmt_int(high_prop_count) if high_prop_count is not None else "N/A",
        "Outreach pool (NOT stock)",
        COLORS["navy"],
    )

st.plotly_chart(chart_shortage_gap(plan), use_container_width=True)

st.markdown("#### Blood-Group Risk Matrix & Planning Opportunities")
cols = [
    "blood_group",
    "usable_units",
    "expiring_7d",
    "min_threshold",
    "forecast_demand",
    "projected_net_balance",
    "projected_supply_gap",
    "est_days_of_supply",
    "shortage_risk",
    "planning_opportunity",
]
st.dataframe(plan[cols], use_container_width=True, hide_index=True)

st.info(
    "**Transparency Note:** Predicted donor willingness is shown separately as outreach context and "
    "**never** added to confirmed inventory. All shortage flags are analytical estimates requiring "
    "human verification against physical stock counts."
)

render_disclaimer_footer(include_synthetic=True)
