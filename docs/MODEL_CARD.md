# BloodBridge AI — Model Card

## 1. Engine 1 — Donor Return-Propensity Classifier

- **Intended Use:** Estimate relative historical behavioural return propensity for aggregate donor engagement planning and educational demonstration.
- **Out-of-Scope / Prohibited Use:** Never use to predict medical eligibility, donation suitability, clinical risk, or transfusion decisions.
- **Dataset:** Real UCI Blood Transfusion Service Center dataset (`data/sample/transfusion.data`) — 748 rows, 23.8% positive class (`whether he/she donated blood in March 2007`).
- **Feature Engineering:** Drops `Monetary (c.c. blood)` (exact multicollinearity with `Frequency`). Uses `recency`, `frequency`, `time`, `donations_per_month`, `recency_to_time_ratio`, `avg_gap_months`, and `log_frequency`.
- **Validation:** Stratified 75/25 train/test split (`random_state=42`) with 5-fold Stratified Cross-Validation on the training split. Model selection uses CV ROC-AUC (no test-set peeking).
- **Calibration:** Platt (sigmoid) scaling via `CalibratedClassifierCV`.

### Verified Evaluation Results (`python src/train_pipeline.py`)

| Model | CV ROC-AUC | CV PR-AUC | CV Brier | Test ROC-AUC | Test PR-AUC | Test Precision | Test Recall | Test F1 | Test Brier |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Logistic Regression** *(Selected)* | **0.7490** | **0.5023** | **0.1535** | **0.7786** | **0.5202** | 0.6087 | 0.3182 | 0.4179 | **0.1452** |
| Random Forest (`balanced_subsample`) | 0.7229 | 0.4784 | 0.1908 | 0.7665 | 0.5176 | 0.4603 | **0.6591** | **0.5421** | 0.1888 |
| XGBoost | 0.7105 | 0.4575 | 0.1627 | 0.7362 | 0.5198 | 0.5161 | 0.3636 | 0.4267 | 0.1579 |
| Gradient Boosting | 0.7027 | 0.4462 | 0.1665 | 0.7154 | 0.4210 | 0.5000 | 0.4091 | 0.4500 | 0.1691 |

- **Calibration (Selected Logistic Regression):** Raw Brier `0.1452`, Calibrated Brier `0.1457`.
- **Top Permutation Importance Features (Test ROC-AUC Drop):**
  1. `log_frequency`: `0.1578 ± 0.0263`
  2. `time`: `0.0859 ± 0.0220`
  3. `recency`: `0.0756 ± 0.0287`

---

## 2. Engine 2 — Blood Demand Forecasting

- **Intended Use:** Demonstrate chronological time-series demand forecasting, uncertainty bands, and model comparison.
- **Dataset:** **Synthetic Demonstration Data** (`data/synthetic/synthetic_demand.csv`, 365 days × 8 blood groups = 2,920 rows, `seed=42`).
- **Validation:** 3-fold expanding-window chronological cross-validation (zero random shuffling).

### Verified Aggregate Backtest Results (`ALL` Blood Groups, 7-Day Folds)

| Model | MAE (units/day) | RMSE (units/day) | WAPE (%) | Folds |
| :--- | :---: | :---: | :---: | :---: |
| **Exponential Smoothing** *(Selected)* | **6.07** | **7.56** | **11.71%** | 3 |
| Ridge Lag ML | 7.01 | 8.80 | 13.51% | 3 |
| 7-Day Moving Avg | 8.47 | 10.61 | 16.33% | 3 |
| Naive Baseline | 13.10 | 17.57 | 25.25% | 3 |

- **14-Day Aggregate Forecast (Demo):** `722.1` units.
- **Important Caveat:** Performance on synthetic data reflects smooth seasonal/weekday generation assumptions and will differ substantially on real hospital demand containing unpredictable trauma spikes.
