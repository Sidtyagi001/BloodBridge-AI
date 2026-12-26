"""Page 04 — Engine 3: Blood Inventory Intelligence."""

from __future__ import annotations

import streamlit as st

from src.config.settings import BLOOD_GROUPS, COLORS
from src.data.database import save_thresholds
from src.models.inventory_engine import compute_expiry_buckets, compute_inventory_summary, summarize_movements
from src.utils.formatting import fmt_int
from src.visualization.charts import (
    chart_expiry_buckets,
    chart_inventory_vs_threshold,
    chart_stock_movements,
)
from src.visualization.ui_components import (
    apply_custom_css,
    get_active_datasets,
    get_active_thresholds,
    render_disclaimer_footer,
    render_hero,
    render_kpi,
    render_sidebar_brand,
)

st.set_page_config(page_title="Inventory Intelligence · BloodBridge AI", page_icon="🩸", layout="wide")
apply_custom_css()
render_sidebar_brand()

datasets = get_active_datasets()
inv_res = datasets["inventory"]
mov_res = datasets["movements"]
inv_origin = "User Upload" if datasets["inventory_origin"] == "USER_UPLOAD" else "Synthetic Demonstration Data"

render_hero(
    "Engine 3 · Blood Inventory Intelligence",
    "Stock availability, configurable minimum thresholds, stock movements, and shelf-life expiry-risk monitoring.",
    badges=[(inv_origin, "real" if inv_origin == "User Upload" else "syn")],
)

if not inv_res.is_valid:
    st.error("Valid inventory data is required. Visit the Data Centre.")
    st.stop()

thresholds = get_active_thresholds()
inv_df = inv_res.cleaned_df
inv_summary = compute_inventory_summary(inv_df, thresholds=thresholds)
expiry_df = compute_expiry_buckets(inv_df)

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi("Total Available Units", fmt_int(inv_summary["available_units"].sum()), "All non-negative batches", COLORS["navy"])
with c2:
    render_kpi("Usable (Non-Expired)", fmt_int(inv_summary["usable_units"].sum()), "Excludes expired batches", COLORS["teal"])
with c3:
    render_kpi("Expiring Within 7 Days", fmt_int(inv_summary["expiring_7d"].sum()), "Operational review priority", COLORS["amber"])
with c4:
    reorder_n = int(inv_summary["reorder_recommended"].sum())
    render_kpi("Groups Below Threshold", str(reorder_n), "Reorder indicator active", COLORS["critical"] if reorder_n else COLORS["healthy"])

col1, col2 = st.columns([1.3, 1])
with col1:
    st.plotly_chart(chart_inventory_vs_threshold(inv_summary), use_container_width=True)
with col2:
    st.plotly_chart(chart_expiry_buckets(expiry_df), use_container_width=True)

tab1, tab2, tab3, tab4 = st.tabs(
    ["Inventory Health Table", "Configure Thresholds", "Stock Movements", "Batch Expiry Details"]
)

with tab1:
    st.dataframe(inv_summary, use_container_width=True, hide_index=True)
    st.caption(
        "Inventory availability reflects operational unit counts only and must never be confused with "
        "clinical blood compatibility or transfusion suitability."
    )

with tab2:
    st.markdown("#### Configure Minimum Stock Thresholds (Persisted Locally in SQLite)")
    st.caption("Thresholds are user-configurable planning buffers — not universal medical standards.")
    cols = st.columns(4)
    new_thresholds: dict[str, int] = {}
    for i, bg in enumerate(BLOOD_GROUPS):
        with cols[i % 4]:
            new_thresholds[bg] = st.number_input(
                f"{bg} min units",
                min_value=0,
                max_value=5000,
                value=int(thresholds.get(bg, 30)),
                step=5,
                key=f"thr_{bg}",
            )
    if st.button("Save Thresholds", type="primary"):
        save_thresholds(new_thresholds)
        st.session_state["thresholds"] = new_thresholds
        st.success("Minimum stock thresholds updated and persisted to SQLite.")
        st.rerun()

with tab3:
    if mov_res.is_valid:
        daily_mov = summarize_movements(mov_res.cleaned_df)
        st.plotly_chart(chart_stock_movements(daily_mov), use_container_width=True)
        st.dataframe(mov_res.cleaned_df.tail(50), use_container_width=True, hide_index=True)
    else:
        st.info("No movement ledger available.")

with tab4:
    show_cols = [c for c in ["batch_id", "blood_group", "component", "units_available", "collection_date", "expiry_date", "days_to_expiry", "expiry_bucket", "storage_location"] if c in expiry_df.columns]
    st.dataframe(expiry_df[show_cols].sort_values("days_to_expiry"), use_container_width=True, hide_index=True)

render_disclaimer_footer(include_synthetic=(datasets["inventory_origin"] != "USER_UPLOAD"))
