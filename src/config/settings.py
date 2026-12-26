"""Central configuration, constants, color palette, and safety disclaimers."""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
SAMPLE_DATA_DIR = DATA_DIR / "sample"
SYNTHETIC_DATA_DIR = DATA_DIR / "synthetic"
MODELS_DIR = PROJECT_ROOT / "models"
ASSETS_DIR = PROJECT_ROOT / "assets"

TRANSFUSION_DATA_PATH = SAMPLE_DATA_DIR / "transfusion.data"
SYNTHETIC_DEMAND_PATH = SYNTHETIC_DATA_DIR / "synthetic_demand.csv"
SYNTHETIC_INVENTORY_PATH = SYNTHETIC_DATA_DIR / "synthetic_inventory.csv"
SYNTHETIC_MOVEMENTS_PATH = SYNTHETIC_DATA_DIR / "synthetic_inventory_movements.csv"
SYNTHETIC_CAMPAIGNS_PATH = SYNTHETIC_DATA_DIR / "synthetic_campaigns.csv"

DEFAULT_DB_URL = os.getenv(
    "BLOODBRIDGE_DATABASE_URL",
    f"sqlite:///{(PROJECT_ROOT / 'bloodbridge.db').as_posix()}",
)
DEFAULT_RANDOM_SEED = int(os.getenv("BLOODBRIDGE_RANDOM_SEED", "42"))
DEFAULT_HORIZON_DAYS = int(os.getenv("BLOODBRIDGE_DEFAULT_HORIZON_DAYS", "14"))

BLOOD_GROUPS: list[str] = ["O+", "O-", "A+", "A-", "B+", "B-", "AB+", "AB-"]

# Relative distribution approximations used only for generating realistic synthetic demo data
SYNTHETIC_GROUP_SHARES: dict[str, float] = {
    "O+": 0.34,
    "O-": 0.07,
    "A+": 0.28,
    "A-": 0.06,
    "B+": 0.14,
    "B-": 0.03,
    "AB+": 0.06,
    "AB-": 0.02,
}

# User-configurable demonstration minimum stock thresholds (units) — NOT clinical standards
DEFAULT_MIN_THRESHOLDS: dict[str, int] = {
    "O+": 120,
    "O-": 45,
    "A+": 95,
    "A-": 35,
    "B+": 55,
    "B-": 20,
    "AB+": 28,
    "AB-": 14,
}

# Brand palette: dark navy, clean white, restrained clinical crimson
COLORS = {
    "navy": "#0B1F3A",
    "navy_mid": "#16335B",
    "navy_soft": "#244775",
    "crimson": "#C81E3A",
    "crimson_soft": "#FEE2E2",
    "teal": "#0F766E",
    "teal_soft": "#CCFBF1",
    "amber": "#B45309",
    "amber_soft": "#FEF3C7",
    "slate": "#475569",
    "slate_light": "#94A3B8",
    "bg": "#F5F7FB",
    "surface": "#FFFFFF",
    "border": "#E2E8F0",
    "text": "#0F172A",
    "critical": "#B91C1C",
    "warning": "#D97706",
    "healthy": "#0F766E",
}

RESPONSIBLE_AI_DISCLAIMER = (
    "Operational Analytics Notice: BloodBridge AI is an educational and operational "
    "decision-support demonstration platform. It does NOT assess medical eligibility "
    "for blood donation, recommend whether an individual should donate, determine blood "
    "compatibility, or make transfusion decisions. All clinical eligibility, testing, "
    "compatibility, storage, and release decisions must follow local regulations and "
    "qualified clinical protocols."
)

SYNTHETIC_DATA_NOTICE = (
    "Synthetic Demonstration Data: Hospital demand, blood inventory, stock movements, "
    "and campaign records are synthetically generated for demonstration only and do not "
    "represent any live hospital or blood bank."
)

REPO_URL = "https://github.com/Sidtyagi001/BloodBridge-AI"
ORIGINAL_REPO_URL = "https://github.com/Sidtyagi001/Predict_Blood_Donations"
