"""Page 07 — ML Model Lab: Evaluation, Calibration & Threshold Analysis."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.config.settings import COLORS
from src.data.database import get_recent_model_runs, log_model_run
from src.models.donor_model import compute_threshold_metrics
from src.visualization.charts import (
    chart_calibration_curve,
    chart_feature_importance,
    chart_roc_curves,
)
from src.visualization.ui_components import (
    apply_custom_css,
    get_active_datasets,
    render_disclaimer_footer,
    render_hero,
    render_kpi,
    render_sidebar_brand,
    train_cached_donor_model,
)

st.set_page_config(page_title="Model Lab · BloodBridge AI", page_icon="🩸", layout="wide")
apply_custom_css()
render_sidebar_brand()

render_hero(
    "Model Lab & Evaluation",
    "Transparent cross-validation, probability calibration, threshold trade-offs, and model explainability.",
    badges=[("Real UCI Donor Benchmark", "real")],
)

datasets = get_active_datasets()
donor_res = datasets["donor"]

if not donor_res.is_valid:
    st.error("Valid donor dataset required for Model Lab.")
    st.stop()

with st.spinner("Running cross-validated benchmark suite..."):
    res = train_cached_donor_model(donor_res.cleaned_df.to_json())

best = res.models_metrics[0]
c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi("Selected Model", best["model"], "Chosen by CV ROC-AUC", COLORS["navy"])
with c2:
    render_kpi("CV ROC-AUC", f"{best['cv_roc_auc']:.4f}", f"Test ROC-AUC: {best['test_roc_auc']:.4f}", COLORS["teal"])
with c3:
    render_kpi("Test PR-AUC", f"{best['test_pr_auc']:.4f}", f"Base rate: {res.positive_rate:.3f}", COLORS["crimson"])
with c4:
    render_kpi(
        "Calibrated Brier",
        f"{res.calibration_data['calibrated_brier']:.4f}",
        f"Raw Brier: {res.calibration_data['raw_brier']:.4f}",
        COLORS["navy_mid"],
    )

st.markdown("#### Donor Model Benchmark Table (Stratified CV + Holdout Test)")
st.dataframe(pd.DataFrame(res.models_metrics), use_container_width=True, hide_index=True)

col1, col2 = st.columns(2)
with col1:
    st.plotly_chart(chart_roc_curves(res.roc_curves, res.models_metrics), use_container_width=True)
with col2:
    st.plotly_chart(chart_calibration_curve(res.calibration_data), use_container_width=True)

st.markdown("#### Classification Threshold Explorer")
thr = st.slider("Decision Threshold", 0.05, 0.85, 0.35, step=0.05)
t_metrics = compute_threshold_metrics(res.y_test, res.y_prob_calibrated, threshold=thr)

tc1, tc2, tc3, tc4, tc5 = st.columns(5)
tc1.metric("Precision", f"{t_metrics['precision']:.3f}")
tc2.metric("Recall", f"{t_metrics['recall']:.3f}")
tc3.metric("F1 Score", f"{t_metrics['f1']:.3f}")
tc4.metric("Predicted Pos Rate", f"{t_metrics['predicted_positive_rate'] * 100:.1f}%")
tc5.metric("TP / FP / FN / TN", f"{t_metrics['tp']} / {t_metrics['fp']} / {t_metrics['fn']} / {t_metrics['tn']}")

st.caption(
    "Lowering the threshold increases recall (reaching more potential returning donors) at the cost of lower precision "
    "(contacting more non-returning donors)."
)

st.markdown("#### Feature Importance")
fi_c1, fi_c2 = st.columns(2)
with fi_c1:
    st.plotly_chart(chart_feature_importance(res.feature_importance), use_container_width=True)
with fi_c2:
    if res.shap_summary is not None:
        st.plotly_chart(
            chart_feature_importance(res.shap_summary, "mean_abs_shap", "SHAP Global Importance (Mean |SHAP|)"),
            use_container_width=True,
        )
    else:
        st.info("SHAP explainer unavailable in this environment.")

if st.button("Log Current Evaluation Run to SQLite"):
    log_model_run("Donor Intelligence", best["model"], "UCI transfusion.data (748 rows)", best)
    st.success("Evaluation run recorded in local SQLite metadata store.")

runs = get_recent_model_runs(limit=10)
if runs:
    with st.expander(f"Logged Model Runs ({len(runs)})"):
        st.json(runs)

render_disclaimer_footer(include_synthetic=False)
