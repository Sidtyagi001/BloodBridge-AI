# Repository Audit — `Predict_Blood_Donations` → `BloodBridge-AI`

**Audit Date:** 2026-12-26  
**Original Repository:** https://github.com/Sidtyagi001/Predict_Blood_Donations  
**Original Default Branch:** `main`  
**Original Commit Inspected:** `e013ceba0109965bb5ad358e9d00be22d4a2be9a` (2021-02-26, *"Add files via upload"*)  
**Original License:** None (`licenseInfo: null`)  
**Original Description:** *"Data Analyst Project Proposal By Med Tour Easy"*

---

## 1. Existing Files & Structure

| Path | Size / Lines | Role | Status in BloodBridge AI |
| :--- | :--- | :--- | :--- |
| `Predict_Blood_Donations.ipynb` | 1,261 lines (11 code cells, 11 markdown cells) | Colab / DataCamp-style blood donation prediction notebook | **Preserved untouched** in repository root |

No `README.md`, `LICENSE`, `requirements.txt`, tests, scripts, CI workflows, or CSV datasets existed in the repository.

---

## 2. Original Dataset & Schema

The notebook loads `transfusion.data` — the **Blood Transfusion Service Center Dataset** (Taiwan mobile blood donation vehicle, Yeh et al., 2009; UCI Machine Learning Repository; used in DataCamp Project 646).

- **Shape:** 748 rows × 5 integer columns (0 missing values reported in `transfusion.info()`).
- **Columns:**
  1. `Recency (months)` — Months since the donor's last donation (`R`).
  2. `Frequency (times)` — Total number of prior donations (`F`).
  3. `Monetary (c.c. blood)` — Total volume of blood donated in cubic centimeters (`M`).
  4. `Time (months)` — Months since the donor's first donation (`T`).
  5. `whether he/she donated blood in March 2007` — Binary target renamed to `target` (`1` = donated, `0` = did not donate).
- **Target Incidence:** Class `0` = **76.20%** (570 rows), Class `1` = **23.80%** (178 rows) — moderately imbalanced.

### Data Availability Check

| Domain Needed by BloodBridge AI | Present in Original Repo? | Notes |
| :--- | :--- | :--- |
| Donor RFMTC behavioural history | Referenced (`transfusion.data`) | File was **not committed** to the repo |
| Donor IDs / demographics / blood groups | **No** | Cannot link individual donors to blood groups or inventory |
| Individual donation dates / cohorts | **No** | Only aggregate `Recency` and `Time` in months |
| Hospital blood demand / issue history | **No** | Requires separate hospital usage records |
| Blood inventory / stock movements | **No** | Requires separate blood bank inventory logs |
| Collection / expiry dates | **No** | Requires separate unit-level inventory records |
| Campaign metadata / responses | **No** | Requires separate campaign tracking logs |

---

## 3. Original Methodology & Results

- **Train/Test Split:** Stratified 75% / 25% split (`test_size=0.25`, `random_state=42`, `stratify=transfusion.target`).
- **Automated Search (Cell 7):** `TPOTClassifier(generations=5, population_size=20, scoring='roc_auc', config_dict='TPOT light', random_state=42)`.
  - Best CV ROC-AUC (internal): `0.7456`
  - Best pipeline found: `Normalizer(norm='l2') -> MultinomialNB(alpha=0.001)`
  - Holdout test ROC-AUC: **`0.7637`** (`0.7637476160203432`)
- **Feature Normalization (Cell 9):** Added `monetary_log = np.log(Monetary (c.c. blood))` and dropped the raw `Monetary (c.c. blood)` column.
- **Final Model (Cell 10):** `LogisticRegression(solver='liblinear', random_state=42)`.
  - Holdout test ROC-AUC: **`0.7890`** (`0.7890178003814368`)
- **Visualizations:** None (only DataFrame previews and text stdout).

---

## 4. Bugs, Inconsistencies & Limitations Identified

1. **Missing Dataset File:** `transfusion.data` is not committed in the repository, so `pd.read_csv('transfusion.data')` fails on a fresh clone.
2. **Prose vs. Actual Output Contradiction:** Markdown in Cells 8 and 11 claims TPOT selected `LogisticRegression` with **AUC = 0.7850**, whereas Cell 7's actual printed output selected `Normalizer -> MultinomialNB(alpha=0.001)` with **AUC = 0.7637**.
3. **Metric Conflation:** Cell 11 compares a **0.7850 ROC-AUC** score against a **76% majority-class accuracy** baseline — two mathematically different metrics.
4. **Incorrect Section Heading:** Section 10 is titled *"Training the linear regression model"* while actually fitting a binary `LogisticRegression` classifier.
5. **Exact Multicollinearity:** `Monetary (c.c. blood)` is strictly `250 × Frequency (times)` for every row. Keeping both features introduces redundancy without adding signal.
6. **Incomplete Feature Scaling:** Log-transforming only `Monetary` leaves `Time (months)` (variance `611.147`) much larger than `monetary_log` (`0.837`) and `Frequency` (`33.830`). Using `StandardScaler` inside a `Pipeline` resolves this cleanly and prevents leakage.
7. **Single Split Evaluation:** No stratified cross-validation, no confidence intervals, and no probability calibration / Brier score evaluation.
8. **Missing Operational Metrics:** Only ROC-AUC is reported; Precision, Recall, F1, PR-AUC, Confusion Matrix, and classification threshold trade-offs are absent.
9. **No Explainability or Error Analysis:** No feature coefficients, permutation importance, or SHAP explanations.
10. **Non-portable Shell Magic & Old Runtime:** Uses `!head -n 5 transfusion.data` (POSIX-only) and Python `3.6.7` metadata with unpinned `tpot`.

---

## 5. What Was Reused vs. Upgraded in BloodBridge AI

- **Preserved:** `Predict_Blood_Donations.ipynb` kept byte-for-byte intact in the root directory.
- **Reused Concept:** RFMTC donor return-propensity modeling on the genuine 748-row Blood Transfusion Service Center dataset (now fetched and stored at `data/sample/transfusion.data` with full attribution, plus schema/data-quality validation).
- **Upgraded ML Pipeline:** Leakage-free `scikit-learn` pipelines, collinearity handling, engineered domain ratios (`donations_per_month`, `active_span_ratio`, `recency_to_time_ratio`), stratified k-fold CV, probability calibration (Brier score + reliability curve), threshold analysis, Logistic Regression baseline + Random Forest + Gradient Boosting + XGBoost (when available), and feature importance / SHAP explanations.
- **Added Platform Engines:** Clearly-labelled **synthetic demonstration datasets** for Blood Demand Forecasting (Engine 2), Blood Inventory Intelligence & Expiry Risk (Engine 3), Unified Supply Intelligence & Shortage Analysis, Interactive What-If Scenario Lab, Data Centre with CSV upload & validation, and SQLite persistence layer.
