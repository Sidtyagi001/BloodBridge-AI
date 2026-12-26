"""Reusable Plotly visualizations styled for BloodBridge AI."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.config.settings import COLORS

BASE_LAYOUT = dict(
    font=dict(family="Inter, Segoe UI, sans-serif", color=COLORS["text"], size=12),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor=COLORS["surface"],
    margin=dict(l=44, r=24, t=58, b=88),
    legend=dict(orientation="h", yanchor="top", y=-0.26, xanchor="center", x=0.5),
    hovermode="x unified",
)


def _apply_style(fig: go.Figure, title: str, height: int = 360, hovermode: str = "x unified") -> go.Figure:
    layout = dict(BASE_LAYOUT)
    layout["hovermode"] = hovermode
    layout["height"] = height
    layout["title"] = dict(text=title, font=dict(size=14, color=COLORS["navy"], family="Inter, Segoe UI, sans-serif"), x=0.01, y=0.95)
    fig.update_layout(**layout)
    fig.update_xaxes(showgrid=False, linecolor=COLORS["border"], zeroline=False)
    fig.update_yaxes(gridcolor="#EEF2F6", linecolor=COLORS["border"], zeroline=False)
    return fig


def chart_inventory_vs_threshold(inv_summary: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    bar_colors = [
        COLORS["critical"] if s == "Critical" else (COLORS["amber"] if s in {"Low Stock", "Watch"} else COLORS["teal"])
        for s in inv_summary["status"]
    ]
    fig.add_trace(
        go.Bar(
            x=inv_summary["blood_group"],
            y=inv_summary["usable_units"],
            name="Usable Units",
            marker_color=bar_colors,
            text=inv_summary["usable_units"],
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=inv_summary["blood_group"],
            y=inv_summary["min_threshold"],
            name="Min Threshold",
            mode="lines+markers",
            line=dict(color=COLORS["navy"], width=2, dash="dash"),
            marker=dict(size=7, symbol="diamond"),
        )
    )
    return _apply_style(fig, "Usable Blood Inventory vs. Configured Threshold", height=350, hovermode="x")


def chart_demand_forecast(history: pd.DataFrame, forecast: pd.DataFrame, label: str = "All Groups") -> go.Figure:
    hist_tail = history.tail(60)
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=hist_tail["date"],
            y=hist_tail["units_demanded"],
            name="Historical Demand",
            mode="lines",
            line=dict(color=COLORS["navy"], width=2),
        )
    )
    # 95% interval band
    fig.add_trace(
        go.Scatter(
            x=pd.concat([forecast["date"], forecast["date"][::-1]]),
            y=pd.concat([forecast["upper_95"], forecast["lower_95"][::-1]]),
            fill="toself",
            fillcolor="rgba(200, 30, 58, 0.10)",
            line=dict(color="rgba(255,255,255,0)"),
            hoverinfo="skip",
            name="95% Interval",
        )
    )
    # 80% interval band
    fig.add_trace(
        go.Scatter(
            x=pd.concat([forecast["date"], forecast["date"][::-1]]),
            y=pd.concat([forecast["upper_80"], forecast["lower_80"][::-1]]),
            fill="toself",
            fillcolor="rgba(200, 30, 58, 0.20)",
            line=dict(color="rgba(255,255,255,0)"),
            hoverinfo="skip",
            name="80% Interval",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=forecast["date"],
            y=forecast["forecast_units"],
            name="Forecast",
            mode="lines+markers",
            line=dict(color=COLORS["crimson"], width=2.5),
            marker=dict(size=5),
        )
    )
    return _apply_style(fig, f"Historical vs. Forecasted Demand ({label})", height=370)


def chart_donor_segments(segment_summary: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=segment_summary["segment"],
            y=segment_summary["observed_return_rate"] * 100,
            name="Observed Return Rate (%)",
            marker_color=COLORS["navy_mid"],
            text=(segment_summary["observed_return_rate"] * 100).round(1).astype(str) + "%",
            textposition="outside",
        )
    )
    fig.update_yaxes(title_text="Observed Return Rate (%)", range=[0, max(65, float(segment_summary["observed_return_rate"].max() * 120))])
    return _apply_style(fig, "Observed Return Rate by Donor RFM Segment", height=340, hovermode="x")


def chart_engagement_distribution(segmented_df: pd.DataFrame) -> go.Figure:
    fig = px.histogram(
        segmented_df,
        x="engagement_score",
        color=segmented_df["target"].map({1: "Returned (1)", 0: "Did Not Return (0)"}),
        nbins=20,
        barmode="overlay",
        color_discrete_map={"Returned (1)": COLORS["crimson"], "Did Not Return (0)": COLORS["navy_soft"]},
        opacity=0.72,
        labels={"engagement_score": "Behavioural Engagement Score (0–100)", "color": "Outcome"},
    )
    return _apply_style(fig, "Donor Engagement Score Distribution", height=330, hovermode="x")


def chart_stock_movements(daily_movements: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Bar(x=daily_movements["date"], y=daily_movements["IN"], name="Incoming Units", marker_color=COLORS["teal"])
    )
    fig.add_trace(
        go.Bar(x=daily_movements["date"], y=-daily_movements["OUT"], name="Outgoing Units", marker_color=COLORS["crimson"])
    )
    fig.add_trace(
        go.Scatter(
            x=daily_movements["date"],
            y=daily_movements["net_flow"],
            name="Net Flow",
            mode="lines",
            line=dict(color=COLORS["navy"], width=1.8),
        )
    )
    fig.update_layout(barmode="relative")
    return _apply_style(fig, "Daily Stock Movements (Incoming vs. Outgoing)", height=340)


def chart_expiry_buckets(expiry_df: pd.DataFrame) -> go.Figure:
    order = ["Expired", "0–3 Days (Critical)", "4–7 Days (High)", "8–14 Days (Moderate)", "15+ Days (Healthy)", "Unknown Date"]
    agg = expiry_df.groupby("expiry_bucket", as_index=False)["units_available"].sum()
    agg["order"] = agg["expiry_bucket"].apply(lambda b: order.index(b) if b in order else 99)
    agg = agg.sort_values("order")
    color_map = {
        "Expired": "#7F1D1D",
        "0–3 Days (Critical)": COLORS["critical"],
        "4–7 Days (High)": COLORS["amber"],
        "8–14 Days (Moderate)": "#2563EB",
        "15+ Days (Healthy)": COLORS["teal"],
        "Unknown Date": COLORS["slate_light"],
    }
    fig = go.Figure(
        go.Bar(
            x=agg["expiry_bucket"],
            y=agg["units_available"],
            marker_color=[color_map.get(b, COLORS["slate"]) for b in agg["expiry_bucket"]],
            text=agg["units_available"],
            textposition="outside",
        )
    )
    return _apply_style(fig, "Inventory Units by Shelf-Life Expiry Window", height=320, hovermode="x")


def chart_shortage_gap(plan_df: pd.DataFrame) -> go.Figure:
    ordered = plan_df.sort_values("projected_net_balance")
    colors = [COLORS["critical"] if v < 0 else COLORS["teal"] for v in ordered["projected_net_balance"]]
    fig = go.Figure(
        go.Bar(
            x=ordered["blood_group"],
            y=ordered["projected_net_balance"],
            marker_color=colors,
            text=ordered["projected_net_balance"].round(0).astype(int),
            textposition="outside",
            name="Projected Net Balance (Usable - Forecast)",
        )
    )
    fig.add_hline(y=0, line_color=COLORS["navy"], line_width=1.5)
    return _apply_style(fig, "Projected Net Stock Balance Over Planning Horizon", height=340, hovermode="x")


def chart_scenario_comparison(sim_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Bar(name="Baseline Demand", x=sim_df["blood_group"], y=sim_df["forecast_demand"], marker_color=COLORS["navy_soft"])
    )
    fig.add_trace(
        go.Bar(name="Scenario Demand", x=sim_df["blood_group"], y=sim_df["scenario_demand"], marker_color=COLORS["crimson"])
    )
    fig.add_trace(
        go.Scatter(
            name="Scenario Usable Stock",
            x=sim_df["blood_group"],
            y=sim_df["scenario_usable_stock"],
            mode="lines+markers",
            line=dict(color=COLORS["teal"], width=2.5),
            marker=dict(size=7),
        )
    )
    fig.update_layout(barmode="group")
    return _apply_style(fig, "Baseline vs. Hypothetical Scenario Demand & Stock", height=370, hovermode="x")


def chart_roc_curves(roc_curves: dict[str, dict[str, list[float]]], metrics_rows: list[dict]) -> go.Figure:
    auc_map = {r["model"]: r["test_roc_auc"] for r in metrics_rows}
    fig = go.Figure()
    palette = [COLORS["crimson"], COLORS["navy"], COLORS["teal"], COLORS["amber"]]
    for idx, (name, coords) in enumerate(roc_curves.items()):
        fig.add_trace(
            go.Scatter(
                x=coords["fpr"],
                y=coords["tpr"],
                mode="lines",
                name=f"{name} (AUC={auc_map.get(name, 0):.3f})",
                line=dict(color=palette[idx % len(palette)], width=2.2),
            )
        )
    fig.add_trace(
        go.Scatter(
            x=[0, 1],
            y=[0, 1],
            mode="lines",
            name="Random Baseline",
            line=dict(color=COLORS["slate_light"], width=1.5, dash="dash"),
        )
    )
    fig.update_xaxes(title_text="False Positive Rate")
    fig.update_yaxes(title_text="True Positive Rate")
    return _apply_style(fig, "ROC Curves — Holdout Test Set", height=340, hovermode="closest")


def chart_calibration_curve(cal_data: dict) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=cal_data["prob_pred"],
            y=cal_data["prob_true"],
            mode="lines+markers",
            name=f"Calibrated Model (Brier={cal_data['calibrated_brier']:.4f})",
            line=dict(color=COLORS["crimson"], width=2.3),
            marker=dict(size=7),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[0, 1],
            y=[0, 1],
            mode="lines",
            name="Perfect Calibration",
            line=dict(color=COLORS["slate_light"], width=1.5, dash="dash"),
        )
    )
    fig.update_xaxes(title_text="Mean Predicted Probability", range=[0, 1])
    fig.update_yaxes(title_text="Observed Fraction Positive", range=[0, 1])
    return _apply_style(fig, "Probability Calibration (Reliability Curve)", height=340, hovermode="closest")


def chart_feature_importance(imp_df: pd.DataFrame, value_col: str = "importance_mean", title: str = "Feature Importance (Permutation)") -> go.Figure:
    ordered = imp_df.sort_values(value_col, ascending=True)
    fig = go.Figure(
        go.Bar(
            x=ordered[value_col],
            y=ordered["feature"],
            orientation="h",
            marker_color=COLORS["navy_mid"],
        )
    )
    return _apply_style(fig, title, height=320, hovermode="y")


def chart_demand_by_group(demand_df: pd.DataFrame) -> go.Figure:
    agg = demand_df.groupby("blood_group", as_index=False)["units_demanded"].sum().sort_values("units_demanded", ascending=False)
    fig = go.Figure(
        go.Bar(
            x=agg["blood_group"],
            y=agg["units_demanded"],
            marker_color=COLORS["navy"],
            text=agg["units_demanded"].astype(int),
            textposition="outside",
        )
    )
    return _apply_style(fig, "Total Historical Demand by Blood Group", height=320, hovermode="x")
