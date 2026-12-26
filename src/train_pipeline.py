"""Reproducible CLI pipeline: generates synthetic demo CSVs, trains models & prints metrics."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.data.database import log_model_run
from src.data.loader import load_demand_data, load_donor_data, load_inventory_data
from src.data.synthetic_generator import generate_and_save_all_synthetic
from src.models.demand_model import forecast_demand
from src.models.donor_model import train_donor_models
from src.models.inventory_engine import compute_inventory_summary


def main() -> None:
    print("1. Generating deterministic synthetic demonstration datasets (seed=42)...")
    syn = generate_and_save_all_synthetic()
    for k, df in syn.items():
        print(f"   - {k}: {len(df)} rows")

    print("\n2. Loading real UCI donor benchmark (data/sample/transfusion.data)...")
    donor_res = load_donor_data()
    if not donor_res.is_valid:
        raise RuntimeError(f"Donor dataset validation failed: {donor_res.errors}")
    print(f"   - Rows: {donor_res.summary['rows']} | Positive rate: {donor_res.summary['positive_rate']:.4f}")
    for w in donor_res.warnings:
        print(f"   - Warning: {w}")

    print("\n3. Training & calibrating Engine 1 (Donor Intelligence)...")
    d_model = train_donor_models(donor_res.cleaned_df, save_artifacts=True)
    print(f"   - Best model (by CV ROC-AUC): {d_model.best_model_name}")
    print(json.dumps(d_model.models_metrics, indent=2))
    print(f"   - Calibration: {json.dumps(d_model.calibration_data)}")
    print("   - Top permutation features:")
    print(d_model.feature_importance.to_string(index=False))
    log_model_run("Donor Intelligence", d_model.best_model_name, "UCI transfusion.data", d_model.models_metrics[0])

    print("\n4. Running Engine 2 (Demand Forecasting — chronological expanding CV)...")
    demand_res, _ = load_demand_data()
    fc = forecast_demand(demand_res.cleaned_df, blood_group="ALL", horizon_days=14)
    print(f"   - Best model (by CV MAE): {fc.best_model} | 14d forecast total: {fc.expected_total_demand:.1f} units")
    print(fc.model_comparison.to_string(index=False))

    print("\n5. Running Engine 3 (Inventory Intelligence)...")
    inv_res, _ = load_inventory_data()
    inv_sum = compute_inventory_summary(inv_res.cleaned_df)
    print(inv_sum[["blood_group", "usable_units", "expiring_7d", "min_threshold", "status"]].to_string(index=False))


if __name__ == "__main__":
    main()
