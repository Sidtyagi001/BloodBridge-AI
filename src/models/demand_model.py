"""Engine 2 — Chronological Blood Demand Forecasting & Backtesting."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from src.config.settings import BLOOD_GROUPS


def wape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Weighted Absolute Percentage Error (robust when actuals include zeros)."""
    y_t = np.asarray(y_true, dtype=float)
    y_p = np.asarray(y_pred, dtype=float)
    denom = float(np.sum(np.abs(y_t)))
    if denom == 0.0:
        return 0.0
    return float(np.sum(np.abs(y_t - y_p)) / denom)


def _naive_forecast(train: np.ndarray, horizon: int) -> np.ndarray:
    last_val = float(train[-1]) if len(train) else 0.0
    return np.repeat(max(0.0, last_val), horizon)


def _moving_avg_forecast(train: np.ndarray, horizon: int, window: int = 7) -> np.ndarray:
    w = min(window, len(train))
    avg = float(np.mean(train[-w:])) if w > 0 else 0.0
    return np.repeat(max(0.0, avg), horizon)


def _exp_smoothing_forecast(train: np.ndarray, horizon: int) -> np.ndarray:
    if len(train) < 14:
        return _moving_avg_forecast(train, horizon)
    try:
        model = ExponentialSmoothing(
            np.asarray(train, dtype=float),
            trend="add",
            seasonal="add" if len(train) >= 28 else None,
            seasonal_periods=7 if len(train) >= 28 else None,
            initialization_method="estimated",
        )
        fit = model.fit(optimized=True)
        preds = np.asarray(fit.forecast(horizon), dtype=float)
        return np.clip(preds, 0.0, None)
    except Exception:
        return _moving_avg_forecast(train, horizon)


def _ridge_lag_forecast(train: np.ndarray, horizon: int, max_lag: int = 7) -> np.ndarray:
    """Recursive Ridge regression using lag features (respects chronological order)."""
    if len(train) < max_lag + 10:
        return _moving_avg_forecast(train, horizon)
    arr = np.asarray(train, dtype=float)
    X_rows, y_rows = [], []
    for i in range(max_lag, len(arr)):
        X_rows.append(arr[i - max_lag : i])
        y_rows.append(arr[i])
    X_mat = np.asarray(X_rows)
    y_vec = np.asarray(y_rows)
    reg = Ridge(alpha=5.0)
    reg.fit(X_mat, y_vec)

    history = list(arr[-max_lag:])
    preds: list[float] = []
    for _ in range(horizon):
        x_next = np.asarray(history[-max_lag:]).reshape(1, -1)
        p = max(0.0, float(reg.predict(x_next)[0]))
        preds.append(p)
        history.append(p)
    return np.asarray(preds)


FORECAST_MODELS = {
    "Naive Baseline": _naive_forecast,
    "7-Day Moving Avg": _moving_avg_forecast,
    "Exponential Smoothing": _exp_smoothing_forecast,
    "Ridge Lag ML": _ridge_lag_forecast,
}


@dataclass
class ForecastResult:
    series_label: str
    best_model: str
    history: pd.DataFrame
    forecast: pd.DataFrame
    model_comparison: pd.DataFrame
    expected_total_demand: float
    residual_std: float


def prepare_daily_series(demand_df: pd.DataFrame, blood_group: str = "ALL") -> pd.DataFrame:
    """Aggregate demand into a continuous daily time series (zero-filled missing days)."""
    df = demand_df.copy()
    df["date"] = pd.to_datetime(df["date"])
    if blood_group != "ALL":
        df = df[df["blood_group"] == blood_group]
    daily = df.groupby("date", as_index=False)["units_demanded"].sum().sort_values("date")
    if daily.empty:
        return pd.DataFrame(columns=["date", "units_demanded"])
    idx = pd.date_range(daily["date"].min(), daily["date"].max(), freq="D")
    daily = daily.set_index("date").reindex(idx, fill_value=0).rename_axis("date").reset_index()
    return daily


def evaluate_models_chronological(series: np.ndarray, horizon: int = 7, n_folds: int = 3) -> tuple[pd.DataFrame, dict[str, float]]:
    """Expanding-window chronological cross-validation (never random shuffle)."""
    y = np.asarray(series, dtype=float)
    min_train = max(21, horizon * 2)
    results: list[dict[str, Any]] = []
    residual_stds: dict[str, float] = {}

    if len(y) < min_train + horizon:
        # Not enough data for multi-fold backtesting — return honest baseline row
        for name in FORECAST_MODELS:
            results.append({"model": name, "mae": np.nan, "rmse": np.nan, "wape_pct": np.nan, "folds": 0})
            residual_stds[name] = float(np.std(y)) if len(y) > 1 else 1.0
        return pd.DataFrame(results), residual_stds

    max_folds = max(1, min(n_folds, (len(y) - min_train) // horizon))
    cutoffs = [len(y) - (max_folds - k) * horizon for k in range(max_folds)]

    for name, fn in FORECAST_MODELS.items():
        actuals_all, preds_all = [], []
        for cut in cutoffs:
            train = y[:cut]
            test = y[cut : cut + horizon]
            pred = fn(train, len(test))
            actuals_all.extend(test.tolist())
            preds_all.extend(pred.tolist())

        a = np.asarray(actuals_all)
        p = np.asarray(preds_all)
        residuals = a - p
        residual_stds[name] = float(np.std(residuals, ddof=1)) if len(residuals) > 1 else float(np.std(residuals))
        results.append(
            {
                "model": name,
                "mae": round(float(mean_absolute_error(a, p)), 2),
                "rmse": round(float(root_mean_squared_error(a, p)), 2),
                "wape_pct": round(wape(a, p) * 100.0, 2),
                "folds": max_folds,
            }
        )

    comp_df = pd.DataFrame(results).sort_values("mae", na_position="last").reset_index(drop=True)
    return comp_df, residual_stds


def forecast_demand(
    demand_df: pd.DataFrame,
    blood_group: str = "ALL",
    horizon_days: int = 14,
    selected_model: str | None = None,
) -> ForecastResult:
    """Produce daily blood demand forecast with 80% and 95% prediction intervals."""
    daily = prepare_daily_series(demand_df, blood_group=blood_group)
    if daily.empty:
        raise ValueError(f"No demand records available for selection: {blood_group}.")

    y = daily["units_demanded"].to_numpy(dtype=float)
    eval_horizon = min(7, max(3, horizon_days))
    comp_df, residual_stds = evaluate_models_chronological(y, horizon=eval_horizon, n_folds=3)

    if selected_model and selected_model in FORECAST_MODELS:
        chosen = selected_model
    elif comp_df["mae"].notna().any():
        chosen = str(comp_df.iloc[0]["model"])
    else:
        chosen = "7-Day Moving Avg"

    preds = FORECAST_MODELS[chosen](y, horizon_days)
    sigma = max(0.5, residual_stds.get(chosen, float(np.std(y)) if len(y) > 1 else 1.0))

    last_date = daily["date"].max()
    future_dates = pd.date_range(last_date + pd.Timedelta(days=1), periods=horizon_days, freq="D")
    # Uncertainty gently widens with sqrt(step)
    steps = np.sqrt(np.arange(1, horizon_days + 1))

    fc_df = pd.DataFrame(
        {
            "date": future_dates,
            "blood_group": blood_group,
            "forecast_units": np.round(preds, 2),
            "lower_80": np.round(np.clip(preds - 1.28 * sigma * (steps / np.sqrt(3.0)), 0.0, None), 2),
            "upper_80": np.round(preds + 1.28 * sigma * (steps / np.sqrt(3.0)), 2),
            "lower_95": np.round(np.clip(preds - 1.96 * sigma * (steps / np.sqrt(3.0)), 0.0, None), 2),
            "upper_95": np.round(preds + 1.96 * sigma * (steps / np.sqrt(3.0)), 2),
        }
    )

    return ForecastResult(
        series_label=blood_group,
        best_model=chosen,
        history=daily,
        forecast=fc_df,
        model_comparison=comp_df,
        expected_total_demand=float(np.sum(preds)),
        residual_std=sigma,
    )


def forecast_all_blood_groups(
    demand_df: pd.DataFrame,
    horizon_days: int = 14,
) -> pd.DataFrame:
    """Forecast expected demand over `horizon_days` for every blood group present."""
    present_groups = [bg for bg in BLOOD_GROUPS if bg in set(demand_df["blood_group"].unique())]
    rows: list[dict[str, Any]] = []
    for bg in present_groups:
        res = forecast_demand(demand_df, blood_group=bg, horizon_days=horizon_days)
        hist_recent = res.history.tail(horizon_days)["units_demanded"].sum()
        rows.append(
            {
                "blood_group": bg,
                "model_used": res.best_model,
                "prior_period_demand": round(float(hist_recent), 1),
                "forecast_demand": round(res.expected_total_demand, 1),
                "daily_avg_forecast": round(res.expected_total_demand / max(horizon_days, 1), 2),
                "lower_95_total": round(float(res.forecast["lower_95"].sum()), 1),
                "upper_95_total": round(float(res.forecast["upper_95"].sum()), 1),
            }
        )
    return pd.DataFrame(rows)


def detect_demand_surges(demand_df: pd.DataFrame, z_threshold: float = 2.0) -> pd.DataFrame:
    """Flag historical days with unusually high total blood demand (z-score > threshold)."""
    daily = prepare_daily_series(demand_df, blood_group="ALL")
    if len(daily) < 7:
        return pd.DataFrame(columns=["date", "units_demanded", "rolling_mean", "z_score"])
    daily["rolling_mean"] = daily["units_demanded"].rolling(14, min_periods=5).mean()
    daily["rolling_std"] = daily["units_demanded"].rolling(14, min_periods=5).std().replace(0, np.nan)
    daily["z_score"] = (daily["units_demanded"] - daily["rolling_mean"]) / daily["rolling_std"]
    surges = daily[daily["z_score"] >= z_threshold].copy()
    return surges.sort_values("z_score", ascending=False).reset_index(drop=True)
