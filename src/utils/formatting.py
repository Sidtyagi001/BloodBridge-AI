"""Utility formatting and status helpers."""

from __future__ import annotations

from typing import Any


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safely divide two numbers, returning `default` when denominator is zero or invalid."""
    try:
        if denominator == 0 or denominator is None:
            return default
        return float(numerator) / float(denominator)
    except (TypeError, ValueError, ZeroDivisionError):
        return default


def fmt_int(value: Any) -> str:
    try:
        return f"{int(round(float(value))):,}"
    except (TypeError, ValueError):
        return "N/A"


def fmt_pct(value: Any, decimals: int = 1) -> str:
    try:
        return f"{float(value) * 100:.{decimals}f}%"
    except (TypeError, ValueError):
        return "N/A"


def fmt_float(value: Any, decimals: int = 2) -> str:
    try:
        return f"{float(value):,.{decimals}f}"
    except (TypeError, ValueError):
        return "N/A"


def risk_badge_color(status: str) -> str:
    status_norm = str(status).strip().lower()
    if status_norm in {"critical", "high", "shortage", "expired"}:
        return "#B91C1C"
    if status_norm in {"warning", "moderate", "elevated", "watch", "expiring soon", "low stock"}:
        return "#D97706"
    return "#0F766E"
