"""Engine 3 — Blood Inventory Intelligence, Thresholds & Expiry-Risk Monitoring."""

from __future__ import annotations

import pandas as pd

from src.config.settings import BLOOD_GROUPS, DEFAULT_MIN_THRESHOLDS


def compute_inventory_summary(
    inventory_df: pd.DataFrame,
    thresholds: dict[str, int] | None = None,
    reference_date: pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Aggregate batch inventory into blood-group health, thresholds & expiry risk."""
    active_thresholds = thresholds or dict(DEFAULT_MIN_THRESHOLDS)
    ref = pd.Timestamp(reference_date) if reference_date is not None else pd.Timestamp("2026-12-20")

    df = inventory_df.copy()
    df["units_available"] = pd.to_numeric(df["units_available"], errors="coerce").fillna(0).clip(lower=0)
    df["expiry_date"] = pd.to_datetime(df["expiry_date"], errors="coerce")
    df["days_to_expiry"] = (df["expiry_date"] - ref).dt.days

    rows: list[dict] = []
    groups = sorted(
        set(BLOOD_GROUPS) | set(df["blood_group"].dropna().unique()),
        key=lambda g: BLOOD_GROUPS.index(g) if g in BLOOD_GROUPS else 99,
    )
    for bg in groups:
        sub = df[df["blood_group"] == bg]
        available = int(sub["units_available"].sum())
        expired = int(sub.loc[sub["days_to_expiry"] < 0, "units_available"].sum())
        expiring_7d = int(
            sub.loc[(sub["days_to_expiry"] >= 0) & (sub["days_to_expiry"] <= 7), "units_available"].sum()
        )
        usable = max(0, available - expired)
        min_thr = int(active_thresholds.get(bg, 30))
        gap_vs_threshold = usable - min_thr
        coverage_pct = (usable / min_thr * 100.0) if min_thr > 0 else 100.0

        if usable < min_thr * 0.75:
            status = "Critical"
        elif usable < min_thr:
            status = "Low Stock"
        elif expiring_7d > usable * 0.25 and expiring_7d > 0:
            status = "Watch"
        else:
            status = "Healthy"

        rows.append(
            {
                "blood_group": bg,
                "available_units": available,
                "expired_units": expired,
                "usable_units": usable,
                "expiring_7d": expiring_7d,
                "min_threshold": min_thr,
                "variance_vs_threshold": gap_vs_threshold,
                "threshold_coverage_pct": round(coverage_pct, 1),
                "status": status,
                "reorder_recommended": bool(usable < min_thr),
            }
        )
    return pd.DataFrame(rows)


def compute_expiry_buckets(
    inventory_df: pd.DataFrame,
    reference_date: pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Classify inventory batches into operational shelf-life risk buckets."""
    ref = pd.Timestamp(reference_date) if reference_date is not None else pd.Timestamp("2026-12-20")
    df = inventory_df.copy()
    df["units_available"] = pd.to_numeric(df["units_available"], errors="coerce").fillna(0).clip(lower=0)
    df["expiry_date"] = pd.to_datetime(df["expiry_date"], errors="coerce")
    df["days_to_expiry"] = (df["expiry_date"] - ref).dt.days

    def _bucket(d) -> str:
        if pd.isna(d):
            return "Unknown Date"
        if d < 0:
            return "Expired"
        if d <= 3:
            return "0–3 Days (Critical)"
        if d <= 7:
            return "4–7 Days (High)"
        if d <= 14:
            return "8–14 Days (Moderate)"
        return "15+ Days (Healthy)"

    df["expiry_bucket"] = df["days_to_expiry"].apply(_bucket)
    return df


def summarize_movements(movements_df: pd.DataFrame) -> pd.DataFrame:
    """Summarize daily incoming vs outgoing stock movements."""
    df = movements_df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df["units"] = pd.to_numeric(df["units"], errors="coerce").fillna(0).clip(lower=0)

    if "direction" not in df.columns:
        df["direction"] = df["movement_type"].apply(
            lambda t: "IN" if str(t).strip().lower() in {"collection", "transfer in", "incoming", "in"} else "OUT"
        )

    daily = (
        df.groupby(["date", "direction"], as_index=False)["units"]
        .sum()
        .pivot(index="date", columns="direction", values="units")
        .fillna(0)
        .reset_index()
    )
    if "IN" not in daily.columns:
        daily["IN"] = 0.0
    if "OUT" not in daily.columns:
        daily["OUT"] = 0.0
    daily["net_flow"] = daily["IN"] - daily["OUT"]
    return daily.sort_values("date").reset_index(drop=True)
