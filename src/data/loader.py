"""Unified data loading layer for BloodBridge AI."""

from __future__ import annotations

import pandas as pd

from src.config.settings import (
    SYNTHETIC_CAMPAIGNS_PATH,
    SYNTHETIC_DEMAND_PATH,
    SYNTHETIC_INVENTORY_PATH,
    SYNTHETIC_MOVEMENTS_PATH,
    TRANSFUSION_DATA_PATH,
)
from src.data.schemas import (
    ValidationResult,
    normalize_donor_dataframe,
    validate_demand_dataframe,
    validate_inventory_dataframe,
    validate_movements_dataframe,
)
from src.data.synthetic_generator import generate_and_save_all_synthetic


def ensure_synthetic_datasets() -> None:
    if not all(
        p.exists()
        for p in [
            SYNTHETIC_DEMAND_PATH,
            SYNTHETIC_INVENTORY_PATH,
            SYNTHETIC_MOVEMENTS_PATH,
            SYNTHETIC_CAMPAIGNS_PATH,
        ]
    ):
        generate_and_save_all_synthetic()


def load_donor_data(uploaded_df: pd.DataFrame | None = None) -> ValidationResult:
    """Load real UCI transfusion.data benchmark or a user-uploaded donor CSV."""
    if uploaded_df is not None:
        return normalize_donor_dataframe(uploaded_df)

    if not TRANSFUSION_DATA_PATH.exists():
        return ValidationResult(
            is_valid=False,
            errors=[
                f"Benchmark donor dataset not found at {TRANSFUSION_DATA_PATH}. "
                "Upload a compatible CSV in the Data Centre."
            ],
        )
    raw = pd.read_csv(TRANSFUSION_DATA_PATH)
    return normalize_donor_dataframe(raw)


def load_demand_data(uploaded_df: pd.DataFrame | None = None) -> tuple[ValidationResult, str]:
    if uploaded_df is not None:
        return validate_demand_dataframe(uploaded_df), "USER_UPLOAD"
    ensure_synthetic_datasets()
    raw = pd.read_csv(SYNTHETIC_DEMAND_PATH)
    return validate_demand_dataframe(raw), "SYNTHETIC_DEMO"


def load_inventory_data(uploaded_df: pd.DataFrame | None = None) -> tuple[ValidationResult, str]:
    if uploaded_df is not None:
        return validate_inventory_dataframe(uploaded_df), "USER_UPLOAD"
    ensure_synthetic_datasets()
    raw = pd.read_csv(SYNTHETIC_INVENTORY_PATH)
    return validate_inventory_dataframe(raw), "SYNTHETIC_DEMO"


def load_movements_data(uploaded_df: pd.DataFrame | None = None) -> tuple[ValidationResult, str]:
    if uploaded_df is not None:
        return validate_movements_dataframe(uploaded_df), "USER_UPLOAD"
    ensure_synthetic_datasets()
    raw = pd.read_csv(SYNTHETIC_MOVEMENTS_PATH)
    return validate_movements_dataframe(raw), "SYNTHETIC_DEMO"


def load_campaigns_data() -> tuple[pd.DataFrame, str]:
    ensure_synthetic_datasets()
    return pd.read_csv(SYNTHETIC_CAMPAIGNS_PATH), "SYNTHETIC_DEMO"
