"""Page 02 — Engine 1: Donor Intelligence."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.config.settings import COLORS
from src.features.donor_features import build_donor_features, compute_segment_summary
from src.utils.formatting import fmt_float, fmt_int, fmt_pct
from src.visualization.charts import chart_donor_segments, chart_engagement_distribution, chart_feature_importance
from src.visualization.ui_components import (
    apply_custom_css,
    get_active_datasets,
    get_segmented_donors,
    render_disclaimer_footer,
    render_hero,
    render_kpi,
    render_sidebar_brand,
    train_cached_donor_model,
)

st.set_page_config(page_title="Donor Intelligence · BloodBridge AI", page_icon="🩸", layout="wide")
apply_custom_css()
render_sidebar_brand()

render_hero(
    "Engine 1 · Donor Intelligence",
    "Behavioural RFM segmentation, engagement scoring, cohort trends, and calibrated return-propensity modelling.",
    badges=[
        ("Real Data: UCI Blood Transfusion Benchmark", "real"),
        ("Campaigns: Synthetic Demo", "syn"),
    ],
)

datasets = get_active_datasets()
donor_res = datasets["donor"]
campaigns_df = datasets["campaigns"]

if not donor_res.is_valid:
    st.error("Donor dataset is invalid or missing. Please upload a compatible CSV in the Data Centre.")
    st.stop()

df = donor_res.cleaned_df
seg_df = get_segmented_donors(df)
seg_summary = compute_segment_summary(seg_df)

with st.spinner("Training & calibrating donor return-propensity models..."):
    model_res = train_cached_donor_model(df.to_json())

seg_df["return_probability"] = model_res.all_probabilities

best_row = model_res.models_metrics[0]
c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi("Total Donor Records", fmt_int(len(df)), "Anonymized RFMTC rows", COLORS["navy"])
with c2:
    render_kpi("Observed Return Rate", fmt_pct(df["target"].mean()), "Binary target = 1", COLORS["crimson"])
with c3:
    render_kpi("Best Model CV ROC-AUC", fmt_float(best_row["cv_roc_auc"], 3), best_row["model"], COLORS["teal"])
with c4:
    render_kpi("High-Propensity Share", fmt_pct((seg_df["return_probability"] >= 0.45).mean()), "Est. return prob ≥ 45%", COLORS["navy_mid"])

st.warning(
    "Important: This engine predicts **behavioural engagement / return propensity only** — "
    "never medical eligibility, donation intervals, or suitability to donate blood."
)

tab1, tab2, tab3, tab4 = st.tabs(
    ["RFM Segmentation & Cohorts", "What-If Donor Scorer", "Campaign Response (Synthetic)", "Explainability"]
)

with tab1:
    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(chart_donor_segments(seg_summary), use_container_width=True)
    with col2:
        st.plotly_chart(chart_engagement_distribution(seg_df), use_container_width=True)

    st.markdown("#### Aggregate Segment Statistics")
    display_seg = seg_summary.copy()
    display_seg["share_pct"] = display_seg["share_pct"].round(1).astype(str) + "%"
    display_seg["observed_return_rate"] = (display_seg["observed_return_rate"] * 100).round(1).astype(str) + "%"
    for col in ["avg_recency_mo", "avg_frequency", "avg_tenure_mo", "avg_engagement_score"]:
        display_seg[col] = display_seg[col].round(1)
    st.dataframe(display_seg, use_container_width=True, hide_index=True)

    st.markdown("#### Tenure Cohort Retention Trend")
    cohort = (
        seg_df.groupby("tenure_cohort", observed=False)
        .agg(donors=("target", "size"), return_rate=("target", "mean"), avg_freq=("frequency", "mean"))
        .reset_index()
    )
    cohort["return_rate_pct"] = (cohort["return_rate"] * 100).round(1)
    st.dataframe(cohort[["tenure_cohort", "donors", "avg_freq", "return_rate_pct"]], use_container_width=True, hide_index=True)

with tab2:
    st.markdown("#### Estimate Return Propensity for a Hypothetical Donor Profile")
    st.caption("Educational calculator only. Uses the calibrated ML pipeline trained on aggregate RFMTC patterns.")
    sc1, sc2, sc3 = st.columns(3)
    rec = sc1.slider("Recency (months since last donation)", 0, 74, 4)
    freq = sc2.slider("Frequency (past donations)", 1, 50, 6)
    tenure = sc3.slider("Tenure (months since first donation)", max(1, rec), 98, max(rec, 24))

    sample = pd.DataFrame([{"recency": rec, "frequency": freq, "time": tenure}])
    X_sample = build_donor_features(sample)
    prob = float(model_res.calibrated_pipeline.predict_proba(X_sample)[0, 1])

    band = "High Engagement Likelihood" if prob >= 0.45 else ("Moderate Likelihood" if prob >= 0.25 else "Lower Likelihood")
    st.info(f"**Estimated Behavioural Return Probability:** `{prob * 100:.1f}%` ({band}) — Model: `{model_res.best_model_name}` (Calibrated Brier: `{model_res.calibration_data['calibrated_brier']:.4f}`)")
    st.caption("This score must NOT be used to determine whether any individual is medically eligible or should donate blood.")

with tab3:
    st.markdown("#### Donation Campaign Response History (Synthetic Demonstration Data)")
    st.caption("Clearly labelled synthetic camp records showing how campaign outreach metrics connect to donor engagement.")
    st.dataframe(
        campaigns_df.assign(
            response_rate=lambda d: (d["response_rate"] * 100).round(1).astype(str) + "%",
            collection_yield=lambda d: (d["collection_yield"] * 100).round(1).astype(str) + "%",
        ),
        use_container_width=True,
        hide_index=True,
    )

with tab4:
    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(
            chart_feature_importance(model_res.feature_importance, "importance_mean", "Permutation Importance (Test ROC-AUC Drop)"),
            use_container_width=True,
        )
    with col2:
        if model_res.shap_summary is not None:
            st.plotly_chart(
                chart_feature_importance(model_res.shap_summary, "mean_abs_shap", "Global SHAP Importance (Mean |SHAP|)"),
                use_container_width=True,
            )
        else:
            st.info("SHAP summary is unavailable for this runtime configuration; permutation importance is shown on the left.")

    st.markdown("#### Model Limitations")
    for lim in model_res.limitations:
        st.markdown(f"- {lim}")

render_disclaimer_footer(include_synthetic=True)
