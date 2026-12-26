# Changelog

## [2.0.0] — 2026-12-26

### Transformed `Predict_Blood_Donations` → `BloodBridge AI`
- Preserved original `Predict_Blood_Donations.ipynb` untouched and added full `docs/REPOSITORY_AUDIT.md`.
- Bundled the real 748-row UCI `transfusion.data` benchmark dataset under `data/sample/` with proper attribution.
- Added deterministic, clearly-labelled synthetic demonstration datasets under `data/synthetic/` for demand, inventory, movements, and campaigns.
- Built **Engine 1 (Donor Intelligence)**: leakage-free RFMTC features, behavioural segmentation, Logistic Regression, Random Forest, Gradient Boosting, XGBoost, Platt probability calibration, Brier score, ROC/PR curves, threshold explorer, permutation & SHAP importance.
- Built **Engine 2 (Blood Demand Forecasting)**: Naive baseline, Moving Average, Holt-Winters Exponential Smoothing, Ridge Lag ML, chronological expanding-window CV, MAE/RMSE/WAPE, prediction intervals, surge detection.
- Built **Engine 3 (Blood Inventory Intelligence)**: blood-group availability, configurable SQLite-persisted minimum thresholds, incoming/outgoing movements, shelf-life expiry-risk buckets.
- Built **Shared Supply Intelligence Layer** and **What-If Scenario Lab** with non-additive donor engagement separation.
- Built 8-page branded **Streamlit** dashboard + Data Centre CSV uploader & validator.
- Added **pytest** suite, **GitHub Actions CI**, and full documentation suite.
- Note: No open-source license has been selected yet by the repository owner (preserved from original repository).

## [1.0.0] — 2021-02-26
- Initial upload of `Predict_Blood_Donations.ipynb`.
