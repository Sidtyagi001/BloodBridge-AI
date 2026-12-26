"""Unit tests for ML models, forecasting, inventory, supply planning & scenario lab."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.analytics.supply_intelligence import build_integrated_supply_plan
from src.data.loader import load_demand_data, load_donor_data, load_inventory_data, load_movements_data
from src.features.donor_features import build_donor_features, compute_segment_summary, segment_donors_rfm
from src.models.demand_model import (
    detect_demand_surges,
    forecast_all_blood_groups,
    forecast_demand,
    wape,
)
from src.models.donor_model import compute_threshold_metrics, train_donor_models
from src.models.inventory_engine import (
    compute_expiry_buckets,
    compute_inventory_summary,
    summarize_movements,
)
from src.simulation.scenario_simulator import ScenarioParams, run_what_if_scenario
from src.utils.formatting import fmt_int, fmt_pct, safe_divide


def test_donor_features_and_segmentation():
    donor_res = load_donor_data()
    df = donor_res.cleaned_df
    feats = build_donor_features(df)
    assert "monetary" not in feats.columns  # dropped exact collinearity
    assert feats.isna().sum().sum() == 0

    seg_df = segment_donors_rfm(df)
    assert "segment" in seg_df.columns
    assert seg_df["engagement_score"].between(0, 100).all()

    summary = compute_segment_summary(seg_df)
    assert int(summary["donor_count"].sum()) == len(df)


def test_donor_model_training_and_errors():
    tiny_df = pd.DataFrame(
        {"recency": [1, 2, 3], "frequency": [5, 1, 2], "time": [10, 4, 6], "target": [1, 0, 0]}
    )
    with pytest.raises(ValueError, match="Insufficient"):
        train_donor_models(tiny_df)

    donor_res = load_donor_data()
    result = train_donor_models(donor_res.cleaned_df, save_artifacts=False)
    assert len(result.models_metrics) >= 3
    assert 0.5 <= result.models_metrics[0]["cv_roc_auc"] <= 1.0
    assert 0.0 <= result.calibration_data["calibrated_brier"] <= 1.0
    assert np.all((result.all_probabilities >= 0.0) & (result.all_probabilities <= 1.0))

    tm = compute_threshold_metrics(result.y_test, result.y_prob_calibrated, threshold=0.35)
    assert tm["tp"] + tm["fp"] + tm["fn"] + tm["tn"] == len(result.y_test)


def test_demand_forecasting_and_wape():
    assert wape([10, 20], [10, 20]) == 0.0
    assert wape([0, 0], [1, 2]) == 0.0
    assert pytest.approx(wape([10, 10], [8, 12]), 0.001) == 0.2

    demand_res, _ = load_demand_data()
    fc = forecast_demand(demand_res.cleaned_df, blood_group="O+", horizon_days=14)
    assert len(fc.forecast) == 14
    assert (fc.forecast["forecast_units"] >= 0).all()
    assert (fc.forecast["upper_95"] >= fc.forecast["forecast_units"]).all()
    assert (fc.forecast["lower_95"] <= fc.forecast["forecast_units"]).all()
    assert not fc.model_comparison.empty

    fc_all = forecast_all_blood_groups(demand_res.cleaned_df, horizon_days=14)
    assert len(fc_all) == 8

    surges = detect_demand_surges(demand_res.cleaned_df, z_threshold=2.0)
    assert "z_score" in surges.columns


def test_inventory_shortage_and_scenario_simulator():
    demand_res, _ = load_demand_data()
    inv_res, _ = load_inventory_data()
    mov_res, _ = load_movements_data()

    inv_sum = compute_inventory_summary(inv_res.cleaned_df)
    assert len(inv_sum) == 8
    assert (inv_sum["usable_units"] >= 0).all()

    exp_df = compute_expiry_buckets(inv_res.cleaned_df)
    assert "expiry_bucket" in exp_df.columns

    daily_mov = summarize_movements(mov_res.cleaned_df)
    assert {"IN", "OUT", "net_flow"}.issubset(daily_mov.columns)

    fc_groups = forecast_all_blood_groups(demand_res.cleaned_df, horizon_days=14)
    plan = build_integrated_supply_plan(inv_sum, fc_groups, horizon_days=14)
    assert "shortage_risk" in plan.columns
    assert "donor_context" in plan.attrs

    params = ScenarioParams(
        name="Stress +30%",
        demand_increase_pct=30.0,
        delayed_shipment_units=80,
        donor_participation_drop_pct=20.0,
    )
    sim_df, summary = run_what_if_scenario(plan, params)
    assert summary["scenario_total_demand"] > summary["base_total_demand"]
    assert summary["scenario_usable_stock"] <= summary["base_usable_stock"]
    assert "scenario_severity" in sim_df.columns


def test_formatting_helpers():
    assert safe_divide(10, 0, default=-1.0) == -1.0
    assert safe_divide(10, 4) == 2.5
    assert fmt_int(1234.6) == "1,235"
    assert fmt_pct(0.238) == "23.8%"
