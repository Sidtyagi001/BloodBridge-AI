# BloodBridge AI — System Architecture

BloodBridge AI transforms a single-notebook donor prediction project (`Predict_Blood_Donations`) into a modular, three-engine healthcare operations analytics platform.

## High-Level Architecture

```mermaid
flowchart LR
    subgraph Data["Data Layer (Strict Provenance Separation)"]
        R1["Real Public Benchmark\ndata/sample/transfusion.data (UCI)"]
        S1["Synthetic Demo CSVs\ndemand · inventory · movements · campaigns"]
        U1["User CSV Uploads\n(Validated via schemas.py)"]
        DB[("SQLAlchemy Storage\nSQLite (local) / PostgreSQL-ready")]
    end

    subgraph Engines["Three Interconnected Intelligence Engines"]
        E1["Engine 1: Donor Intelligence\nRFM · Calibration · Explainability"]
        E2["Engine 2: Demand Forecasting\nChronological CV · Intervals · Surges"]
        E3["Engine 3: Inventory Intelligence\nThresholds · Movements · Expiry Risk"]
    end

    subgraph Shared["Shared Supply Intelligence Layer"]
        SI["Supply Plan & Shortage Risk\n(Donor context kept non-additive)"]
        SIM["What-If Scenario Simulator\n(Hypothetical stress-testing)"]
    end

    subgraph UI["Streamlit Multi-Page Application"]
        P0["Landing · Overview · Shortage Analysis"]
        P1["Donor · Demand · Inventory Pages"]
        P2["Scenario Lab · Model Lab · Data Centre"]
    end

    R1 --> E1
    U1 --> E1
    U1 --> E2
    U1 --> E3
    S1 --> E2
    S1 --> E3
    DB <--> E3
    DB <--> SIM

    E1 --> SI
    E2 --> SI
    E3 --> SI
    SI --> SIM
    SI --> P0
    E1 --> P1
    E2 --> P1
    E3 --> P1
    SIM --> P2
```

## Module Responsibilities

| Package | Responsibility |
| :--- | :--- |
| `src/config/settings.py` | Paths, blood-group constants, configurable defaults, palette, and safety disclaimers. |
| `src/data/schemas.py` | Canonical column normalization, strict CSV validators, quality profiling, and data dictionary. |
| `src/data/synthetic_generator.py` | Deterministic generator (`seed=42`) for synthetic demand, inventory, movements, and campaigns. |
| `src/data/loader.py` | Unified loader preserving explicit `REAL` / `SYNTHETIC_DEMO` / `USER_UPLOAD` provenance tags. |
| `src/data/database.py` | SQLAlchemy ORM persistence (SQLite default; PostgreSQL via `BLOODBRIDGE_DATABASE_URL`). |
| `src/features/donor_features.py` | Leakage-free feature engineering, RFM segmentation, engagement scoring, and tenure cohorts. |
| `src/models/donor_model.py` | Logistic Regression, Random Forest, Gradient Boosting, optional XGBoost, calibration, permutation & SHAP importance. |
| `src/models/demand_model.py` | Naive, 7-day Moving Average, Holt-Winters Exponential Smoothing, Ridge Lag ML, chronological expanding-window CV. |
| `src/models/inventory_engine.py` | Blood-group availability, threshold checks, shelf-life expiry buckets, movement aggregation. |
| `src/analytics/supply_intelligence.py` | Connects Engines 1–3 to estimate net balance, supply gap, days of supply, and planning opportunities. |
| `src/simulation/scenario_simulator.py` | Interactive stress-test simulator separating hypothetical campaign inflow from confirmed stock. |
| `src/visualization/` | Branded Plotly charts and shared Streamlit UI components. |
