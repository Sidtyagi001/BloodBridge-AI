# 🩸 BloodBridge AI

**AI-powered blood supply intelligence connecting donor engagement analytics, chronological demand forecasting, inventory expiry tracking, and what-if shortage simulation.**

[![Live Demo](https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-C81E3A?style=flat-square&logo=githubpages&logoColor=white)](https://sidtyagi001.github.io/BloodBridge-AI/)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-0B1F3A?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.36%2B-C81E3A?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.4%2B-0F766E?style=flat-square&logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![CI](https://github.com/Sidtyagi001/BloodBridge-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/Sidtyagi001/BloodBridge-AI/actions/workflows/ci.yml)
[![Tests](https://img.shields.io/badge/tests-15%20passed-0F766E?style=flat-square)](#tests)
[![License: Unlicensed](https://img.shields.io/badge/license-Unlicensed-64748B?style=flat-square)](#license)

**[▶ Launch Interactive Browser Demo](https://sidtyagi001.github.io/BloodBridge-AI/)** — zero install, no API keys, works on desktop and mobile.

> **Evolved from [`Predict_Blood_Donations`](https://github.com/Sidtyagi001/Predict_Blood_Donations)** into an end-to-end, three-engine healthcare operations analytics platform. The original notebook ([`Predict_Blood_Donations.ipynb`](Predict_Blood_Donations.ipynb)) is preserved untouched in the repository root.

---

## Screenshots

Live screenshots captured from running `streamlit run app.py` are stored under `assets/screenshots/`.

| Landing Hub | Unified Supply Overview |
| :---: | :---: |
| ![BloodBridge AI Home](assets/screenshots/home_dashboard.png) | ![BloodBridge AI Overview](assets/screenshots/overview_dashboard.png) |

| Demand Forecasting (Engine 2) | What-If Scenario Lab |
| :---: | :---: |
| ![BloodBridge AI Demand Forecasting](assets/screenshots/demand_forecasting.png) | ![BloodBridge AI Scenario Lab](assets/screenshots/scenario_lab.png) |

---

## What It Does

**BloodBridge AI** unifies three blood-supply operational pillars inside one **Streamlit** platform — plus a static interactive **[GitHub Pages demo](https://sidtyagi001.github.io/BloodBridge-AI/)** you can explore in your browser right away:

1. **Engine 1 — Donor Intelligence *(Real Public Benchmark)***  
   Uses the anonymized 748-row UCI Blood Transfusion Service Center dataset (`data/sample/transfusion.data`) for leakage-free feature engineering, behavioural RFM segmentation, engagement scoring (0–100), tenure cohort analysis, and calibrated return-propensity modelling (`Logistic Regression`, `Random Forest`, `Gradient Boosting`, `XGBoost`) with permutation and SHAP explainability.
2. **Engine 2 — Blood Demand Forecasting *(Synthetic Demo / CSV Upload)***  
   Runs expanding-window chronological cross-validation (never random shuffling) comparing `Naive Baseline`, `7-Day Moving Avg`, `Holt-Winters Exponential Smoothing`, and `Ridge Lag ML` using MAE, RMSE, and WAPE, with 80%/95% prediction intervals and z-score surge detection.
3. **Engine 3 — Blood Inventory Intelligence *(Synthetic Demo / CSV Upload)***  
   Monitors blood-group-wise usable stock, configurable minimum thresholds persisted in SQLite (or `localStorage` in the browser demo), daily IN/OUT stock movements, reorder indicators, and shelf-life expiry-risk buckets.

A **Shared Supply Intelligence Layer** joins all three engines into a shortage-risk matrix and interactive **What-If Scenario Lab** — while strictly keeping donor engagement estimates separate from confirmed physical inventory.

---

## Who It Helps

- **Blood-bank & healthcare operations analysts** looking for an open blueprint connecting donor behaviour, demand forecasting, and expiry-aware stock monitoring.
- **Data science & ML learners** studying chronological backtesting, Platt calibration, Brier scores, threshold trade-offs, and collinearity removal (`monetary = 250 × frequency`).
- **Planners & students** stress-testing hypothetical surges, delayed shipments, and holiday participation drops without touching real hospital systems.

---

## Key Features

- **Strict Data Provenance:** Clearly labels the real UCI donor benchmark vs. synthetic hospital demand, inventory, movements, and campaign CSVs.
- **Zero-Config Local App:** Works out of the box with SQLite and deterministic synthetic data (`seed=42`) — no API keys required.
- **Realtime Data Feed (CSV / JSON):** Configure live HTTP/HTTPS data feeds directly in the Data Centre (both Streamlit and browser demo) with strict schema validation, provenance tagging (`REALTIME_FEED`), auto-refresh polling in the web demo, and optional in-memory Bearer token auth in the local app.
- **Browser Demo with CSV Upload:** Explore all 7 modules in `demo/`, switch dark/light mode, edit stock thresholds, tune the holdout classification threshold, run What-If scenarios, connect live CORS-enabled feeds, or upload your own validated CSVs client-side.
- **Schema Validation & Edge-Case Handling:** Rejects empty files, missing columns, and non-binary targets; clips negative demand/inventory; warns on invalid dates or unexpected blood groups.
- **PostgreSQL-Ready Persistence:** Swap SQLite for PostgreSQL via `BLOODBRIDGE_DATABASE_URL`.

---

## Quick Start

Requires **Python 3.11+**. No API keys or paid services are needed.

```bash
git clone https://github.com/Sidtyagi001/BloodBridge-AI.git
cd BloodBridge-AI
pip install -r requirements.txt
streamlit run app.py
```

Using a virtual environment:

- **Windows (PowerShell):**
  ```powershell
  python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt; streamlit run app.py
  ```
- **macOS / Linux:**
  ```bash
  python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && streamlit run app.py
  ```

---

## Usage Examples

### 1. Run the reproducible training & evaluation pipeline
Regenerates the deterministic synthetic demo CSVs (`seed=42`), trains and calibrates Engine 1, evaluates Engine 2 via chronological CV, and prints inventory status:

```bash
python src/train_pipeline.py
```

### 2. Regenerate the static browser demo data bundle
Re-exports `demo/data/demo_bundle.json` directly from the live Python pipelines:

```bash
python scripts/export_demo_data.py
```

### 3. Preview the browser demo locally
```bash
python -m http.server 8000 --directory demo
# Open http://localhost:8000
```

### 4. Use PostgreSQL instead of SQLite
Copy `.env.example` or set the environment variable before launching Streamlit:

```bash
export BLOODBRIDGE_DATABASE_URL="postgresql://user:pass@host:5432/bloodbridge"
streamlit run app.py
```

---

## How It Works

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

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/MODEL_CARD.md](docs/MODEL_CARD.md) for full details.

### Verified Model Performance

Reproduced directly by running `python src/train_pipeline.py`:

#### Engine 1 — Donor Return-Propensity (Real UCI `transfusion.data`, 748 rows)

| Model | CV ROC-AUC | CV PR-AUC | Test ROC-AUC | Test PR-AUC | Test F1 | Test Brier |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Logistic Regression** *(Selected)* | **0.7490** | **0.5023** | **0.7786** | **0.5202** | 0.4179 | **0.1452** |
| Random Forest (`balanced_subsample`) | 0.7229 | 0.4784 | 0.7665 | 0.5176 | **0.5421** | 0.1888 |
| XGBoost | 0.7105 | 0.4575 | 0.7362 | 0.5198 | 0.4267 | 0.1579 |
| Gradient Boosting | 0.7027 | 0.4462 | 0.7154 | 0.4210 | 0.4500 | 0.1691 |

- **Calibration (Platt sigmoid scaling on Logistic Regression):** Raw Brier `0.1452`, Calibrated Brier `0.1457`.
- **Top permutation importance features:** `log_frequency` (`0.1578`), `time` (`0.0859`), `recency` (`0.0756`).

#### Engine 2 — Demand Forecasting (Synthetic Demo, 3-Fold Chronological Expanding CV)

| Model | MAE | RMSE | WAPE (%) |
| :--- | :---: | :---: | :---: |
| **Exponential Smoothing** *(Selected)* | **6.07** | **7.56** | **11.71%** |
| Ridge Lag ML | 7.01 | 8.80 | 13.51% |
| 7-Day Moving Avg | 8.47 | 10.61 | 16.33% |
| Naive Baseline | 13.10 | 17.57 | 25.25% |

> **Transparency:** Demand forecasting metrics reflect smooth seasonal synthetic demonstration data, not real hospital records.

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
├── .github/workflows/
│   ├── ci.yml                    # Automated pytest CI
│   └── pages.yml                 # GitHub Pages deployment for demo/
├── demo/                         # Static interactive GitHub Pages demo
│   ├── index.html
│   ├── styles.css
│   ├── engine.js                 # JS ports of analytics, simulator & validators
│   ├── app.js                    # Interactive UI & SVG charts
│   ├── data/demo_bundle.json     # Real datasets + precomputed Python ML outputs
│   └── assets/                   # Copied logo & screenshots (relative paths)
├── scripts/
│   └── export_demo_data.py       # Rebuilds demo/data/demo_bundle.json
├── pages/                        # 8-page Streamlit application
├── src/                          # Core config, data, features, models, simulation & UI
├── data/
│   ├── sample/transfusion.data   # Real UCI benchmark (748 rows)
│   └── synthetic/                # Clearly-labelled synthetic demo CSVs
├── models/                       # Committed metadata JSON (run pipeline for .joblib)
├── tests/                        # Unit & edge-case tests
├── docs/                         # Audit, architecture, dictionary, model card, privacy, limits, SEO
├── assets/                       # Vector logo & app screenshots
└── llms.txt                      # AI-assistant project summary
```

---

## Tests

Run the automated suite:

```bash
pytest
```

Covers 15 tests across:
- Real UCI donor benchmark loading & schema validation (`tests/test_data_validation.py`).
- Empty CSV, missing columns, invalid dates, non-binary targets, negative inventory, and unexpected blood group edge cases.
- Realtime HTTP/HTTPS CSV/JSON feed URL checks, JSON shape parsing, and validation guards (`tests/test_realtime_feed.py`).
- Donor feature engineering (collinearity drop), RFM segmentation, model training, calibration, and insufficient-sample guards (`tests/test_models_and_engines.py`).
- Demand forecasting, chronological CV, WAPE, surge detection, inventory expiry buckets, movements, integrated supply plan, and What-If scenario simulation.

---

## Limitations & Responsible AI

BloodBridge AI is an **operational analytics and educational demonstration platform**, **not** a medical decision system.

- Does **not** predict medical eligibility for blood donation.
- Does **not** recommend whether an individual should donate.
- Does **not** determine clinical blood compatibility or transfusion suitability.
- Contains **zero** personally identifiable donor or patient data.
- Keeps predicted donor engagement context strictly separate from confirmed physical inventory.
- The static browser demo uses precomputed outputs for heavy Python models (`XGBoost`, `Random Forest`, `Gradient Boosting`, `SHAP`, `Holt-Winters`) and `localStorage` instead of SQLite/PostgreSQL.

See [docs/DATA_PRIVACY.md](docs/DATA_PRIVACY.md) and [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

---

## FAQ

**Is this connected to real hospitals?**  
No. Donor analytics uses the anonymized public UCI benchmark (Taiwan, 2007). Demand, inventory, stock movements, and campaigns use clearly-labelled synthetic demonstration CSVs — or your own uploaded CSVs via the Data Centre.

**What works in the GitHub Pages demo vs. locally?**  
RFM segmentation, cohorts, shortage risk, inventory thresholds (`localStorage`), expiry buckets, What-If scenario simulation, classification threshold tuning, and CSV validation run live in the browser. Live model retraining (`XGBoost`/`SHAP`/`Holt-Winters`), SQLAlchemy DB persistence, `.joblib` saving, and `pytest` require the local Python app.

**Can I swap in PostgreSQL?**  
Yes. Set `BLOODBRIDGE_DATABASE_URL=postgresql://user:pass@host:5432/bloodbridge` (see `.env.example`). SQLite is the zero-config default.

**What happened to the original notebook?**  
`Predict_Blood_Donations.ipynb` is preserved byte-for-byte in the repository root and audited in [docs/REPOSITORY_AUDIT.md](docs/REPOSITORY_AUDIT.md).

---

## License

No open-source license has been selected yet by the repository owner (matching the original `Predict_Blood_Donations` repository, which had no `LICENSE` file). All rights remain reserved until the owner chooses a license.

## Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), and [SECURITY.md](SECURITY.md).
