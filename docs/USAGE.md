# Usage Guide — BloodBridge AI

## Quick Start (Windows, macOS, Linux)

```bash
git clone https://github.com/Sidtyagi001/BloodBridge-AI.git
cd BloodBridge-AI
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

Install dependencies and launch:

```bash
pip install -r requirements.txt
streamlit run app.py
```

No API keys, cloud accounts, or paid services are required for local demonstration mode.

## Reproducible ML Pipeline (CLI)

To regenerate synthetic demo datasets, train/calibrate all donor models, evaluate chronological demand forecasting, and save metadata under `models/`:

```bash
python src/train_pipeline.py
```

## Running Tests

```bash
pytest -v
```

## Navigating the Platform

1. **Home (`app.py`)** — Branded entry hub and active dataset KPIs.
2. **Overview (`01_Overview.py`)** — Unified Supply Intelligence dashboard connecting all 3 engines.
3. **Donor Intelligence (`02_Donor_Intelligence.py`)** — RFM segments, cohorts, campaign history, donor scorer, explainability.
4. **Demand Forecasting (`03_Demand_Forecasting.py`)** — Multi-model chronological forecasting, intervals, surge detection.
5. **Inventory Intelligence (`04_Inventory_Intelligence.py`)** — Stock availability, persisted threshold editor, movements, expiry risk.
6. **Shortage Analysis (`05_Shortage_Analysis.py`)** — Blood-group gap matrix, days of supply, non-additive donor context.
7. **Scenario Lab (`06_Scenario_Lab.py`)** — What-if stress testing & SQLite scenario snapshots.
8. **Model Lab (`07_Model_Lab.py`)** — CV metrics, ROC curves, calibration curve, threshold explorer, SHAP/permutation importance.
9. **Data Centre (`08_Data_Centre.py`)** — Active provenance profiles, validated CSV uploads, data dictionary.
