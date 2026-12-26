"""Unit tests for data loading, schema validation, and edge-case handling."""

from __future__ import annotations

import pandas as pd

from src.data.loader import load_demand_data, load_donor_data, load_inventory_data, load_movements_data
from src.data.schemas import (
    normalize_donor_dataframe,
    profile_dataframe,
    validate_demand_dataframe,
    validate_inventory_dataframe,
    validate_movements_dataframe,
)


def test_real_donor_benchmark_loads_cleanly():
    res = load_donor_data()
    assert res.is_valid is True
    assert res.cleaned_df is not None
    assert len(res.cleaned_df) == 748
    assert set(["recency", "frequency", "monetary", "time", "target"]).issubset(res.cleaned_df.columns)


def test_donor_validation_empty_and_bad_columns():
    empty_res = normalize_donor_dataframe(pd.DataFrame())
    assert empty_res.is_valid is False

    bad_cols = pd.DataFrame({"foo": [1, 2], "bar": [3, 4]})
    bad_res = normalize_donor_dataframe(bad_cols)
    assert bad_res.is_valid is False
    assert "Missing required donor columns" in bad_res.errors[0]


def test_donor_validation_non_binary_target():
    df = pd.DataFrame(
        {
            "Recency (months)": [2, 4],
            "Frequency (times)": [3, 5],
            "Time (months)": [12, 24],
            "target": [0, 2],
        }
    )
    res = normalize_donor_dataframe(df)
    assert res.is_valid is False


def test_demand_validation_edge_cases():
    empty_res = validate_demand_dataframe(pd.DataFrame())
    assert empty_res.is_valid is False

    df = pd.DataFrame(
        {
            "date": ["2026-01-01", "not-a-date", "2026-01-02"],
            "blood_group": ["O+", "O+", "ZZ+"],
            "units_demanded": [10, 5, -3],
        }
    )
    res = validate_demand_dataframe(df)
    assert res.is_valid is True
    assert len(res.cleaned_df) == 2
    assert (res.cleaned_df["units_demanded"] >= 0).all()
    assert any("invalid dates" in w.lower() for w in res.warnings)
    assert any("unexpected blood group" in w.lower() for w in res.warnings)
    assert any("negative demand" in w.lower() for w in res.warnings)


def test_inventory_validation_negative_and_bad_dates():
    df = pd.DataFrame(
        {
            "batch_id": ["B1", "B2"],
            "blood_group": ["O-", "A+"],
            "units_available": [-5, 20],
            "collection_date": ["2026-12-10", "2026-12-01"],
            "expiry_date": ["2026-12-05", "2027-01-10"],
        }
    )
    res = validate_inventory_dataframe(df)
    assert res.is_valid is True
    assert res.summary["negative_batches"] == 1
    assert res.summary["inconsistent_dates"] == 1
    assert (res.cleaned_df["units_available"] >= 0).all()


def test_movements_validation_and_loaders():
    demand_res, d_origin = load_demand_data()
    inv_res, i_origin = load_inventory_data()
    mov_res, m_origin = load_movements_data()

    assert demand_res.is_valid and d_origin == "SYNTHETIC_DEMO"
    assert inv_res.is_valid and i_origin == "SYNTHETIC_DEMO"
    assert mov_res.is_valid and m_origin == "SYNTHETIC_DEMO"

    bad_mov = validate_movements_dataframe(pd.DataFrame({"x": [1]}))
    assert bad_mov.is_valid is False

    prof = profile_dataframe(demand_res.cleaned_df, "Demand", d_origin, "Test")
    assert prof["rows"] > 0
    assert prof["date_range"] != "N/A"
