"""Page 08 — Data Centre: Provenance, Realtime Feeds, CSV Upload, Quality Profiling & Dictionary."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.data.realtime_feed import fetch_realtime_dataset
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
    "Inspect active datasets, connect realtime CSV/JSON feeds, upload custom CSVs with validation, and review data quality.",
    badges=[
        ("Strict Provenance Separation", "real"),
        ("Realtime Feeds + CSV Uploads", "syn"),
    ],
)

datasets = get_active_datasets()

tab1, tab2, tab3, tab4 = st.tabs(
    ["Active Dataset Profiles", "Realtime Data Feed", "Upload Custom CSV", "Data Dictionary"]
)

with tab1:
    profiles = []
    if datasets["donor"].is_valid:
        profiles.append(
            profile_dataframe(
                datasets["donor"].cleaned_df,
                "Donor History",
                datasets.get("donor_origin", "REAL_PUBLIC_BENCHMARK"),
                "UCI Blood Transfusion Service Center dataset (Taiwan, 2007, Yeh et al.), realtime feed, or user upload.",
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
        src = p["source_type"]
        if "REALTIME" in src:
            badge = "🟣 REALTIME FEED"
        elif "REAL" in src:
            badge = "🟢 REAL"
        elif "UPLOAD" in src:
            badge = "🔵 UPLOAD"
        else:
            badge = "🟠 SYNTHETIC DEMO"
        with st.expander(f"{p['name']} — {badge} ({p['rows']} rows, {p['columns']} cols)", expanded=(p["name"] == "Donor History")):
            st.markdown(f"**Source:** {p['source_description']}")
            st.markdown(f"**Date Range:** `{p['date_range']}` · **Missing Values:** `{p['total_missing']}` · **Duplicate Rows:** `{p['duplicate_rows']}`")
            st.json({"dtypes": p["dtypes"], "missing_values": p["missing_values"]})

with tab2:
    st.markdown("#### Configure Realtime CSV / JSON Data Feed")
    st.caption(
        "Connect an HTTP/HTTPS endpoint returning CSV or JSON rows matching a BloodBridge AI schema. "
        "Optional bearer tokens are kept strictly in session memory and are never written to disk."
    )

    feed_configs = st.session_state.setdefault("realtime_configs", {})
    key_map = {
        "Donor History": "realtime_donor",
        "Blood Demand": "realtime_demand",
        "Blood Inventory": "realtime_inventory",
    }

    rt_type = st.selectbox("Target Dataset Schema", list(key_map.keys()), key="rt_ds_type")
    col_u, col_f = st.columns([3, 1])
    with col_u:
        rt_url = st.text_input(
            "Feed Endpoint URL (http:// or https://)",
            value=feed_configs.get(rt_type, {}).get("url", ""),
            placeholder="https://example.org/api/blood-inventory.json",
            key="rt_url_input",
        )
    with col_f:
        rt_fmt = st.selectbox("Format", ["auto", "json", "csv"], key="rt_fmt_select")

    col_t, col_i = st.columns([2, 1])
    with col_t:
        rt_token = st.text_input(
            "Optional Bearer Token (in-memory only, never saved)",
            type="password",
            key="rt_token_input",
        )
    with col_i:
        rt_interval = st.selectbox(
            "Refresh Hint",
            ["Manual", "30s", "60s", "5 min"],
            index=0,
            help="Displays the recommended polling cadence; click 'Refresh Active Feeds' to pull the latest snapshot.",
            key="rt_interval_select",
        )

    b1, b2, b3 = st.columns([1.2, 1.2, 1.2])
    with b1:
        fetch_clicked = st.button("Fetch & Validate Feed", type="primary", use_container_width=True)
    with b2:
        refresh_clicked = st.button(
            "Refresh Active Feeds",
            disabled=(len(feed_configs) == 0),
            use_container_width=True,
        )
    with b3:
        disconnect_clicked = st.button(
            f"Disconnect {rt_type}",
            disabled=(key_map[rt_type] not in st.session_state),
            use_container_width=True,
        )

    if fetch_clicked:
        with st.spinner(f"Fetching live {rt_type} feed…"):
            res = fetch_realtime_dataset(
                url=rt_url,
                dataset_type=rt_type,
                fmt=rt_fmt,
                bearer_token=rt_token or None,
            )
        if res.ok and res.validation is not None:
            st.session_state[key_map[rt_type]] = res.validation
            feed_configs[rt_type] = {
                "url": res.url,
                "format": res.detected_format,
                "interval": rt_interval,
                "last_synced": res.fetched_at,
                "rows": len(res.validation.cleaned_df),
                "status": f"HTTP {res.status_code}",
            }
            st.success(
                f"Connected realtime {rt_type} feed ({res.detected_format.upper()}, "
                f"{len(res.validation.cleaned_df)} valid rows, HTTP {res.status_code})."
            )
            for w in res.validation.warnings:
                st.warning(w)
            st.dataframe(res.validation.cleaned_df.head(10), use_container_width=True, hide_index=True)
        else:
            st.error(res.error or "Failed to fetch or validate realtime feed.")

    if refresh_clicked and feed_configs:
        for ds_name, cfg in list(feed_configs.items()):
            res = fetch_realtime_dataset(url=cfg["url"], dataset_type=ds_name, fmt=cfg["format"])
            if res.ok and res.validation is not None:
                st.session_state[key_map[ds_name]] = res.validation
                cfg["last_synced"] = res.fetched_at
                cfg["rows"] = len(res.validation.cleaned_df)
                cfg["status"] = f"HTTP {res.status_code}"
                st.success(f"Refreshed {ds_name}: {cfg['rows']} rows ({cfg['last_synced']}).")
            else:
                st.error(f"Refresh failed for {ds_name}: {res.error}")

    if disconnect_clicked:
        st.session_state.pop(key_map[rt_type], None)
        feed_configs.pop(rt_type, None)
        st.info(f"Disconnected realtime {rt_type} feed. Reverted to uploaded or default dataset.")
        st.rerun()

    if feed_configs:
        st.markdown("##### Connected Realtime Feeds")
        rows = [
            {
                "Dataset": ds,
                "Endpoint": cfg["url"],
                "Format": cfg["format"].upper(),
                "Rows": cfg["rows"],
                "Status": cfg["status"],
                "Refresh Cadence": cfg["interval"],
                "Last Synced (UTC)": cfg["last_synced"],
            }
            for ds, cfg in feed_configs.items()
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

with tab3:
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

with tab4:
    st.markdown("#### BloodBridge AI Data Dictionary")
    st.dataframe(pd.DataFrame(DATA_DICTIONARY), use_container_width=True, hide_index=True)

render_disclaimer_footer(include_synthetic=True)
