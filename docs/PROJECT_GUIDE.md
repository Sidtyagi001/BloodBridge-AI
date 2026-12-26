# Project Guide — From Notebook to Platform

BloodBridge AI evolved from [`Predict_Blood_Donations`](https://github.com/Sidtyagi001/Predict_Blood_Donations), an original 2021 single-notebook blood donation prediction project.

## What Changed

| Dimension | Original (`Predict_Blood_Donations`) | Transformed (`BloodBridge AI`) |
| :--- | :--- | :--- |
| Scope | Single-notebook binary classifier | Three-engine blood supply intelligence platform |
| Dataset | `transfusion.data` referenced but missing | Genuine 748-row UCI dataset bundled + 4 labelled synthetic demo CSVs |
| Feature Engineering | Log transform on `Monetary` (collinear with `Frequency`) | Drops collinearity, adds behavioural ratios, scales inside `Pipeline` |
| Models | `LogisticRegression` & TPOT (`MultinomialNB`) | Logistic Regression, Random Forest, Gradient Boosting, XGBoost + calibration |
| Evaluation | Single holdout ROC-AUC | Stratified CV, ROC-AUC, PR-AUC, F1, Precision, Recall, Brier score, threshold explorer |
| Explainability | None | Permutation importance & SHAP global importance |
| Operations | Not present | Chronological demand forecasting, inventory thresholds, expiry risk, shortage analysis, What-If lab |
| Architecture | 1 Jupyter notebook | Modular Python package, SQLAlchemy persistence, 8-page Streamlit app, pytest + GitHub Actions CI |
| Safety | No disclaimer | Explicit Responsible AI & non-clinical boundaries across UI and docs |
