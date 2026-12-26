"""Page 08 — Data Centre: Provenance, CSV Upload, Quality Profiling & Dictionary."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.data.schemas import (
    DATA_DICTIONARY,
    normalize_donor_dataframe,
    profile_dataframe,
    validate_demand_dataframe,
    validate_inventory_dataframe,
)
from src.visualization.ui_components import (
    apply_custom_css,
    get_active_datasets,
    render_disclaimer_footer,
    render_hero,
    render_sidebar_brand,
)

st.set_page_config(page_title="Data Centre · BloodBridge AI", page_icon="🩸", layout="wide")
apply_custom_css()
render_sidebar_brand()

render_hero(
    "Data Centre & Provenance",
    "Inspect active datasets, verify real vs. synthetic status, upload custom CSVs with validation, and review data quality.",
    badges=[("Strict Provenance Separation", "real"), ("Never Mixes Real & Synthetic Silently", "syn")],
)

datasets = get_active_datasets()

tab1, tab2, tab3 = st.tabs(["Active Dataset Profiles", "Upload Custom CSV", "Data Dictionary"])

with tab1:
    profiles = []
    if datasets["donor"].is_valid:
        profiles.append(
            profile_dataframe(
                datasets["donor"].cleaned_df,
                "Donor History",
                "USER_UPLOAD" if "uploaded_donor" in st.session_state else "REAL_PUBLIC_BENCHMARK",
                "UCI Blood Transfusion Service Center dataset (Taiwan, 2007, Yeh et al.) or user upload.",
            )
        )
    if datasets["demand"].is_valid:
        profiles.append(
            profile_dataframe(
                datasets["demand"].cleaned_df,
                "Blood Demand",
                datasets["demand_origin"],
                "Daily hospital blood issue / demand records by blood group.",
            )
        )
    if datasets["inventory"].is_valid:
        profiles.append(
            profile_dataframe(
                datasets["inventory"].cleaned_df,
                "Blood Inventory",
                datasets["inventory_origin"],
                "Unit batch snapshot with collection & expiry dates.",
            )
        )
    if datasets["movements"].is_valid:
        profiles.append(
            profile_dataframe(
                datasets["movements"].cleaned_df,
                "Stock Movements",
                datasets["movements_origin"],
                "Incoming/outgoing blood bank movement ledger.",
            )
        )
    profiles.append(
        profile_dataframe(
            datasets["campaigns"],
            "Donation Campaigns",
            datasets["campaigns_origin"],
            "Historical and planned donation camp outreach records.",
        )
    )

    for p in profiles:
        badge = "🟢 REAL" if "REAL" in p["source_type"] else ("🔵 UPLOAD" if "UPLOAD" in p["source_type"] else "🟠 SYNTHETIC DEMO")
        with st.expander(f"{p['name']} — {badge} ({p['rows']} rows, {p['columns']} cols)", expanded=(p["name"] == "Donor History")):
            st.markdown(f"**Source:** {p['source_description']}")
            st.markdown(f"**Date Range:** `{p['date_range']}` · **Missing Values:** `{p['total_missing']}` · **Duplicate Rows:** `{p['duplicate_rows']}`")
            st.json({"dtypes": p["dtypes"], "missing_values": p["missing_values"]})

with tab2:
    st.markdown("#### Upload Custom CSV (Validated Before Activating)")
    ds_type = st.selectbox("Select Dataset Schema", ["Donor History", "Blood Demand", "Blood Inventory"])
    uploaded_file = st.file_uploader("Upload CSV file", type=["csv"])

    if uploaded_file is not None:
        try:
            raw_df = pd.read_csv(uploaded_file)
            if ds_type == "Donor History":
                res = normalize_donor_dataframe(raw_df)
                session_key = "uploaded_donor"
            elif ds_type == "Blood Demand":
                res = validate_demand_dataframe(raw_df)
                session_key = "uploaded_demand"
            else:
                res = validate_inventory_dataframe(raw_df)
                session_key = "uploaded_inventory"

            if res.is_valid:
                st.success(f"Validation passed for {ds_type}: {res.summary}")
                for w in res.warnings:
                    st.warning(w)
                st.dataframe(res.cleaned_df.head(10), use_container_width=True, hide_index=True)
                if st.button(f"Activate Uploaded {ds_type} Dataset", type="primary"):
                    st.session_state[session_key] = res
                    st.success(f"Activated custom {ds_type} dataset for this session!")
            else:
                for e in res.errors:
                    st.error(e)
        except Exception as exc:
            st.error(f"Could not read CSV file: {exc}")

    if any(k in st.session_state for k in ["uploaded_donor", "uploaded_demand", "uploaded_inventory"]):
        if st.button("Reset All Uploads to Default Datasets"):
            for k in ["uploaded_donor", "uploaded_demand", "uploaded_inventory"]:
                st.session_state.pop(k, None)
            st.success("Restored default benchmark & synthetic demo datasets.")
            st.rerun()

with tab3:
    st.markdown("#### BloodBridge AI Data Dictionary")
    st.dataframe(pd.DataFrame(DATA_DICTIONARY), use_container_width=True, hide_index=True)

render_disclaimer_footer(include_synthetic=True)
