"""Engine 1 — Donor Return-Propensity ML Pipeline, Calibration & Explainability."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.config.settings import DEFAULT_RANDOM_SEED, MODELS_DIR
from src.features.donor_features import ENGINEERED_FEATURES, build_donor_features

try:
    from xgboost import XGBClassifier  # type: ignore

    HAS_XGBOOST = True
except Exception:
    HAS_XGBOOST = False

try:
    import shap  # type: ignore

    HAS_SHAP = True
except Exception:
    HAS_SHAP = False


@dataclass
class DonorModelResult:
    best_model_name: str
    models_metrics: list[dict[str, Any]]
    best_pipeline: Any
    calibrated_pipeline: Any
    feature_names: list[str]
    roc_curves: dict[str, dict[str, list[float]]]
    pr_curves: dict[str, dict[str, list[float]]]
    calibration_data: dict[str, list[float]]
    feature_importance: pd.DataFrame
    shap_summary: pd.DataFrame | None
    y_test: np.ndarray
    y_prob_test: np.ndarray
    y_prob_calibrated: np.ndarray
    all_probabilities: np.ndarray
    dataset_rows: int
    positive_rate: float
    train_size: int
    test_size: int
    limitations: list[str] = field(default_factory=list)


def _candidate_pipelines(random_state: int = DEFAULT_RANDOM_SEED) -> dict[str, Pipeline]:
    models: dict[str, Pipeline] = {
        "Logistic Regression": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(max_iter=1000, random_state=random_state)),
            ]
        ),
        "Random Forest": Pipeline(
            [
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=220,
                        max_depth=5,
                        min_samples_leaf=8,
                        class_weight="balanced_subsample",
                        random_state=random_state,
                    ),
                )
            ]
        ),
        "Gradient Boosting": Pipeline(
            [
                (
                    "clf",
                    GradientBoostingClassifier(
                        n_estimators=120,
                        learning_rate=0.05,
                        max_depth=3,
                        subsample=0.85,
                        random_state=random_state,
                    ),
                )
            ]
        ),
    }
    if HAS_XGBOOST:
        models["XGBoost"] = Pipeline(
            [
                (
                    "clf",
                    XGBClassifier(
                        n_estimators=120,
                        max_depth=3,
                        learning_rate=0.05,
                        subsample=0.85,
                        colsample_bytree=0.85,
                        eval_metric="logloss",
                        random_state=random_state,
                        n_jobs=1,
                    ),
                )
            ]
        )
    return models


def compute_threshold_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> dict[str, Any]:
    y_pred = (np.asarray(y_prob) >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "threshold": float(threshold),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "predicted_positive_rate": float(y_pred.mean()),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def train_donor_models(
    df: pd.DataFrame,
    test_size: float = 0.25,
    random_state: int = DEFAULT_RANDOM_SEED,
    save_artifacts: bool = False,
) -> DonorModelResult:
    """Train, cross-validate, calibrate, and explain donor return-propensity models."""
    if len(df) < 30:
        raise ValueError(
            f"Insufficient donor records ({len(df)}) for reliable ML training. "
            "Provide at least 30 records with both binary target classes."
        )

    y = df["target"].astype(int).to_numpy()
    if len(np.unique(y)) < 2:
        raise ValueError("Target column contains only one class; binary classification requires both 0 and 1.")

    X = build_donor_features(df)
    feature_names = list(ENGINEERED_FEATURES)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )

    n_splits = min(5, max(2, int(np.min(np.bincount(y_train)))))
    cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)

    pipelines = _candidate_pipelines(random_state=random_state)
    metrics_rows: list[dict[str, Any]] = []
    fitted_models: dict[str, Pipeline] = {}
    roc_curves: dict[str, dict[str, list[float]]] = {}
    pr_curves: dict[str, dict[str, list[float]]] = {}
    test_probs_map: dict[str, np.ndarray] = {}

    for name, pipe in pipelines.items():
        # Out-of-fold CV probabilities on training set (leakage-free)
        oof_probs = cross_val_predict(pipe, X_train, y_train, cv=cv, method="predict_proba")[:, 1]
        cv_roc = float(roc_auc_score(y_train, oof_probs))
        cv_pr = float(average_precision_score(y_train, oof_probs))
        cv_brier = float(brier_score_loss(y_train, oof_probs))

        # Fit on full training fold and evaluate on holdout test set
        pipe.fit(X_train, y_train)
        test_prob = pipe.predict_proba(X_test)[:, 1]
        test_pred = (test_prob >= 0.5).astype(int)

        test_roc = float(roc_auc_score(y_test, test_prob))
        test_pr = float(average_precision_score(y_test, test_prob))
        test_brier = float(brier_score_loss(y_test, test_prob))
        prec = float(precision_score(y_test, test_pred, zero_division=0))
        rec = float(recall_score(y_test, test_pred, zero_division=0))
        f1 = float(f1_score(y_test, test_pred, zero_division=0))

        fpr, tpr, _ = roc_curve(y_test, test_prob)
        p_curve, r_curve, _ = precision_recall_curve(y_test, test_prob)

        roc_curves[name] = {"fpr": fpr.tolist(), "tpr": tpr.tolist()}
        pr_curves[name] = {"precision": p_curve.tolist(), "recall": r_curve.tolist()}
        test_probs_map[name] = test_prob
        fitted_models[name] = pipe

        metrics_rows.append(
            {
                "model": name,
                "cv_roc_auc": round(cv_roc, 4),
                "cv_pr_auc": round(cv_pr, 4),
                "cv_brier": round(cv_brier, 4),
                "test_roc_auc": round(test_roc, 4),
                "test_pr_auc": round(test_pr, 4),
                "test_precision": round(prec, 4),
                "test_recall": round(rec, 4),
                "test_f1": round(f1, 4),
                "test_brier": round(test_brier, 4),
            }
        )

    # Select best model by cross-validated ROC-AUC (avoiding test-set peeking)
    metrics_rows = sorted(metrics_rows, key=lambda r: r["cv_roc_auc"], reverse=True)
    best_name = metrics_rows[0]["model"]
    best_pipe = fitted_models[best_name]
    y_prob_test = test_probs_map[best_name]

    # Calibrate best model probabilities with sigmoid (Platt) scaling on training set
    cal_pipe = CalibratedClassifierCV(best_pipe, method="sigmoid", cv=n_splits)
    cal_pipe.fit(X_train, y_train)
    y_prob_cal = cal_pipe.predict_proba(X_test)[:, 1]

    n_bins = min(8, max(3, len(y_test) // 25))
    prob_true, prob_pred = calibration_curve(y_test, y_prob_cal, n_bins=n_bins, strategy="uniform")
    calibration_data = {
        "prob_true": prob_true.tolist(),
        "prob_pred": prob_pred.tolist(),
        "raw_brier": round(float(brier_score_loss(y_test, y_prob_test)), 4),
        "calibrated_brier": round(float(brier_score_loss(y_test, y_prob_cal)), 4),
    }

    # Permutation importance on holdout test set (model-agnostic)
    perm = permutation_importance(
        best_pipe, X_test, y_test, n_repeats=15, random_state=random_state, scoring="roc_auc"
    )
    importance_df = (
        pd.DataFrame(
            {
                "feature": feature_names,
                "importance_mean": perm.importances_mean,
                "importance_std": perm.importances_std,
            }
        )
        .sort_values("importance_mean", ascending=False)
        .reset_index(drop=True)
    )

    # Optional SHAP global importance (fast background sample)
    shap_summary: pd.DataFrame | None = None
    if HAS_SHAP:
        try:
            clf_step = best_pipe.named_steps["clf"]
            X_sample = X_test.iloc[: min(120, len(X_test))]
            if "scaler" in best_pipe.named_steps:
                X_eval = best_pipe.named_steps["scaler"].transform(X_sample)
                X_bg = best_pipe.named_steps["scaler"].transform(X_train.iloc[: min(100, len(X_train))])
                explainer = shap.LinearExplainer(clf_step, X_bg)
                shap_vals = explainer.shap_values(X_eval)
            else:
                explainer = shap.TreeExplainer(clf_step)
                shap_vals = explainer.shap_values(X_sample)
                if isinstance(shap_vals, list):
                    shap_vals = shap_vals[1]
                elif getattr(shap_vals, "ndim", 2) == 3:
                    shap_vals = shap_vals[:, :, 1]
            mean_abs = np.abs(np.asarray(shap_vals)).mean(axis=0)
            shap_summary = (
                pd.DataFrame({"feature": feature_names, "mean_abs_shap": mean_abs})
                .sort_values("mean_abs_shap", ascending=False)
                .reset_index(drop=True)
            )
        except Exception:
            shap_summary = None

    all_probs = cal_pipe.predict_proba(X)[:, 1]

    limitations = [
        "Predicts historical behavioural return propensity ONLY — never medical eligibility or donation suitability.",
        "Original benchmark dataset contains 748 records from one mobile blood drive (Taiwan, 2007); no blood-group or demographic fields.",
        "Single-month snapshot target limits temporal cohort validation; collect longitudinal donor timestamps for production drift monitoring.",
    ]

    if save_artifacts:
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        joblib.dump(cal_pipe, MODELS_DIR / "donor_calibrated_model.joblib")
        meta = {
            "best_model": best_name,
            "trained_at": datetime.now(timezone.utc).isoformat(),
            "dataset_rows": int(len(df)),
            "features": feature_names,
            "metrics": metrics_rows,
            "calibration": calibration_data,
        }
        (MODELS_DIR / "donor_model_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    return DonorModelResult(
        best_model_name=best_name,
        models_metrics=metrics_rows,
        best_pipeline=best_pipe,
        calibrated_pipeline=cal_pipe,
        feature_names=feature_names,
        roc_curves=roc_curves,
        pr_curves=pr_curves,
        calibration_data=calibration_data,
        feature_importance=importance_df,
        shap_summary=shap_summary,
        y_test=y_test,
        y_prob_test=y_prob_test,
        y_prob_calibrated=y_prob_cal,
        all_probabilities=all_probs,
        dataset_rows=int(len(df)),
        positive_rate=float(y.mean()),
        train_size=int(len(X_train)),
        test_size=int(len(X_test)),
        limitations=limitations,
    )
