"""Shared Supply Intelligence Layer connecting Engines 1, 2, and 3."""

from __future__ import annotations

import pandas as pd


def build_integrated_supply_plan(
    inventory_summary: pd.DataFrame,
    demand_forecast_by_group: pd.DataFrame,
    horizon_days: int = 14,
    donor_high_propensity_count: int | None = None,
    donor_avg_propensity: float | None = None,
) -> pd.DataFrame:
    """Combine Inventory Intelligence + Demand Forecasting into unified shortage risk.

    IMPORTANT: Donor engagement insights are intentionally NEVER added directly to
    confirmed usable inventory — predicted willingness is not collected blood.
    """
    merged = inventory_summary.merge(
        demand_forecast_by_group[
            ["blood_group", "forecast_demand", "daily_avg_forecast", "lower_95_total", "upper_95_total", "model_used"]
        ],
        on="blood_group",
        how="left",
    )
    merged["forecast_demand"] = merged["forecast_demand"].fillna(0.0)
    merged["daily_avg_forecast"] = merged["daily_avg_forecast"].fillna(0.0)

    merged["projected_net_balance"] = (merged["usable_units"] - merged["forecast_demand"]).round(1)
    merged["projected_supply_gap"] = (merged["forecast_demand"] - merged["usable_units"]).clip(lower=0.0).round(1)
    merged["est_days_of_supply"] = merged.apply(
        lambda r: round(r["usable_units"] / r["daily_avg_forecast"], 1) if r["daily_avg_forecast"] > 0 else 999.0,
        axis=1,
    )

    def _risk_level(row: pd.Series) -> str:
        if row["projected_net_balance"] < 0 or row["est_days_of_supply"] < horizon_days * 0.6:
            return "Critical"
        if row["projected_net_balance"] < row["min_threshold"] * 0.5 or row["usable_units"] < row["min_threshold"]:
            return "Warning"
        return "Healthy"

    merged["shortage_risk"] = merged.apply(_risk_level, axis=1)

    def _recommended_action(row: pd.Series) -> str:
        if row["shortage_risk"] == "Critical":
            return (
                f"Prioritize targeted outreach planning (~{int(round(row['projected_supply_gap']))} unit gap "
                f"over {horizon_days}d). Verify actual inventory manually before operational action."
            )
        if row["shortage_risk"] == "Warning":
            return "Monitor closely; review upcoming drive schedule and near-expiry units."
        if row["expiring_7d"] > 0:
            return f"Adequate stock; review {int(row['expiring_7d'])} unit(s) expiring within 7 days."
        return "Within configured planning buffer."

    merged["planning_opportunity"] = merged.apply(_recommended_action, axis=1)

    # Attach non-additive donor context flag for transparency
    merged.attrs["donor_context"] = {
        "high_propensity_count": donor_high_propensity_count,
        "avg_propensity": donor_avg_propensity,
        "note": (
            "Donor return-propensity estimates reflect behavioral likelihood from separate "
            "anonymized donor history and are NOT counted as confirmed inventory."
        ),
    }
    return merged.sort_values(["shortage_risk", "projected_net_balance"], ascending=[True, True]).reset_index(drop=True)
