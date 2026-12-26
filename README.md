# 🩸 BloodBridge AI

**AI-Powered Blood Supply Intelligence, Demand Forecasting & Donor Engagement**

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-0B1F3A?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.36%2B-C81E3A?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.4%2B-0F766E?style=flat-square&logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![CI](https://github.com/Sidtyagi001/BloodBridge-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/Sidtyagi001/BloodBridge-AI/actions/workflows/ci.yml)
[![Tests](https://img.shields.io/badge/tests-11%20passed-0F766E?style=flat-square)](#testing--quality-assurance)
[![License: Unlicensed](https://img.shields.io/badge/license-Unlicensed-64748B?style=flat-square)](#license)

> **Transformed from [`Predict_Blood_Donations`](https://github.com/Sidtyagi001/Predict_Blood_Donations)** into an end-to-end, three-engine healthcare operations analytics platform. The original notebook ([`Predict_Blood_Donations.ipynb`](Predict_Blood_Donations.ipynb)) and full git history are preserved untouched.

---

## Overview

**BloodBridge AI** connects three operational analytics pillars inside one unified **Streamlit** platform:

1. **Engine 1 — Donor Intelligence *(Real Public Benchmark)***  
   Uses the genuine 748-row UCI Blood Transfusion Service Center dataset (`data/sample/transfusion.data`) to perform behavioural RFM segmentation, engagement scoring, tenure cohort analysis, and calibrated return-propensity modelling (`Logistic Regression`, `Random Forest`, `Gradient Boosting`, `XGBoost`) with permutation and SHAP explainability.
2. **Engine 2 — Blood Demand Forecasting *(Synthetic Demo / CSV Upload)***  
   Chronological time-series forecasting with expanding-window backtesting (no random shuffling), comparing `Naive Baseline`, `7-Day Moving Average`, `Holt-Winters Exponential Smoothing`, and `Ridge Lag ML` using MAE, RMSE, and WAPE, with 80%/95% prediction intervals and surge detection.
3. **Engine 3 — Blood Inventory Intelligence *(Synthetic Demo / CSV Upload)***  
   Blood-group-wise stock availability, SQLite-persisted configurable minimum thresholds, incoming/outgoing stock movement tracking, reorder indicators, and shelf-life expiry-risk buckets.

A **Shared Supply Intelligence Layer** connects all three engines into a unified dashboard, shortage-risk matrix, and interactive **What-If Scenario Lab** — while explicitly keeping donor engagement estimates separate from confirmed physical inventory.

---

## Architecture

```mermaid
flowchart LR
    subgraph Data["Data Layer (Strict Provenance)"]
        R1["Real UCI Benchmark\ntransfusion.data (748 rows)"]
        S1["Synthetic Demo CSVs\ndemand · inventory · movements · campaigns"]
        U1["Validated CSV Uploads"]
        DB[("SQLAlchemy\nSQLite / PostgreSQL-ready")]
    end

    subgraph Engines["Three Intelligence Engines"]
        E1["Engine 1: Donor Intelligence\nRFM · Calibration · SHAP"]
        E2["Engine 2: Demand Forecasting\nChronological CV · Intervals"]
        E3["Engine 3: Inventory Intelligence\nThresholds · Expiry Risk"]
    end

    subgraph Shared["Shared Decision Support"]
        SI["Unified Supply Plan\n& Shortage Risk"]
        SIM["What-If Scenario Lab"]
    end

    R1 --> E1
    S1 --> E2
    S1 --> E3
    U1 --> E1 & E2 & E3
    DB <--> E3 & SIM
    E1 & E2 & E3 --> SI --> SIM
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for full module details.

---

## Application Screenshots

Live screenshots captured from running `streamlit run app.py` are stored under `assets/screenshots/`.

| Landing Hub | Unified Supply Overview |
| :---: | :---: |
| ![BloodBridge AI Home](assets/screenshots/home_dashboard.png) | ![BloodBridge AI Overview](assets/screenshots/overview_dashboard.png) |

| Demand Forecasting (Engine 2) | What-If Scenario Lab |
| :---: | :---: |
| ![BloodBridge AI Demand Forecasting](assets/screenshots/demand_forecasting.png) | ![BloodBridge AI Scenario Lab](assets/screenshots/scenario_lab.png) |

---

## Verified Model Performance

All metrics below are directly reproduced by running `python src/train_pipeline.py` (see [docs/MODEL_CARD.md](docs/MODEL_CARD.md)):

### Engine 1 — Donor Return-Propensity (Real UCI `transfusion.data`, 748 rows)

| Model | CV ROC-AUC | CV PR-AUC | Test ROC-AUC | Test PR-AUC | Test F1 | Test Brier |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Logistic Regression** *(Selected)* | **0.7490** | **0.5023** | **0.7786** | **0.5202** | 0.4179 | **0.1452** |
| Random Forest (`balanced_subsample`) | 0.7229 | 0.4784 | 0.7665 | 0.5176 | **0.5421** | 0.1888 |
| XGBoost | 0.7105 | 0.4575 | 0.7362 | 0.5198 | 0.4267 | 0.1579 |
| Gradient Boosting | 0.7027 | 0.4462 | 0.7154 | 0.4210 | 0.4500 | 0.1691 |

- Calibration (Platt sigmoid scaling on selected Logistic Regression): Raw Brier `0.1452`, Calibrated Brier `0.1457`.
- Top permutation importance features: `log_frequency` (`0.1578`), `time` (`0.0859`), `recency` (`0.0756`).

### Engine 2 — Demand Forecasting (Synthetic Demo, 3-Fold Chronological Expanding CV)

| Model | MAE | RMSE | WAPE (%) |
| :--- | :---: | :---: | :---: |
| **Exponential Smoothing** *(Selected)* | **6.07** | **7.56** | **11.71%** |
| Ridge Lag ML | 7.01 | 8.80 | 13.51% |
| 7-Day Moving Avg | 8.47 | 10.61 | 16.33% |
| Naive Baseline | 13.10 | 17.57 | 25.25% |

> **Transparency:** Demand forecasting metrics reflect smooth seasonal synthetic demonstration data, not real hospital records.

---

## Quick Start

No API keys or paid services are required for local demonstration mode.

```bash
git clone https://github.com/Sidtyagi001/BloodBridge-AI.git
cd BloodBridge-AI
pip install -r requirements.txt
streamlit run app.py
```

For clean isolation, use a Python 3.11+ virtual environment:

- **Windows (PowerShell):** `python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt; streamlit run app.py`
- **macOS / Linux:** `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && streamlit run app.py`

### Useful Commands

```bash
python src/train_pipeline.py   # Regenerate synthetic demo CSVs & train/evaluate models
pytest                         # Run the automated unit test suite
```

---

## Project Structure

```text
BloodBridge-AI/
├── app.py                        # Branded Streamlit landing hub
├── Predict_Blood_Donations.ipynb # Original 2021 notebook (preserved untouched)
├── pyproject.toml                # Project & pytest configuration
├── requirements.txt              # Python dependencies
├── .env.example                  # Optional database/config env variables
├── .streamlit/config.toml        # Navy / white / crimson theme
├── .github/workflows/ci.yml      # GitHub Actions automated testing
├── pages/
│   ├── 01_Overview.py
│   ├── 02_Donor_Intelligence.py
│   ├── 03_Demand_Forecasting.py
│   ├── 04_Inventory_Intelligence.py
│   ├── 05_Shortage_Analysis.py
│   ├── 06_Scenario_Lab.py
│   ├── 07_Model_Lab.py
│   └── 08_Data_Centre.py
├── src/
│   ├── config/settings.py
│   ├── data/                     # database.py, loader.py, schemas.py, synthetic_generator.py
│   ├── features/donor_features.py
│   ├── models/                   # donor_model.py, demand_model.py, inventory_engine.py
│   ├── analytics/supply_intelligence.py
│   ├── simulation/scenario_simulator.py
│   ├── visualization/            # charts.py, ui_components.py
│   ├── utils/formatting.py
│   └── train_pipeline.py
├── data/
│   ├── sample/transfusion.data   # Real UCI benchmark (748 rows)
│   └── synthetic/                # Clearly-labelled synthetic demo CSVs
├── tests/                        # Unit & edge-case tests
├── docs/                         # Audit, architecture, dictionary, model card, privacy, limits, SEO
├── assets/logo/                  # Vector logo
└── llms.txt                      # AI-assistant project summary
```

---

## Testing & Quality Assurance

Run `pytest` to verify:
- Real UCI donor benchmark loading & schema validation.
- Empty CSV, missing columns, invalid dates, non-binary targets, negative inventory, and unexpected blood group edge cases.
- Donor feature engineering (collinearity drop), RFM segmentation, model training, calibration, insufficient-sample guards.
- Demand forecasting, chronological CV, WAPE, and surge detection.
- Inventory summary, expiry buckets, stock movements, integrated supply plan, and What-If scenario simulation.

---

## Responsible AI, Safety & Privacy

BloodBridge AI is an **operational analytics and educational demonstration platform**, **not** a medical decision system.

- Does **not** predict medical eligibility for blood donation.
- Does **not** recommend whether an individual should donate.
- Does **not** determine clinical blood compatibility or transfusion suitability.
- Contains **zero** personally identifiable donor or patient data.
- Keeps predicted donor engagement context strictly separate from confirmed physical inventory.

All clinical decisions must follow local regulations and qualified medical protocols. See [docs/DATA_PRIVACY.md](docs/DATA_PRIVACY.md) and [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

---

## FAQ

**Is this connected to real hospitals?**  
No. Donor analytics uses the anonymized public UCI benchmark (Taiwan, 2007). Demand, inventory, stock movements, and campaigns use clearly-labelled synthetic demonstration CSVs — or your own uploaded CSVs via the Data Centre.

**Can I swap in PostgreSQL?**  
Yes. Set `BLOODBRIDGE_DATABASE_URL=postgresql://user:pass@host:5432/bloodbridge` (see `.env.example`). SQLite is the zero-config default.

**What happened to the original notebook?**  
`Predict_Blood_Donations.ipynb` is preserved byte-for-byte in the repository root and audited in [docs/REPOSITORY_AUDIT.md](docs/REPOSITORY_AUDIT.md).

---

## License

No open-source license has been selected yet by the repository owner (matching the original `Predict_Blood_Donations` repository, which had no `LICENSE` file). All rights remain reserved until the owner chooses a license.

## Roadmap

- Longitudinal donor timestamp & real hospital EHR/LIS connector adapters.
- Multi-site regional blood bank redistribution optimization.
- Role-based authentication & audit logging for production deployments.
- Probabilistic demand forecasting (Prophet / quantile gradient boosting) on real multi-year demand histories.

## Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), and [SECURITY.md](SECURITY.md).
