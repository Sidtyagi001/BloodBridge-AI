"""Deterministic generator for clearly-labelled synthetic demonstration datasets."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from src.config.settings import (
    BLOOD_GROUPS,
    DEFAULT_MIN_THRESHOLDS,
    DEFAULT_RANDOM_SEED,
    SYNTHETIC_CAMPAIGNS_PATH,
    SYNTHETIC_DATA_DIR,
    SYNTHETIC_DEMAND_PATH,
    SYNTHETIC_GROUP_SHARES,
    SYNTHETIC_INVENTORY_PATH,
    SYNTHETIC_MOVEMENTS_PATH,
)


def generate_synthetic_demand(
    days: int = 365,
    end_date: date | None = None,
    seed: int = DEFAULT_RANDOM_SEED,
) -> pd.DataFrame:
    """Generate realistic synthetic daily blood demand by blood group with seasonality & surges."""
    rng = np.random.default_rng(seed)
    end = end_date or date(2026, 12, 20)
    dates = [end - timedelta(days=i) for i in range(days - 1, -1, -1)]
    base_total_daily = 58.0

    rows: list[dict] = []
    for idx, d in enumerate(dates):
        day_of_year = d.timetuple().tm_yday
        seasonal = 1.0 + 0.14 * np.sin(2 * np.pi * (day_of_year - 30) / 365.25)
        # Mild weekday effect: slightly lower on weekends, peak Tue-Thu
        dow_factor = {0: 1.04, 1: 1.08, 2: 1.10, 3: 1.07, 4: 1.02, 5: 0.86, 6: 0.83}[d.weekday()]
        # Slight upward trend over the year
        trend = 1.0 + 0.05 * (idx / max(days - 1, 1))
        # Occasional synthetic demand surge (e.g., holiday/trauma spike)
        surge = 1.28 if (idx in {112, 113, 245, 246, 330, 331}) else 1.0

        for bg in BLOOD_GROUPS:
            mean_demand = base_total_daily * SYNTHETIC_GROUP_SHARES[bg] * seasonal * dow_factor * trend * surge
            units = max(0, int(rng.poisson(lam=max(0.5, mean_demand))))
            rows.append(
                {
                    "date": d.isoformat(),
                    "blood_group": bg,
                    "units_demanded": units,
                    "data_origin": "SYNTHETIC_DEMO",
                }
            )
    return pd.DataFrame(rows)


def generate_synthetic_inventory(
    reference_date: date | None = None,
    seed: int = DEFAULT_RANDOM_SEED,
) -> pd.DataFrame:
    """Generate a synthetic blood-unit batch inventory snapshot with expiry dates.

    Intentionally creates a realistic mix of healthy, watch, and low-stock groups
    (e.g., O- and O+ slightly tight) to demonstrate shortage detection.
    """
    rng = np.random.default_rng(seed + 1)
    ref = reference_date or date(2026, 12, 20)

    target_multipliers = {
        "O+": 0.82,   # below threshold (watch/shortage demo)
        "O-": 0.68,   # critically low demo
        "A+": 1.28,
        "A-": 1.05,
        "B+": 1.18,
        "B-": 0.85,
        "AB+": 1.35,
        "AB-": 1.15,
    }
    components = ["Whole Blood (RBC)", "Packed Red Cells"]
    locations = ["Main Vault A", "Main Vault B", "Regional Annex"]

    rows: list[dict] = []
    batch_num = 1001
    for bg in BLOOD_GROUPS:
        total_units = max(8, int(round(DEFAULT_MIN_THRESHOLDS[bg] * target_multipliers[bg])))
        n_batches = 4 if total_units >= 40 else 3
        splits = rng.multinomial(total_units, [1.0 / n_batches] * n_batches)
        for i, qty in enumerate(splits):
            if qty <= 0:
                continue
            # Ensure some batches are near expiry (3-6 days remaining)
            if i == 0 and bg in {"O+", "A+", "B+"}:
                age_days = int(rng.integers(36, 40))
            else:
                age_days = int(rng.integers(3, 33))
            col_date = ref - timedelta(days=age_days)
            exp_date = col_date + timedelta(days=42)  # illustrative 42-day RBC shelf life
            rows.append(
                {
                    "batch_id": f"SYN-{bg.replace('+', 'P').replace('-', 'N')}-{batch_num}",
                    "blood_group": bg,
                    "component": components[i % len(components)],
                    "units_available": int(qty),
                    "collection_date": col_date.isoformat(),
                    "expiry_date": exp_date.isoformat(),
                    "storage_location": locations[i % len(locations)],
                    "data_origin": "SYNTHETIC_DEMO",
                }
            )
            batch_num += 1
    return pd.DataFrame(rows)


def generate_synthetic_movements(
    days: int = 90,
    end_date: date | None = None,
    seed: int = DEFAULT_RANDOM_SEED,
) -> pd.DataFrame:
    """Generate synthetic incoming/outgoing stock movement logs over the last `days`."""
    rng = np.random.default_rng(seed + 2)
    end = end_date or date(2026, 12, 20)
    dates = [end - timedelta(days=i) for i in range(days - 1, -1, -1)]
    rows: list[dict] = []

    for d in dates:
        for bg in BLOOD_GROUPS:
            base = max(1.0, 58.0 * SYNTHETIC_GROUP_SHARES[bg])
            # Outgoing hospital issue
            issued = max(0, int(rng.poisson(base * 0.98)))
            if issued > 0:
                rows.append(
                    {
                        "date": d.isoformat(),
                        "blood_group": bg,
                        "movement_type": "Hospital Issue",
                        "direction": "OUT",
                        "units": issued,
                        "data_origin": "SYNTHETIC_DEMO",
                    }
                )
            # Incoming collection (slightly bursty to mimic blood drives)
            drive_boost = 1.65 if d.weekday() in {2, 5} else 0.72
            collected = max(0, int(rng.poisson(base * drive_boost)))
            if collected > 0:
                rows.append(
                    {
                        "date": d.isoformat(),
                        "blood_group": bg,
                        "movement_type": "Collection",
                        "direction": "IN",
                        "units": collected,
                        "data_origin": "SYNTHETIC_DEMO",
                    }
                )
            # Occasional expiry write-off
            if rng.random() < 0.08:
                rows.append(
                    {
                        "date": d.isoformat(),
                        "blood_group": bg,
                        "movement_type": "Expired",
                        "direction": "OUT",
                        "units": int(rng.integers(1, 3)),
                        "data_origin": "SYNTHETIC_DEMO",
                    }
                )
    return pd.DataFrame(rows)


def generate_synthetic_campaigns(seed: int = DEFAULT_RANDOM_SEED) -> pd.DataFrame:
    """Generate synthetic historical and upcoming donation campaign records."""
    rng = np.random.default_rng(seed + 3)
    campaign_templates = [
        ("University Drive — North Campus", "2026-07-12", "All Groups", 260, 0.34),
        ("Community Center Summer Camp", "2026-08-08", "O+ / O-", 210, 0.29),
        ("Tech Park Annual Drive", "2026-09-18", "All Groups", 320, 0.38),
        ("Civic Hall Emergency Outreach", "2026-10-22", "O- / A-", 180, 0.31),
        ("Autumn College Blood Drive", "2026-11-15", "All Groups", 280, 0.36),
        ("Year-End Holiday Drive", "2026-12-10", "O+ / B+", 240, 0.25),
    ]
    rows: list[dict] = []
    for idx, (name, start_dt, focus, invited, base_rate) in enumerate(campaign_templates, start=1):
        rate = float(np.clip(base_rate + rng.normal(0, 0.02), 0.15, 0.55))
        attended = int(round(invited * rate))
        collected = int(round(attended * float(rng.uniform(0.84, 0.93))))
        rows.append(
            {
                "campaign_id": f"CMP-{idx:03d}",
                "campaign_name": name,
                "start_date": start_dt,
                "blood_group_focus": focus,
                "invited_count": invited,
                "attended_count": attended,
                "units_collected": collected,
                "response_rate": round(attended / invited, 4),
                "collection_yield": round(collected / max(attended, 1), 4),
                "data_origin": "SYNTHETIC_DEMO",
            }
        )
    return pd.DataFrame(rows)


def generate_and_save_all_synthetic(seed: int = DEFAULT_RANDOM_SEED) -> dict[str, pd.DataFrame]:
    """Generate and persist all synthetic demonstration CSVs into data/synthetic/."""
    SYNTHETIC_DATA_DIR.mkdir(parents=True, exist_ok=True)
    demand = generate_synthetic_demand(seed=seed)
    inventory = generate_synthetic_inventory(seed=seed)
    movements = generate_synthetic_movements(seed=seed)
    campaigns = generate_synthetic_campaigns(seed=seed)

    demand.to_csv(SYNTHETIC_DEMAND_PATH, index=False)
    inventory.to_csv(SYNTHETIC_INVENTORY_PATH, index=False)
    movements.to_csv(SYNTHETIC_MOVEMENTS_PATH, index=False)
    campaigns.to_csv(SYNTHETIC_CAMPAIGNS_PATH, index=False)

    return {
        "demand": demand,
        "inventory": inventory,
        "movements": movements,
        "campaigns": campaigns,
    }
