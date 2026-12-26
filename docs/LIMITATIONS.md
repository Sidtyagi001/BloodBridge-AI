# Limitations & Known Constraints

## Data Limitations

1. **No Real Hospital Demand or Inventory:** The original `Predict_Blood_Donations` repository contained only a reference to the UCI RFMTC donor dataset. Demand, inventory, stock movements, and campaign records are **synthetic demonstration datasets** (`data/synthetic/`).
2. **Single-Snapshot Donor Benchmark:** `transfusion.data` represents 748 donors from one mobile blood drive in Taiwan (March 2007 target). It lacks blood-group labels, donor IDs, timestamps, and geographic covariates.
3. **No Real-Time Integrations:** No live hospital EHR, blood bank LIS, or SMS/email campaign platforms are connected.

## Modeling Limitations

1. **Donor Return Propensity:**
   - Reflects *historical behavioural likelihood* only, not medical eligibility or guaranteed attendance.
   - Modest feature space (RFMTC) limits achievable discrimination; probability calibration reduces overconfidence but does not eliminate uncertainty.
2. **Demand Forecasting:**
   - Forecast accuracy on synthetic data reflects smoothness of the synthetic generator, not real-world hospital trauma variability.
   - Prediction intervals assume roughly stable residual variance across the forecast horizon.
3. **Shortage & Scenario Analysis:**
   - Uses configurable thresholds rather than universal clinical standards.
   - Hypothetical scenarios are stress-tests, not confirmed predictions or operational events.

## Engineering Limitations

- Local SQLite persistence is suitable for single-user demonstrations; multi-user production deployments should configure PostgreSQL (`BLOODBRIDGE_DATABASE_URL`) behind authenticated HTTPS hosting.
