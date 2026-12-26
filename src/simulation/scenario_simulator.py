"""Interactive What-If Scenario Simulator for hypothetical supply stress-testing."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd


@dataclass
class ScenarioParams:
    name: str = "Custom Stress Scenario"
    demand_increase_pct: float = 0.0        # e.g., 20, 30, 50
    seasonal_increase_pct: float = 0.0      # e.g., 10, 15
    specific_group: str = "None"            # e.g., "O-"
    specific_group_surge_pct: float = 0.0   # e.g., 40
    stock_decrease_pct: float = 0.0         # e.g., 15
    delayed_shipment_units: int = 0         # incoming stock delayed / withheld
    donor_participation_drop_pct: float = 0.0  # e.g., 10, 20, 30
    campaign_postponed: bool = False
    planned_campaign_units: int = 60        # hypothetical expected units from planned drive


def run_what_if_scenario(
    base_plan: pd.DataFrame,
    params: ScenarioParams,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Simulate a clearly-labelled hypothetical scenario against the baseline plan.

    Never treats simulated donor collections as guaranteed confirmed stock; shows
    them separately as hypothetical planned inflow.
    """
    sim = base_plan.copy()

    global_demand_mult = (1.0 + params.demand_increase_pct / 100.0) * (1.0 + params.seasonal_increase_pct / 100.0)
    stock_mult = max(0.0, 1.0 - params.stock_decrease_pct / 100.0)

    # Distribute shipment delay proportionally across blood groups by baseline demand share
    total_base_demand = float(sim["forecast_demand"].sum())
    sim["demand_share"] = sim["forecast_demand"] / total_base_demand if total_base_demand > 0 else 1.0 / max(len(sim), 1)

    sim["scenario_demand"] = sim.apply(
        lambda r: r["forecast_demand"]
        * global_demand_mult
        * (1.0 + (params.specific_group_surge_pct / 100.0) if r["blood_group"] == params.specific_group else 1.0),
        axis=1,
    ).round(1)

    # Confirmed stock adjusted for hypothetical stock loss / delayed shipment
    sim["scenario_usable_stock"] = (
        (sim["usable_units"] * stock_mult) - (sim["demand_share"] * max(0, params.delayed_shipment_units))
    ).clip(lower=0.0).round(1)

    # Hypothetical planned campaign inflow (explicitly separate from confirmed stock)
    effective_campaign_units = (
        0.0
        if params.campaign_postponed
        else max(0, params.planned_campaign_units) * max(0.0, 1.0 - params.donor_participation_drop_pct / 100.0)
    )
    sim["hypothetical_campaign_inflow"] = (sim["demand_share"] * effective_campaign_units).round(1)

    # Supply gap BEFORE hypothetical campaign inflow (conservative view)
    sim["scenario_gap_conservative"] = (sim["scenario_demand"] - sim["scenario_usable_stock"]).clip(lower=0.0).round(1)
    # Supply balance AFTER hypothetical campaign inflow
    sim["scenario_balance_with_campaign"] = (
        sim["scenario_usable_stock"] + sim["hypothetical_campaign_inflow"] - sim["scenario_demand"]
    ).round(1)

    def _severity(row: pd.Series) -> str:
        gap = row["scenario_gap_conservative"]
        if gap > row["min_threshold"] * 0.5:
            return "Severe"
        if gap > 0:
            return "Moderate"
        if row["scenario_usable_stock"] < row["min_threshold"]:
            return "Elevated"
        return "Stable"

    sim["scenario_severity"] = sim.apply(_severity, axis=1)

    summary = {
        "scenario_name": params.name,
        "base_total_demand": round(float(sim["forecast_demand"].sum()), 1),
        "scenario_total_demand": round(float(sim["scenario_demand"].sum()), 1),
        "base_usable_stock": round(float(sim["usable_units"].sum()), 1),
        "scenario_usable_stock": round(float(sim["scenario_usable_stock"].sum()), 1),
        "hypothetical_campaign_inflow": round(float(effective_campaign_units), 1),
        "base_total_gap": round(float(sim["projected_supply_gap"].sum()), 1),
        "scenario_total_gap": round(float(sim["scenario_gap_conservative"].sum()), 1),
        "groups_at_risk_base": int((sim["projected_supply_gap"] > 0).sum()),
        "groups_at_risk_scenario": int((sim["scenario_gap_conservative"] > 0).sum()),
        "assumptions": {
            "demand_increase_pct": params.demand_increase_pct,
            "seasonal_increase_pct": params.seasonal_increase_pct,
            "specific_group": params.specific_group,
            "specific_group_surge_pct": params.specific_group_surge_pct,
            "stock_decrease_pct": params.stock_decrease_pct,
            "delayed_shipment_units": params.delayed_shipment_units,
            "donor_participation_drop_pct": params.donor_participation_drop_pct,
            "campaign_postponed": params.campaign_postponed,
        },
        "disclaimer": (
            "Hypothetical stress-test simulation only — NOT a confirmed prediction or live operational event."
        ),
    }
    return sim, summary
