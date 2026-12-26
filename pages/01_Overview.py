"""Page 01 — Unified Blood Supply Intelligence Overview Dashboard."""

from __future__ import annotations

import streamlit as st

from src.analytics.supply_intelligence import build_integrated_supply_plan
from src.config.settings import COLORS
from src.features.donor_features import compute_segment_summary
from src.models.demand_model import forecast_all_blood_groups, forecast_demand
from src.models.inventory_engine import compute_inventory_summary, summarize_movements
from src.utils.formatting import fmt_int, fmt_pct
from src.visualization.charts import (
    chart_demand_forecast,
    chart_engagement_distribution,
    chart_inventory_vs_threshold,
    chart_shortage_gap,
    chart_stock_movements,
)
from src.visualization.ui_components import (
    apply_custom_css,
    get_active_datasets,
    get_active_thresholds,
    get_segmented_donors,
    render_disclaimer_footer,
    render_hero,
    render_kpi,
    render_sidebar_brand,
)

st.set_page_config(page_title="Overview · BloodBridge AI", page_icon="🩸", layout="wide")
apply_custom_css()
render_sidebar_brand()

render_hero(
    "Unified Blood Supply Intelligence",
    "One connected view across Donor Intelligence, Demand Forecasting, and Inventory Analytics.",
    badges=[
        ("Real: Donor RFMTC", "real"),
        ("Synthetic Demo: Demand · Inventory · Movements", "syn"),
    ],
)

horizon = st.sidebar.slider("Planning Horizon (days)", min_value=7, max_value=30, value=14, step=1)
selected_bg = st.sidebar.selectbox("Demand Chart Blood Group", ["ALL", "O+", "O-", "A+", "A-", "B+", "B-", "AB+", "AB-"])

datasets = get_active_datasets()
thresholds = get_active_thresholds()

donor_res = datasets["donor"]
demand_res = datasets["demand"]
inv_res = datasets["inventory"]
mov_res = datasets["movements"]

if not (demand_res.is_valid and inv_res.is_valid):
    st.error("Valid Demand and Inventory datasets are required for the unified overview. Visit the Data Centre.")
    st.stop()

inv_summary = compute_inventory_summary(inv_res.cleaned_df, thresholds=thresholds)
fc_groups = forecast_all_blood_groups(demand_res.cleaned_df, horizon_days=horizon)
fc_main = forecast_demand(demand_res.cleaned_df, blood_group=selected_bg, horizon_days=horizon)
plan = build_integrated_supply_plan(inv_summary, fc_groups, horizon_days=horizon)

critical_groups = plan.loc[plan["shortage_risk"] == "Critical", "blood_group"].tolist()
total_gap = float(plan["projected_supply_gap"].sum())

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    render_kpi(
        "Total Donors",
        fmt_int(donor_res.summary["rows"]) if donor_res.is_valid else "N/A",
        "Real UCI benchmark",
        COLORS["teal"],
    )
with c2:
    render_kpi(
        "Return Rate",
        fmt_pct(donor_res.summary["positive_rate"]) if donor_res.is_valid else "N/A",
        "Behavioural baseline",
        COLORS["navy"],
    )
with c3:
    render_kpi(
        f"{horizon}d Forecast Demand",
        fmt_int(fc_groups["forecast_demand"].sum()),
        f"Best model: {fc_main.best_model}",
        COLORS["crimson"],
    )
with c4:
    render_kpi(
        "Usable Stock",
        fmt_int(inv_summary["usable_units"].sum()),
        f"{int(inv_summary['expiring_7d'].sum())} expiring ≤7d",
        COLORS["teal"],
    )
with c5:
    render_kpi(
        "Projected Gap",
        fmt_int(total_gap),
        f"Critical: {', '.join(critical_groups) if critical_groups else 'None'}",
        COLORS["critical"] if total_gap > 0 else COLORS["healthy"],
    )

st.markdown("#### Supply Health & Demand Outlook")
r1c1, r1c2 = st.columns(2)
with r1c1:
    st.plotly_chart(chart_inventory_vs_threshold(inv_summary), use_container_width=True)
with r1c2:
    st.plotly_chart(
        chart_demand_forecast(fc_main.history, fc_main.forecast, label=selected_bg),
        use_container_width=True,
    )

r2c1, r2c2 = st.columns(2)
with r2c1:
    st.plotly_chart(chart_shortage_gap(plan), use_container_width=True)
with r2c2:
    if mov_res.is_valid:
        daily_mov = summarize_movements(mov_res.cleaned_df)
        st.plotly_chart(chart_stock_movements(daily_mov.tail(35)), use_container_width=True)
    else:
        st.info("Upload movement records in the Data Centre to view incoming/outgoing stock flow.")

if donor_res.is_valid:
    st.markdown("#### Donor Engagement Context (Kept Separate from Confirmed Stock)")
    seg_df = get_segmented_donors(donor_res.cleaned_df)
    seg_summary = compute_segment_summary(seg_df)
    dc1, dc2 = st.columns([1.2, 1])
    with dc1:
        st.plotly_chart(chart_engagement_distribution(seg_df), use_container_width=True)
    with dc2:
        st.dataframe(
            seg_summary[["segment", "donor_count", "avg_engagement_score", "observed_return_rate"]].assign(
                avg_engagement_score=lambda d: d["avg_engagement_score"].round(1),
                observed_return_rate=lambda d: (d["observed_return_rate"] * 100).round(1).astype(str) + "%",
            ),
            use_container_width=True,
            hide_index=True,
        )
        st.caption(
            "Donor return-propensity estimates reflect historical outreach likelihood only and are "
            "**never** counted as confirmed blood inventory."
        )

render_disclaimer_footer(include_synthetic=True)
