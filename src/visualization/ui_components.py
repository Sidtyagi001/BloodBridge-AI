"""Shared Streamlit UI styling, layout components, and cached session loaders."""

from __future__ import annotations

import io

import pandas as pd
import streamlit as st

from src.config.settings import (
    COLORS,
    RESPONSIBLE_AI_DISCLAIMER,
    SYNTHETIC_DATA_NOTICE,
)
from src.data.database import load_thresholds
from src.data.loader import (
    load_campaigns_data,
    load_demand_data,
    load_donor_data,
    load_inventory_data,
    load_movements_data,
)
from src.features.donor_features import segment_donors_rfm
from src.models.donor_model import DonorModelResult, train_donor_models


def apply_custom_css() -> None:
    st.markdown(
        f"""
        <style>
        /* Sidebar dark navy styling */
        section[data-testid="stSidebar"] {{
            background-color: {COLORS["navy"]};
            color: #F1F5F9;
        }}
        section[data-testid="stSidebar"] * {{
            color: #E2E8F0;
        }}
        section[data-testid="stSidebar"] hr {{
            border-color: rgba(255,255,255,0.14);
        }}
        section[data-testid="stSidebar"] a:hover {{
            background-color: rgba(255,255,255,0.08);
            border-radius: 6px;
        }}
        /* Main container spacing */
        .block-container {{
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            max-width: 1360px;
        }}
        /* Hero banner */
        .bb-hero {{
            background: linear-gradient(135deg, {COLORS["navy"]} 0%, {COLORS["navy_mid"]} 65%, #2B1E33 100%);
            color: #FFFFFF;
            padding: 1.6rem 2rem;
            border-radius: 14px;
            border-left: 6px solid {COLORS["crimson"]};
            margin-bottom: 1.25rem;
            box-shadow: 0 4px 18px rgba(11, 31, 58, 0.12);
        }}
        .bb-hero h1 {{
            margin: 0 0 0.35rem 0;
            font-size: 2rem;
            font-weight: 700;
            color: #FFFFFF;
            letter-spacing: -0.02em;
        }}
        .bb-hero p {{
            margin: 0;
            color: #CBD5E1;
            font-size: 1rem;
        }}
        /* KPI cards */
        .bb-kpi {{
            background: {COLORS["surface"]};
            border: 1px solid {COLORS["border"]};
            border-radius: 12px;
            padding: 1rem 1.15rem;
            box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
            min-height: 116px;
            height: 100%;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }}
        .bb-kpi-label {{
            font-size: 0.78rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: {COLORS["slate"]};
            font-weight: 600;
            margin-bottom: 0.35rem;
        }}
        .bb-kpi-value {{
            font-size: 1.45rem;
            font-weight: 700;
            color: {COLORS["navy"]};
            line-height: 1.2;
            word-break: break-word;
        }}
        .bb-kpi-sub {{
            font-size: 0.78rem;
            color: {COLORS["slate"]};
            margin-top: 0.35rem;
        }}
        /* Data provenance badges */
        .bb-badge {{
            display: inline-block;
            padding: 0.22rem 0.6rem;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.02em;
            margin-right: 0.4rem;
        }}
        .bb-badge-real {{
            background: {COLORS["teal_soft"]};
            color: #115E59;
            border: 1px solid #99F6E4;
        }}
        .bb-badge-syn {{
            background: {COLORS["amber_soft"]};
            color: #92400E;
            border: 1px solid #FDE68A;
        }}
        .bb-badge-alert {{
            background: {COLORS["crimson_soft"]};
            color: #991B1B;
            border: 1px solid #FECACA;
        }}
        /* Footer */
        .bb-footer {{
            margin-top: 2rem;
            padding: 0.9rem 1.2rem;
            border-radius: 10px;
            background: #EEF2F7;
            border-left: 4px solid {COLORS["navy"]};
            color: {COLORS["slate"]};
            font-size: 0.8rem;
            line-height: 1.45;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_brand() -> None:
    with st.sidebar:
        st.markdown(
            f"""
            <div style="padding:0.4rem 0 0.8rem 0; border-bottom:1px solid rgba(255,255,255,0.14); margin-bottom:0.8rem;">
                <div style="font-size:1.25rem; font-weight:700; color:#FFFFFF;">🩸 BloodBridge AI</div>
                <div style="font-size:0.76rem; color:#94A3B8;">Supply Intelligence &amp; Forecasting</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption("Data Mode: Real UCI Donor Benchmark + Clearly-Labelled Synthetic Operations Demo")


def render_hero(title: str, subtitle: str, badges: list[tuple[str, str]] | None = None) -> None:
    badge_html = ""
    if badges:
        spans = []
        for label, kind in badges:
            cls = {"real": "bb-badge-real", "syn": "bb-badge-syn", "alert": "bb-badge-alert"}.get(kind, "bb-badge-real")
            spans.append(f'<span class="bb-badge {cls}">{label}</span>')
        badge_html = f'<div style="margin-top:0.75rem;">{"".join(spans)}</div>'
    st.markdown(
        f"""
        <div class="bb-hero">
            <h1>{title}</h1>
            <p>{subtitle}</p>
            {badge_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi(label: str, value: str, subtext: str = "", accent: str | None = None) -> None:
    border_style = f"border-top: 3px solid {accent};" if accent else ""
    st.markdown(
        f"""
        <div class="bb-kpi" style="{border_style}">
            <div class="bb-kpi-label">{label}</div>
            <div class="bb-kpi-value">{value}</div>
            <div class="bb-kpi-sub">{subtext}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_disclaimer_footer(include_synthetic: bool = True) -> None:
    syn_line = f"<br><strong>Data Provenance:</strong> {SYNTHETIC_DATA_NOTICE}" if include_synthetic else ""
    st.markdown(
        f'<div class="bb-footer"><strong>Responsible AI &amp; Safety Notice:</strong> {RESPONSIBLE_AI_DISCLAIMER}{syn_line}</div>',
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def get_default_datasets() -> dict:
    donor_res = load_donor_data()
    demand_res, demand_origin = load_demand_data()
    inv_res, inv_origin = load_inventory_data()
    mov_res, mov_origin = load_movements_data()
    campaigns_df, camp_origin = load_campaigns_data()
    return {
        "donor": donor_res,
        "demand": demand_res,
        "demand_origin": demand_origin,
        "inventory": inv_res,
        "inventory_origin": inv_origin,
        "movements": mov_res,
        "movements_origin": mov_origin,
        "campaigns": campaigns_df,
        "campaigns_origin": camp_origin,
    }


def get_active_datasets() -> dict:
    """Return active datasets (respecting realtime feeds or CSV uploads in Data Centre)."""
    base = get_default_datasets()
    active = dict(base)
    if "realtime_donor" in st.session_state:
        active["donor"] = st.session_state["realtime_donor"]
        active["donor_origin"] = "REALTIME_FEED"
    elif "uploaded_donor" in st.session_state:
        active["donor"] = st.session_state["uploaded_donor"]
        active["donor_origin"] = "USER_UPLOAD"
    else:
        active["donor_origin"] = "REAL_PUBLIC_BENCHMARK"

    if "realtime_demand" in st.session_state:
        active["demand"] = st.session_state["realtime_demand"]
        active["demand_origin"] = "REALTIME_FEED"
    elif "uploaded_demand" in st.session_state:
        active["demand"] = st.session_state["uploaded_demand"]
        active["demand_origin"] = "USER_UPLOAD"

    if "realtime_inventory" in st.session_state:
        active["inventory"] = st.session_state["realtime_inventory"]
        active["inventory_origin"] = "REALTIME_FEED"
    elif "uploaded_inventory" in st.session_state:
        active["inventory"] = st.session_state["uploaded_inventory"]
        active["inventory_origin"] = "USER_UPLOAD"
    return active


def get_active_thresholds() -> dict[str, int]:
    if "thresholds" not in st.session_state:
        st.session_state["thresholds"] = load_thresholds()
    return st.session_state["thresholds"]


@st.cache_resource(show_spinner=False)
def train_cached_donor_model(df_json: str) -> DonorModelResult:
    df = pd.read_json(io.StringIO(df_json))
    return train_donor_models(df, save_artifacts=False)


def get_segmented_donors(donor_df: pd.DataFrame) -> pd.DataFrame:
    return segment_donors_rfm(donor_df)
