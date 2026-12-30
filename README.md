<div align="center">

<img src="assets/logo/bloodbridge_logo.svg" alt="BloodBridge AI Logo" width="76" height="76" />

# BloodBridge AI

**Blood Supply Intelligence, Demand Forecasting, Inventory Analytics & Realtime Data Feeds**

<p>
  <img src="assets/banner/bloodbridge_banner.svg" alt="BloodBridge AI — Donor Intelligence, Demand Forecasting, and Inventory & Realtime Analytics" width="100%" />
</p>

<p>
  <a href="https://sidtyagi001.github.io/BloodBridge-AI/"><img src="https://img.shields.io/badge/LIVE%20DEMO-Launch%20Interactive%20App-C81E3A?style=for-the-badge&logo=githubpages&logoColor=white" alt="Launch Live Demo" /></a>
  <a href="#-quick-start"><img src="https://img.shields.io/badge/QUICK%20START-Run%20Locally-0B1F3A?style=for-the-badge&logo=streamlit&logoColor=white" alt="Run Locally" /></a>
  <a href="docs/MODEL_CARD.md"><img src="https://img.shields.io/badge/MODEL%20CARD-Verified%20Metrics-0F766E?style=for-the-badge" alt="Model Card" /></a>
</p>

<p>
  <a href="https://github.com/Sidtyagi001/BloodBridge-AI/actions/workflows/ci.yml"><img src="https://github.com/Sidtyagi001/BloodBridge-AI/actions/workflows/ci.yml/badge.svg" alt="CI Status" /></a>
  <a href="https://github.com/Sidtyagi001/BloodBridge-AI/actions/workflows/pages.yml"><img src="https://github.com/Sidtyagi001/BloodBridge-AI/actions/workflows/pages.yml/badge.svg" alt="Pages Deploy" /></a>
  <a href="#-tests"><img src="https://img.shields.io/badge/tests-15%20passed-0F766E?style=flat-square" alt="Tests: 15 passed" /></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.11%2B-0B1F3A?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+" /></a>
  <a href="https://streamlit.io/"><img src="https://img.shields.io/badge/Streamlit-1.36%2B-C81E3A?style=flat-square&logo=streamlit&logoColor=white" alt="Streamlit 1.36+" /></a>
  <a href="https://scikit-learn.org/"><img src="https://img.shields.io/badge/scikit--learn-1.4%2B-F7931E?style=flat-square&logo=scikit-learn&logoColor=white" alt="scikit-learn 1.4+" /></a>
  <a href="#-license"><img src="https://img.shields.io/badge/license-Unlicensed-64748B?style=flat-square" alt="License: Unlicensed" /></a>
</p>

<p>
  <a href="#-at-a-glance">At a Glance</a> ·
  <a href="#-screenshots">Screenshots</a> ·
  <a href="#-architecture">Architecture</a> ·
  <a href="#-verified-model-performance">Benchmarks</a> ·
  <a href="#-realtime-data-feeds">Realtime Feeds</a> ·
  <a href="#-web-demo-vs-local-app">Web vs Local</a> ·
  <a href="#-faq">FAQ</a>
</p>

</div>

---

> **Evolved from [`Predict_Blood_Donations`](https://github.com/Sidtyagi001/Predict_Blood_Donations)** into an end-to-end, three-engine healthcare operations analytics platform with a live browser demo and realtime CSV/JSON feed support. The original notebook ([`Predict_Blood_Donations.ipynb`](Predict_Blood_Donations.ipynb)) is preserved untouched in the repository root.

---

## ✨ At a Glance

| Pillar | What It Delivers | Data Source | Runtime |
| :--- | :--- | :--- | :--- |
| **🧬 Engine 1: Donor Intelligence** | Leakage-free RFM segmentation, 0–100 engagement score, tenure/recency cohorts, calibrated return-propensity ML (`Logistic Regression`, `Random Forest`, `Gradient Boosting`, `XGBoost`), permutation & SHAP explainability | **Real UCI benchmark** (`748` rows) | Live Python + Interactive Browser Demo |
| **📈 Engine 2: Demand Forecasting** | Expanding-window chronological CV (no shuffling), `Naive Baseline`, `7-Day Moving Avg`, `Holt-Winters Exponential Smoothing`, `Ridge Lag ML`, 80%/95% prediction intervals & z-score surge detection | **Synthetic demo** (`2,920` rows) or upload/feed | Live Python + Precomputed & Live MA7 Demo |
| **📦 Engine 3: Inventory Intelligence** | Blood-group usable stock, editable minimum thresholds, daily `IN`/`OUT` movement summaries, reorder flags & shelf-life expiry buckets (`Expired`, `0–3d`, `4–7d`, `8–14d`, `15+d`) | **Synthetic demo** (`27` batches, `1,394` movements) or upload/feed | Live Python + Live Browser Demo |
| **🧪 What-If Scenario Lab** | Stress-test global/seasonal/group surges (e.g. `O-` +30%), stock loss, delayed shipments, participation drops & campaign postponements with conservative gap vs. hypothetical inflow | Built on live inventory + demand plan | Live Python + Live Browser Demo |
| **📡 Realtime Data Feeds** | Connect live HTTP/HTTPS CSV or JSON endpoints directly from the Data Centre with schema validation, provenance tagging (`REALTIME_FEED`), auto-refresh in the browser, & optional in-memory Bearer token in Streamlit | Your public or private endpoint | Live Python + Live CORS-enabled Web Demo |

---

## 📸 Screenshots

Captured directly from running the full 8-page local Streamlit application (`streamlit run app.py`):

| 🏠 Landing Hub | 📊 Unified Supply Overview |
| :---: | :---: |
| ![BloodBridge AI Home](assets/screenshots/home_dashboard.png) | ![BloodBridge AI Overview](assets/screenshots/overview_dashboard.png) |
| Top-level KPIs, provenance badges & quick launch | Integrated inventory, demand & shortage-risk matrix |

| 📈 Demand Forecasting (Engine 2) | 🧪 What-If Scenario Lab |
| :---: | :---: |
| ![BloodBridge AI Demand Forecasting](assets/screenshots/demand_forecasting.png) | ![BloodBridge AI Scenario Lab](assets/screenshots/scenario_lab.png) |
| Chronological CV, surge flags & 80%/95% intervals | Stress-test surges, delays & campaign disruptions |

---

## 🎯 Who It Helps

<table>
  <tr>
    <td width="33%" valign="top">
      <h3>🏥 Operations Analysts</h3>
      <p>Track blood-group days-of-supply buffers, near-expiry batches (&le; 7 days), and reorder thresholds across one unified matrix.</p>
    </td>
    <td width="33%" valign="top">
      <h3>📐 Supply Planners</h3>
      <p>Run conservative stress-tests for holiday donor drops, delayed shipments, or targeted <code>O-</code> surges before finalizing drive schedules.</p>
    </td>
    <td width="33%" valign="top">
      <h3>🎓 Data Scientists &amp; Students</h3>
      <p>Explore chronological forecasting CV, Platt calibration, Brier scores, threshold tuning, and exact-collinearity removal on real code.</p>
    </td>
  </tr>
</table>

---

## 🏗 Architecture

```mermaid
flowchart LR
    subgraph Data["Data Layer · Strict Provenance"]
        R1["Real UCI Benchmark<br/>transfusion.data (748 rows)"]
        S1["Synthetic Demo CSVs<br/>demand · inventory · movements · campaigns"]
        RT["Realtime Feeds<br/>HTTP/HTTPS CSV & JSON"]
        U1["Validated CSV Uploads"]
        DB[("SQLAlchemy<br/>SQLite / PostgreSQL")]
    end

    subgraph Engines["Three Intelligence Engines"]
        E1["Engine 1: Donor Intelligence<br/>RFM · Calibration · SHAP"]
        E2["Engine 2: Demand Forecasting<br/>Chronological CV · Intervals"]
        E3["Engine 3: Inventory Intelligence<br/>Thresholds · Expiry Risk"]
    end

    subgraph Shared["Decision Support"]
        SI["Unified Supply Plan<br/>& Shortage-Risk Matrix"]
        SIM["What-If Scenario Lab"]
    end

    R1 --> E1
    S1 --> E2 & E3
    RT & U1 --> E1 & E2 & E3
    DB <--> E3 & SIM
    E1 & E2 & E3 --> SI --> SIM
```

> **Strict Separation Guarantee:** Predicted donor return propensity reflects *historical behavioural likelihood* only — it is **never** added to confirmed usable physical inventory.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) for full details.

---

## 📊 Verified Model Performance

Every metric below is reproduced directly by `python src/train_pipeline.py` and matched in `demo/data/demo_bundle.json` (see [docs/MODEL_CARD.md](docs/MODEL_CARD.md)):

### Engine 1 — Donor Return-Propensity (Real UCI `transfusion.data`, 748 rows)

| Model | CV ROC-AUC | CV PR-AUC | Test ROC-AUC | Test PR-AUC | Test F1 | Test Brier |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **🥇 Logistic Regression** *(Selected)* | **0.7490** | **0.5023** | **0.7786** | **0.5202** | 0.4179 | **0.1452** |
| Random Forest (`balanced_subsample`) | 0.7229 | 0.4784 | 0.7665 | 0.5176 | **0.5421** | 0.1888 |
| XGBoost | 0.7105 | 0.4575 | 0.7362 | 0.5198 | 0.4267 | 0.1579 |
| Gradient Boosting | 0.7027 | 0.4462 | 0.7154 | 0.4210 | 0.4500 | 0.1691 |

- **Platt Calibration (Logistic Regression):** Raw Brier `0.1452` &rarr; Calibrated Brier `0.1457`
- **Top Permutation Importance:** `log_frequency` (`0.1578`), `time` (`0.0859`), `recency` (`0.0756`)

### Engine 2 — Demand Forecasting (Synthetic Demo, 3-Fold Chronological Expanding CV)

| Model | MAE | RMSE | WAPE (%) |
| :--- | :---: | :---: | :---: |
| **🥇 Exponential Smoothing** *(Selected)* | **6.07** | **7.56** | **11.71%** |
| Ridge Lag ML | 7.01 | 8.80 | 13.51% |
| 7-Day Moving Avg | 8.47 | 10.61 | 16.33% |
| Naive Baseline | 13.10 | 17.57 | 25.25% |

> **Transparency Note:** Demand forecasting metrics reflect smooth seasonal synthetic demonstration data, not real hospital trauma records.

---

## 🗂 Dataset Provenance

| File | Rows | Origin | Schema Highlights |
| :--- | :---: | :--- | :--- |
| `data/sample/transfusion.data` | **748** | **Real public benchmark** (UCI, Taiwan 2007) | `Recency`, `Frequency`, `Monetary`, `Time`, `target` |
| `data/synthetic/synthetic_demand.csv` | **2,920** | Synthetic demo (`seed=42`) | `date`, `blood_group`, `units_demanded`, `data_origin` |
| `data/synthetic/synthetic_inventory.csv` | **27** | Synthetic demo (`seed=42`) | `batch_id`, `blood_group`, `component`, `units_available`, `collection_date`, `expiry_date` |
| `data/synthetic/synthetic_inventory_movements.csv` | **1,394** | Synthetic demo (`seed=42`) | `date`, `blood_group`, `movement_type`, `direction`, `units` |
| `data/synthetic/synthetic_campaigns.csv` | **6** | Synthetic demo (`seed=42`) | `campaign_id`, `campaign_name`, `invited_count`, `attended_count`, `units_collected` |

---

## 📡 Realtime Data Feeds

Users can connect live **CSV or JSON** HTTP/HTTPS endpoints directly inside the **Data Centre** in both apps:

- **In the Streamlit app (`pages/08_Data_Centre.py`):** Open the **Realtime Data Feed** tab, pick `Donor History`, `Blood Demand`, or `Blood Inventory`, enter your endpoint URL, optionally pass an **in-memory-only Bearer token** (never saved to disk), validate the payload, and activate it across all 8 pages with `REALTIME_FEED` provenance.
- **In the browser demo (`demo/`):** Open **Data Centre → Realtime Data Feed**, enter any public **CORS-enabled** CSV or JSON URL, pick an auto-refresh interval (`Off`, `15s`, `30s`, `60s`, `5 min`), and watch all dashboards update automatically. Non-secret feed settings are stored locally in `localStorage`.

> Accepted JSON shapes: a top-level array of row objects `[ { ... }, ... ]` or an object wrapping the array under `data`, `records`, `rows`, `items`, or `results`.

---

## 🌐 Web Demo vs. Local App

| Capability | [GitHub Pages Demo](https://sidtyagi001.github.io/BloodBridge-AI/) | Local App (`streamlit run app.py`) |
| :--- | :---: | :---: |
| Donor RFM Segmentation & Cohorts | ✅ Live in browser | ✅ Live in Python |
| Shortage Matrix & What-If Scenario Lab | ✅ Live in browser | ✅ Live in Python |
| Inventory Expiry Buckets & Editable Thresholds | ✅ Live (`localStorage`) | ✅ Live (SQLite / PostgreSQL) |
| CSV Upload & Schema Validation | ✅ Client-side only | ✅ Full Python validation |
| Realtime CSV/JSON Data Feeds | ✅ Public CORS-enabled + auto-refresh | ✅ Public or Bearer-authenticated |
| Classification Threshold Explorer | ✅ Live on real holdout probs | ✅ Live in Python |
| Demand Forecasting (`Holt-Winters`, `Ridge`) | ⚠️ Precomputed + live MA7 | ✅ Live training |
| Train `XGBoost` / `Random Forest` / `SHAP` | 🔒 Local version only | ✅ Included |
| Model Run Logging & `.joblib` Artifacts | 🔒 Local version only | ✅ Included |
| Synthetic Data Regeneration & `pytest` | 🔒 Local version only | ✅ CLI pipeline |

---

## 🚀 Quick Start

Requires **Python 3.11+**. No API keys or paid services are needed.

```bash
git clone https://github.com/Sidtyagi001/BloodBridge-AI.git
cd BloodBridge-AI
pip install -r requirements.txt
streamlit run app.py
```

<details>
<summary><b>Virtual environment commands (Windows / macOS / Linux)</b></summary>

```powershell
# Windows (PowerShell)
python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt; streamlit run app.py
```

```bash
# macOS / Linux
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && streamlit run app.py
```
</details>

### Common Commands

```bash
python src/train_pipeline.py          # Regenerate synthetic CSVs, train models & print metrics
python scripts/export_demo_data.py    # Rebuild demo/data/demo_bundle.json from live Python pipelines
python -m http.server 8000 --directory demo   # Preview the GitHub Pages demo locally
pytest -v --tb=short                  # Run all 15 unit tests
```

### Optional PostgreSQL Persistence

Set `BLOODBRIDGE_DATABASE_URL` before running Streamlit (see `.env.example`):

```bash
export BLOODBRIDGE_DATABASE_URL="postgresql://user:pass@host:5432/bloodbridge"
streamlit run app.py
```

---

## 📁 Project Structure

```text
BloodBridge-AI/
├── app.py                        # Branded Streamlit landing hub
├── Predict_Blood_Donations.ipynb # Original notebook (preserved untouched)
├── pyproject.toml                # Project metadata & pytest config
├── requirements.txt              # Python dependencies
├── .env.example                  # Optional DB & seed env variables
├── .streamlit/config.toml        # Navy / white / crimson UI theme
├── .github/workflows/
│   ├── ci.yml                    # Automated pytest CI
│   └── pages.yml                 # Automated GitHub Pages deploy for demo/
├── demo/                         # Static interactive showcase (GitHub Pages)
│   ├── index.html                # Single-page responsive app (to 360px)
│   ├── styles.css                # Light & dark theme design system
│   ├── engine.js                 # JS ports of analytics, simulator & validators
│   ├── app.js                    # Interactive tabs, SVG charts & realtime polling
│   ├── data/demo_bundle.json     # Real UCI + synthetic data & precomputed ML outputs
│   └── assets/                   # Relative logo & screenshots
├── scripts/
│   └── export_demo_data.py       # Rebuilds demo/data/demo_bundle.json
├── pages/                        # 8-page Streamlit application
│   ├── 01_Overview.py
│   ├── 02_Donor_Intelligence.py
│   ├── 03_Demand_Forecasting.py
│   ├── 04_Inventory_Intelligence.py
│   ├── 05_Shortage_Analysis.py
│   ├── 06_Scenario_Lab.py
│   ├── 07_Model_Lab.py
│   └── 08_Data_Centre.py         # Profiles, Realtime Feeds, CSV Upload & Dictionary
├── src/
│   ├── config/settings.py
│   ├── data/                     # database.py, loader.py, realtime_feed.py, schemas.py, synthetic_generator.py
│   ├── features/donor_features.py
│   ├── models/                   # donor_model.py, demand_model.py, inventory_engine.py
│   ├── analytics/supply_intelligence.py
│   ├── simulation/scenario_simulator.py
│   ├── visualization/            # charts.py, ui_components.py
│   ├── utils/formatting.py
│   └── train_pipeline.py
├── data/                         # sample/transfusion.data & synthetic/*.csv
├── models/                       # donor_model_metadata.json
├── tests/                        # 15 unit & edge-case tests across 3 files
├── docs/                         # Architecture, model card, dictionary, privacy, limits & audit
└── assets/                       # Vector logo & Streamlit screenshots
```

---

## ✅ Tests

```bash
pytest -v --tb=short
```

All **15 tests** pass across 3 modules:
- **`tests/test_data_validation.py` (6 tests):** real UCI loading, empty CSV, missing columns, non-binary targets, invalid dates, negative inventory/demand, unexpected blood groups, movement validation.
- **`tests/test_models_and_engines.py` (5 tests):** collinearity drop & RFM segmentation, donor training & insufficient-sample guards, demand forecasting / WAPE / surge detection, inventory expiry buckets & What-If simulation, formatting helpers.
- **`tests/test_realtime_feed.py` (4 tests):** `http`/`https` URL allowlist, unsafe/empty URL rejection, CSV & JSON (array + wrapped dict) parsing, validation guards.

---

## ⚠️ Responsible AI, Safety & Limitations

BloodBridge AI is an **operational analytics and educational demonstration platform**, **not** a medical decision system.

- Does **not** assess medical eligibility for blood donation.
- Does **not** recommend whether an individual should donate.
- Does **not** determine clinical blood compatibility or transfusion suitability.
- Contains **zero** personally identifiable donor or patient data.
- Keeps predicted donor engagement context strictly separate from confirmed physical inventory.

See [docs/DATA_PRIVACY.md](docs/DATA_PRIVACY.md) and [docs/LIMITATIONS.md](docs/LIMITATIONS.md) for full details.

---

## ❓ FAQ

<details>
<summary><b>Is BloodBridge AI connected to real hospitals?</b></summary>
<br />
No. Donor analytics uses the anonymized public UCI benchmark (Taiwan, 2007). Demand, inventory, stock movements, and campaigns use clearly-labelled synthetic demonstration CSVs — unless you connect your own CSV upload or realtime endpoint in the Data Centre.
</details>

<details>
<summary><b>How safe are realtime data feeds in the browser demo?</b></summary>
<br />
The static browser demo never stores API keys or secrets. It only supports public CORS-enabled <code>http://</code>/<code>https://</code> CSV or JSON endpoints. For private hospital APIs that require a Bearer token, use the local Streamlit app where tokens live strictly in session memory.
</details>

<details>
<summary><b>Can I swap SQLite for PostgreSQL?</b></summary>
<br />
Yes. Set <code>BLOODBRIDGE_DATABASE_URL</code> (see <code>.env.example</code>). SQLite is the zero-config default for local demonstrations.
</details>

<details>
<summary><b>What happened to the original notebook?</b></summary>
<br />
<code>Predict_Blood_Donations.ipynb</code> is preserved byte-for-byte in the repository root and audited in <a href="docs/REPOSITORY_AUDIT.md">docs/REPOSITORY_AUDIT.md</a>.
</details>

---

## 📄 License

No open-source license has been selected yet by the repository owner (matching the original [`Predict_Blood_Donations`](https://github.com/Sidtyagi001/Predict_Blood_Donations) repository, which had no `LICENSE` file). All rights remain reserved until the owner chooses a license.

## 🤝 Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), and [SECURITY.md](SECURITY.md).
