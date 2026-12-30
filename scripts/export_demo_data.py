"""Export real datasets and precomputed Python model outputs for the static GitHub Pages demo.

Run locally from the repository root:
    python scripts/export_demo_data.py

This script reads the real UCI benchmark and deterministic synthetic demo CSVs,
runs the exact BloodBridge AI pipelines (Donor Intelligence, Demand Forecasting,
and Inventory Intelligence), and writes a compact JSON bundle to demo/data/demo_bundle.json.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.config.settings import (
    BLOOD_GROUPS,
    DEFAULT_HORIZON_DAYS,
    DEFAULT_MIN_THRESHOLDS,
    DEFAULT_RANDOM_SEED,
    RESPONSIBLE_AI_DISCLAIMER,
    SYNTHETIC_CAMPAIGNS_PATH,
    SYNTHETIC_DATA_NOTICE,
)
from src.data.loader import (
    load_demand_data,
    load_donor_data,
    load_inventory_data,
    load_movements_data,
)
from src.models.demand_model import detect_demand_surges, forecast_demand
from src.models.donor_model import train_donor_models


def _round_list(values: list[float] | np.ndarray, digits: int = 4) -> list[float]:
    return [round(float(v), digits) for v in values]


def _export_forecast_obj(fc_res: Any, history_tail: int = 120) -> dict[str, Any]:
    hist = fc_res.history.tail(history_tail)
    comp_rows = []
    for _, r in fc_res.model_comparison.iterrows():
        comp_rows.append(
            {
                "model": str(r["model"]),
                "mae": None if pd.isna(r["mae"]) else round(float(r["mae"]), 2),
                "rmse": None if pd.isna(r["rmse"]) else round(float(r["rmse"]), 2),
                "wape_pct": None if pd.isna(r["wape_pct"]) else round(float(r["wape_pct"]), 2),
                "folds": int(r["folds"]),
            }
        )
    return {
        "series_label": str(fc_res.series_label),
        "best_model": str(fc_res.best_model),
        "expected_total_demand": round(float(fc_res.expected_total_demand), 1),
        "residual_std": round(float(fc_res.residual_std), 3),
        "model_comparison": comp_rows,
        "history": [
            {"date": d.strftime("%Y-%m-%d"), "units": round(float(u), 1)}
            for d, u in zip(hist["date"], hist["units_demanded"])
        ],
        "forecast": [
            {
                "date": r["date"].strftime("%Y-%m-%d"),
                "forecast": round(float(r["forecast_units"]), 2),
                "lower_80": round(float(r["lower_80"]), 2),
                "upper_80": round(float(r["upper_80"]), 2),
                "lower_95": round(float(r["lower_95"]), 2),
                "upper_95": round(float(r["upper_95"]), 2),
            }
            for _, r in fc_res.forecast.iterrows()
        ],
    }


def main() -> None:
    print("Loading datasets...")
    donor_res = load_donor_data()
    if not donor_res.is_valid or donor_res.cleaned_df is None:
        raise RuntimeError(f"Donor validation failed: {donor_res.errors}")

    demand_res, demand_origin = load_demand_data()
    inv_res, inv_origin = load_inventory_data()
    mov_res, mov_origin = load_movements_data()

    if not demand_res.is_valid or demand_res.cleaned_df is None:
        raise RuntimeError(f"Demand validation failed: {demand_res.errors}")
    if not inv_res.is_valid or inv_res.cleaned_df is None:
        raise RuntimeError(f"Inventory validation failed: {inv_res.errors}")
    if not mov_res.is_valid or mov_res.cleaned_df is None:
        raise RuntimeError(f"Movements validation failed: {mov_res.errors}")

    campaigns_df = pd.read_csv(SYNTHETIC_CAMPAIGNS_PATH)

    print("Training Engine 1 (Donor Intelligence)...")
    d_model = train_donor_models(donor_res.cleaned_df, save_artifacts=False)

    roc_compact = {
        name: {"fpr": _round_list(curve["fpr"], 4), "tpr": _round_list(curve["tpr"], 4)}
        for name, curve in d_model.roc_curves.items()
    }
    pr_compact = {
        name: {"precision": _round_list(curve["precision"], 4), "recall": _round_list(curve["recall"], 4)}
        for name, curve in d_model.pr_curves.items()
    }
    perm_imp = [
        {
            "feature": str(r["feature"]),
            "importance_mean": round(float(r["importance_mean"]), 4),
            "importance_std": round(float(r["importance_std"]), 4),
        }
        for _, r in d_model.feature_importance.iterrows()
    ]
    shap_imp = None
    if d_model.shap_summary is not None:
        shap_imp = [
            {"feature": str(r["feature"]), "mean_abs_shap": round(float(r["mean_abs_shap"]), 4)}
            for _, r in d_model.shap_summary.iterrows()
        ]

    print("Running Engine 2 (Demand Forecasting — horizons 7, 14, 30)...")
    demand_df = demand_res.cleaned_df
    forecasts_all: dict[str, Any] = {}
    forecasts_by_group: dict[str, dict[str, Any]] = {}
    for horizon in (7, 14, 30):
        h_key = str(horizon)
        fc_all = forecast_demand(demand_df, blood_group="ALL", horizon_days=horizon)
        forecasts_all[h_key] = _export_forecast_obj(fc_all, history_tail=120)
        forecasts_by_group[h_key] = {}
        for bg in BLOOD_GROUPS:
            fc_bg = forecast_demand(demand_df, blood_group=bg, horizon_days=horizon)
            obj = _export_forecast_obj(fc_bg, history_tail=90)
            prior = float(fc_bg.history.tail(horizon)["units_demanded"].sum())
            obj["prior_period_demand"] = round(prior, 1)
            obj["daily_avg_forecast"] = round(fc_bg.expected_total_demand / horizon, 2)
            obj["lower_95_total"] = round(float(fc_bg.forecast["lower_95"].sum()), 1)
            obj["upper_95_total"] = round(float(fc_bg.forecast["upper_95"].sum()), 1)
            forecasts_by_group[h_key][bg] = obj

    surges_df = detect_demand_surges(demand_df, z_threshold=2.0)
    surges_list = [
        {
            "date": r["date"].strftime("%Y-%m-%d"),
            "units_demanded": int(r["units_demanded"]),
            "rolling_mean": round(float(r["rolling_mean"]), 1),
            "z_score": round(float(r["z_score"]), 2),
        }
        for _, r in surges_df.head(25).iterrows()
    ]

    demand_records = [
        [
            pd.Timestamp(r["date"]).strftime("%Y-%m-%d"),
            str(r["blood_group"]),
            int(r["units_demanded"]),
        ]
        for _, r in demand_df.iterrows()
    ]

    donor_records = [
        [
            int(r["recency"]),
            int(r["frequency"]),
            int(r["monetary"]),
            int(r["time"]),
            int(r["target"]),
        ]
        for _, r in donor_res.cleaned_df.iterrows()
    ]

    inv_batches = []
    for _, r in inv_res.cleaned_df.iterrows():
        inv_batches.append(
            {
                "batch_id": str(r["batch_id"]),
                "blood_group": str(r["blood_group"]),
                "component": str(r.get("component", "Whole Blood (RBC)")),
                "units_available": int(r["units_available"]),
                "collection_date": pd.Timestamp(r["collection_date"]).strftime("%Y-%m-%d"),
                "expiry_date": pd.Timestamp(r["expiry_date"]).strftime("%Y-%m-%d"),
                "storage_location": str(r.get("storage_location", "Main Vault")),
                "data_origin": inv_origin,
            }
        )

    mov_records = [
        [
            pd.Timestamp(r["date"]).strftime("%Y-%m-%d"),
            str(r["blood_group"]),
            str(r["movement_type"]),
            str(r["direction"]),
            int(r["units"]),
        ]
        for _, r in mov_res.cleaned_df.iterrows()
    ]

    campaigns_list = []
    for _, r in campaigns_df.iterrows():
        campaigns_list.append(
            {
                "campaign_id": str(r["campaign_id"]),
                "campaign_name": str(r["campaign_name"]),
                "start_date": str(r["start_date"]),
                "blood_group_focus": str(r["blood_group_focus"]),
                "invited_count": int(r["invited_count"]),
                "attended_count": int(r["attended_count"]),
                "units_collected": int(r["units_collected"]),
                "response_rate": round(float(r["response_rate"]), 4),
                "collection_yield": round(float(r["collection_yield"]), 4),
            }
        )

    bundle = {
        "meta": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "random_seed": DEFAULT_RANDOM_SEED,
            "default_horizon_days": DEFAULT_HORIZON_DAYS,
            "reference_date": "2026-12-20",
            "blood_groups": BLOOD_GROUPS,
            "default_min_thresholds": DEFAULT_MIN_THRESHOLDS,
            "disclaimer": RESPONSIBLE_AI_DISCLAIMER,
            "synthetic_notice": SYNTHETIC_DATA_NOTICE,
            "origins": {
                "donor": "REAL_PUBLIC_BENCHMARK (UCI Blood Transfusion Service Center, 748 rows)",
                "demand": demand_origin,
                "inventory": inv_origin,
                "movements": mov_origin,
                "campaigns": "SYNTHETIC_DEMO",
            },
        },
        "donors": {
            "columns": ["recency", "frequency", "monetary", "time", "target"],
            "records": donor_records,
            "rows": int(len(donor_records)),
            "positive_rate": round(float(donor_res.summary["positive_rate"]), 4),
        },
        "donor_model": {
            "best_model_name": d_model.best_model_name,
            "dataset_rows": d_model.dataset_rows,
            "positive_rate": round(d_model.positive_rate, 4),
            "train_size": d_model.train_size,
            "test_size": d_model.test_size,
            "features": d_model.feature_names,
            "metrics": d_model.models_metrics,
            "roc_curves": roc_compact,
            "pr_curves": pr_compact,
            "calibration": d_model.calibration_data,
            "feature_importance": perm_imp,
            "shap_summary": shap_imp,
            "y_test": [int(v) for v in d_model.y_test.tolist()],
            "y_prob_test": _round_list(d_model.y_prob_test, 4),
            "y_prob_calibrated": _round_list(d_model.y_prob_calibrated, 4),
            "limitations": d_model.limitations,
        },
        "demand": {
            "columns": ["date", "blood_group", "units_demanded"],
            "records": demand_records,
            "forecasts_all": forecasts_all,
            "forecasts_by_group": forecasts_by_group,
            "surges_z2": surges_list,
        },
        "inventory": {
            "batches": inv_batches,
            "movements_columns": ["date", "blood_group", "movement_type", "direction", "units"],
            "movements": mov_records,
            "campaigns": campaigns_list,
        },
    }

    out_path = ROOT / "demo" / "data" / "demo_bundle.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(bundle, separators=(",", ":")), encoding="utf-8")
    size_kb = out_path.stat().st_size / 1024.0
    print(f"Exported {out_path} ({size_kb:.1f} KB)")
    print(f"Best donor model: {d_model.best_model_name} (CV ROC-AUC={d_model.models_metrics[0]['cv_roc_auc']})")
    print(f"Best 14d demand model (ALL): {forecasts_all['14']['best_model']}")


if __name__ == "__main__":
    main()
