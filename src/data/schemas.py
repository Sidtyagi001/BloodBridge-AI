"""Dataset schemas, data dictionaries, and validation helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from src.config.settings import BLOOD_GROUPS

DONOR_CANONICAL_COLS = {
    "recency": ["Recency (months)", "recency", "Recency", "recency_months"],
    "frequency": ["Frequency (times)", "frequency", "Frequency", "frequency_times"],
    "monetary": ["Monetary (c.c. blood)", "monetary", "Monetary", "monetary_cc"],
    "time": ["Time (months)", "time", "Time", "time_months"],
    "target": [
        "whether he/she donated blood in March 2007",
        "target",
        "Target",
        "donated",
        "returned",
    ],
}

DEMAND_REQUIRED_COLS = ["date", "blood_group", "units_demanded"]
INVENTORY_REQUIRED_COLS = ["batch_id", "blood_group", "units_available", "collection_date", "expiry_date"]
MOVEMENTS_REQUIRED_COLS = ["date", "blood_group", "movement_type", "units"]
CAMPAIGNS_REQUIRED_COLS = ["campaign_id", "campaign_name", "start_date", "blood_group_focus", "invited_count", "attended_count", "units_collected"]


@dataclass
class ValidationResult:
    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    cleaned_df: pd.DataFrame | None = None
    summary: dict[str, Any] = field(default_factory=dict)


def normalize_donor_dataframe(df: pd.DataFrame) -> ValidationResult:
    """Validate and standardize donor RFMTC dataset (supports original UCI column names)."""
    errors: list[str] = []
    warnings: list[str] = []

    if df is None or df.empty:
        return ValidationResult(is_valid=False, errors=["Dataset is empty. Please provide at least one row."])

    df_clean = df.copy()
    df_clean.columns = [str(c).strip() for c in df_clean.columns]

    rename_map: dict[str, str] = {}
    for canonical, aliases in DONOR_CANONICAL_COLS.items():
        for alias in aliases:
            if alias in df_clean.columns:
                rename_map[alias] = canonical
                break

    df_clean = df_clean.rename(columns=rename_map)

    required = ["recency", "frequency", "time", "target"]
    missing_cols = [c for c in required if c not in df_clean.columns]
    if missing_cols:
        errors.append(
            f"Missing required donor columns: {missing_cols}. "
            "Expected UCI RFMTC headers such as 'Recency (months)', 'Frequency (times)', "
            "'Time (months)', and 'whether he/she donated blood in March 2007' (or 'target')."
        )
        return ValidationResult(is_valid=False, errors=errors)

    if "monetary" not in df_clean.columns:
        warnings.append(
            "Column 'monetary' (c.c. blood) not found; derived as frequency * 250 c.c. "
            "for descriptive display only (not used as an independent ML feature)."
        )
        df_clean["monetary"] = pd.to_numeric(df_clean["frequency"], errors="coerce") * 250

    for col in ["recency", "frequency", "monetary", "time", "target"]:
        df_clean[col] = pd.to_numeric(df_clean[col], errors="coerce")

    null_counts = df_clean[["recency", "frequency", "time", "target"]].isna().sum()
    if null_counts.sum() > 0:
        warnings.append(f"Coerced invalid/missing numeric values: {null_counts[null_counts > 0].to_dict()}")
        df_clean = df_clean.dropna(subset=["recency", "frequency", "time", "target"]).reset_index(drop=True)

    if df_clean.empty:
        return ValidationResult(is_valid=False, errors=["No valid numeric donor rows remain after cleaning."])

    unique_targets = set(df_clean["target"].unique())
    if not unique_targets.issubset({0, 1, 0.0, 1.0}):
        errors.append(f"Target column must be binary (0 or 1). Found values: {sorted(unique_targets)[:10]}")
        return ValidationResult(is_valid=False, errors=errors)

    df_clean["target"] = df_clean["target"].astype(int)

    if (df_clean["recency"] < 0).any() or (df_clean["frequency"] < 0).any() or (df_clean["time"] < 0).any():
        warnings.append("Negative values detected in Recency/Frequency/Time; clipped to 0.")
        for c in ["recency", "frequency", "time", "monetary"]:
            df_clean[c] = df_clean[c].clip(lower=0)

    # Check exact collinearity between monetary and frequency
    if len(df_clean) > 2:
        ratio = df_clean["monetary"] / df_clean["frequency"].replace(0, pd.NA)
        if ratio.dropna().nunique() == 1:
            warnings.append(
                "Monetary volume is an exact constant multiple of Frequency (perfect collinearity). "
                "ML models drop Monetary to avoid redundant features."
            )

    summary = {
        "rows": int(len(df_clean)),
        "positive_rate": float(df_clean["target"].mean()),
        "positive_count": int(df_clean["target"].sum()),
        "negative_count": int((df_clean["target"] == 0).sum()),
    }
    return ValidationResult(is_valid=True, errors=errors, warnings=warnings, cleaned_df=df_clean, summary=summary)


def validate_demand_dataframe(df: pd.DataFrame) -> ValidationResult:
    """Validate daily/periodic blood demand time-series records."""
    errors: list[str] = []
    warnings: list[str] = []

    if df is None or df.empty:
        return ValidationResult(is_valid=False, errors=["Demand dataset is empty."])

    df_clean = df.copy()
    df_clean.columns = [str(c).strip().lower() for c in df_clean.columns]

    missing_cols = [c for c in DEMAND_REQUIRED_COLS if c not in df_clean.columns]
    if missing_cols:
        return ValidationResult(
            is_valid=False,
            errors=[f"Missing required demand columns: {missing_cols}. Required: {DEMAND_REQUIRED_COLS}."],
        )

    df_clean["date"] = pd.to_datetime(df_clean["date"], errors="coerce")
    bad_dates = int(df_clean["date"].isna().sum())
    if bad_dates:
        warnings.append(f"Dropped {bad_dates} rows with invalid dates.")
        df_clean = df_clean.dropna(subset=["date"])

    df_clean["blood_group"] = df_clean["blood_group"].astype(str).str.strip().str.upper()
    unexpected_bg = sorted(set(df_clean["blood_group"]) - set(BLOOD_GROUPS))
    if unexpected_bg:
        warnings.append(f"Unexpected blood group labels detected: {unexpected_bg}")

    df_clean["units_demanded"] = pd.to_numeric(df_clean["units_demanded"], errors="coerce")
    bad_units = int(df_clean["units_demanded"].isna().sum())
    if bad_units:
        warnings.append(f"Dropped {bad_units} rows with missing/non-numeric units_demanded.")
        df_clean = df_clean.dropna(subset=["units_demanded"])

    if (df_clean["units_demanded"] < 0).any():
        neg_count = int((df_clean["units_demanded"] < 0).sum())
        warnings.append(f"Found {neg_count} negative demand values; clipped to 0.")
        df_clean["units_demanded"] = df_clean["units_demanded"].clip(lower=0)

    if df_clean.empty:
        return ValidationResult(is_valid=False, errors=["No valid demand rows remain after validation."])

    df_clean = df_clean.sort_values(["date", "blood_group"]).reset_index(drop=True)
    summary = {
        "rows": int(len(df_clean)),
        "date_min": df_clean["date"].min().strftime("%Y-%m-%d"),
        "date_max": df_clean["date"].max().strftime("%Y-%m-%d"),
        "blood_groups": sorted(df_clean["blood_group"].unique().tolist()),
        "total_units": float(df_clean["units_demanded"].sum()),
    }
    return ValidationResult(is_valid=True, errors=errors, warnings=warnings, cleaned_df=df_clean, summary=summary)


def validate_inventory_dataframe(df: pd.DataFrame) -> ValidationResult:
    """Validate blood inventory batch records, checking dates and negative stock."""
    errors: list[str] = []
    warnings: list[str] = []

    if df is None or df.empty:
        return ValidationResult(is_valid=False, errors=["Inventory dataset is empty."])

    df_clean = df.copy()
    df_clean.columns = [str(c).strip().lower() for c in df_clean.columns]

    missing_cols = [c for c in INVENTORY_REQUIRED_COLS if c not in df_clean.columns]
    if missing_cols:
        return ValidationResult(
            is_valid=False,
            errors=[f"Missing required inventory columns: {missing_cols}. Required: {INVENTORY_REQUIRED_COLS}."],
        )

    df_clean["blood_group"] = df_clean["blood_group"].astype(str).str.strip().str.upper()
    unexpected_bg = sorted(set(df_clean["blood_group"]) - set(BLOOD_GROUPS))
    if unexpected_bg:
        warnings.append(f"Unexpected blood group labels detected: {unexpected_bg}")

    df_clean["units_available"] = pd.to_numeric(df_clean["units_available"], errors="coerce").fillna(0)
    if (df_clean["units_available"] < 0).any():
        neg_n = int((df_clean["units_available"] < 0).sum())
        warnings.append(f"Detected {neg_n} negative inventory batch(es); flagged as data quality issue and clipped to 0.")
        df_clean["negative_stock_flag"] = df_clean["units_available"] < 0
        df_clean["units_available"] = df_clean["units_available"].clip(lower=0)
    else:
        df_clean["negative_stock_flag"] = False

    df_clean["collection_date"] = pd.to_datetime(df_clean["collection_date"], errors="coerce")
    df_clean["expiry_date"] = pd.to_datetime(df_clean["expiry_date"], errors="coerce")

    inconsistent_dates = (
        df_clean["collection_date"].notna()
        & df_clean["expiry_date"].notna()
        & (df_clean["expiry_date"] < df_clean["collection_date"])
    )
    if inconsistent_dates.any():
        warnings.append(
            f"Detected {int(inconsistent_dates.sum())} batch(es) with expiry_date earlier than collection_date."
        )
    df_clean["inconsistent_date_flag"] = inconsistent_dates

    summary = {
        "batches": int(len(df_clean)),
        "total_units": int(df_clean["units_available"].sum()),
        "blood_groups": sorted(df_clean["blood_group"].unique().tolist()),
        "inconsistent_dates": int(inconsistent_dates.sum()),
        "negative_batches": int(df_clean["negative_stock_flag"].sum()),
    }
    return ValidationResult(is_valid=True, errors=errors, warnings=warnings, cleaned_df=df_clean, summary=summary)


def validate_movements_dataframe(df: pd.DataFrame) -> ValidationResult:
    """Validate stock movement ledger records."""
    if df is None or df.empty:
        return ValidationResult(is_valid=False, errors=["Movements dataset is empty."])

    warnings: list[str] = []
    df_clean = df.copy()
    df_clean.columns = [str(c).strip().lower() for c in df_clean.columns]

    missing_cols = [c for c in MOVEMENTS_REQUIRED_COLS if c not in df_clean.columns]
    if missing_cols:
        return ValidationResult(
            is_valid=False,
            errors=[f"Missing required movement columns: {missing_cols}."],
        )

    df_clean["date"] = pd.to_datetime(df_clean["date"], errors="coerce")
    if df_clean["date"].isna().any():
        warnings.append(f"Dropped {int(df_clean['date'].isna().sum())} movement rows with invalid dates.")
        df_clean = df_clean.dropna(subset=["date"])

    df_clean["blood_group"] = df_clean["blood_group"].astype(str).str.strip().str.upper()
    df_clean["movement_type"] = df_clean["movement_type"].astype(str).str.strip().str.title()
    df_clean["units"] = pd.to_numeric(df_clean["units"], errors="coerce").fillna(0)

    if df_clean.empty:
        return ValidationResult(is_valid=False, errors=["No valid movement rows remain after cleaning."])

    return ValidationResult(
        is_valid=True,
        warnings=warnings,
        cleaned_df=df_clean.sort_values("date").reset_index(drop=True),
        summary={
            "rows": int(len(df_clean)),
            "date_min": df_clean["date"].min().strftime("%Y-%m-%d"),
            "date_max": df_clean["date"].max().strftime("%Y-%m-%d"),
        },
    )


def profile_dataframe(df: pd.DataFrame, name: str, source_type: str, source_desc: str) -> dict[str, Any]:
    """Build a structured data-quality profile for the Data Centre."""
    missing = df.isna().sum()
    missing_dict = {col: int(cnt) for col, cnt in missing.items()}
    date_range = "N/A"
    for col in df.columns:
        if "date" in col.lower():
            parsed = pd.to_datetime(df[col], errors="coerce").dropna()
            if not parsed.empty:
                date_range = f"{parsed.min().strftime('%Y-%m-%d')} to {parsed.max().strftime('%Y-%m-%d')}"
                break
    return {
        "name": name,
        "source_type": source_type,
        "source_description": source_desc,
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "column_names": list(df.columns),
        "dtypes": {c: str(t) for c, t in df.dtypes.items()},
        "missing_values": missing_dict,
        "total_missing": int(missing.sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "date_range": date_range,
    }


DATA_DICTIONARY: list[dict[str, str]] = [
    {"dataset": "Donor History (Real — UCI)", "column": "Recency (months)", "type": "int", "description": "Months since the donor's most recent blood donation."},
    {"dataset": "Donor History (Real — UCI)", "column": "Frequency (times)", "type": "int", "description": "Total number of historical donations by the donor."},
    {"dataset": "Donor History (Real — UCI)", "column": "Monetary (c.c. blood)", "type": "int", "description": "Total cumulative blood volume donated in cubic centimeters (= 250 × Frequency)."},
    {"dataset": "Donor History (Real — UCI)", "column": "Time (months)", "type": "int", "description": "Months since the donor's first recorded donation."},
    {"dataset": "Donor History (Real — UCI)", "column": "target", "type": "binary (0/1)", "description": "Whether the donor donated blood in March 2007 (1 = yes, 0 = no)."},
    {"dataset": "Blood Demand (Synthetic)", "column": "date", "type": "date", "description": "Calendar day of hospital blood issue / demand record."},
    {"dataset": "Blood Demand (Synthetic)", "column": "blood_group", "type": "str", "description": "ABO/Rh blood group label (O+, O-, A+, A-, B+, B-, AB+, AB-)."},
    {"dataset": "Blood Demand (Synthetic)", "column": "units_demanded", "type": "int", "description": "Synthetic daily units requested/issued across hospital departments."},
    {"dataset": "Blood Inventory (Synthetic)", "column": "batch_id", "type": "str", "description": "Synthetic unique batch identifier for demonstration."},
    {"dataset": "Blood Inventory (Synthetic)", "column": "blood_group", "type": "str", "description": "ABO/Rh blood group label."},
    {"dataset": "Blood Inventory (Synthetic)", "column": "units_available", "type": "int", "description": "Units currently available in the batch snapshot."},
    {"dataset": "Blood Inventory (Synthetic)", "column": "collection_date", "type": "date", "description": "Synthetic collection date used for shelf-life demonstration."},
    {"dataset": "Blood Inventory (Synthetic)", "column": "expiry_date", "type": "date", "description": "Synthetic expiry date (42-day red-cell shelf-life illustration)."},
    {"dataset": "Stock Movements (Synthetic)", "column": "movement_type", "type": "str", "description": "Incoming (Collection / Transfer In) or Outgoing (Hospital Issue / Expired)."},
    {"dataset": "Stock Movements (Synthetic)", "column": "units", "type": "int", "description": "Quantity of units moved (positive integer)."},
    {"dataset": "Donation Campaigns (Synthetic)", "column": "invited_count", "type": "int", "description": "Number of previous donors contacted in the synthetic drive."},
    {"dataset": "Donation Campaigns (Synthetic)", "column": "attended_count", "type": "int", "description": "Number of contacted donors who attended the drive."},
    {"dataset": "Donation Campaigns (Synthetic)", "column": "units_collected", "type": "int", "description": "Synthetic units collected during the drive."},
]
