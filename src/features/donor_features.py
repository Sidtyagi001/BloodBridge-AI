"""Leakage-free feature engineering and RFM segmentation for Donor Intelligence."""

from __future__ import annotations

import numpy as np
import pandas as pd

ENGINEERED_FEATURES = [
    "recency",
    "frequency",
    "time",
    "donations_per_month",
    "recency_to_time_ratio",
    "avg_gap_months",
    "log_frequency",
]


def build_donor_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create leakage-free behavioral features from RFMTC columns.

    Drops `monetary` because in the UCI Blood Transfusion dataset it is strictly
    `250 * frequency` (exact multicollinearity).
    """
    out = pd.DataFrame(index=df.index)
    recency = pd.to_numeric(df["recency"], errors="coerce").clip(lower=0)
    frequency = pd.to_numeric(df["frequency"], errors="coerce").clip(lower=0)
    time_span = pd.to_numeric(df["time"], errors="coerce").clip(lower=0)

    out["recency"] = recency
    out["frequency"] = frequency
    out["time"] = time_span
    out["donations_per_month"] = frequency / (time_span + 1.0)
    out["recency_to_time_ratio"] = recency / (time_span + 1.0)
    out["avg_gap_months"] = (time_span - recency).clip(lower=0) / np.maximum(frequency, 1.0)
    out["log_frequency"] = np.log1p(frequency)
    return out


def segment_donors_rfm(df: pd.DataFrame) -> pd.DataFrame:
    """Assign interpretable behavioural RFM segments & engagement scores (0–100).

    NOTE: Engagement score reflects historical donation regularity only —
    it does NOT represent medical eligibility or guaranteed future donation.
    """
    out = df.copy()
    r = pd.to_numeric(out["recency"], errors="coerce").clip(lower=0)
    f = pd.to_numeric(out["frequency"], errors="coerce").clip(lower=0)
    t = pd.to_numeric(out["time"], errors="coerce").clip(lower=0)

    # Percentile-based behavioural sub-scores (higher = more recent / more frequent)
    r_score = (1.0 - r.rank(pct=True)) * 100.0
    f_score = f.rank(pct=True) * 100.0
    t_score = t.rank(pct=True) * 100.0

    engagement = (0.50 * r_score + 0.35 * f_score + 0.15 * t_score).clip(0, 100).round(1)
    out["engagement_score"] = engagement

    def _assign_segment(row: pd.Series) -> str:
        rec = row["recency"]
        freq = row["frequency"]
        if rec <= 4 and freq >= 6:
            return "Active Regulars"
        if rec <= 4 and freq < 6:
            return "Recent Returning"
        if rec <= 11 and freq >= 4:
            return "Engaged Periodic"
        if rec <= 14 and freq < 4:
            return "Low-Frequency Recent"
        if rec > 14 and freq >= 5:
            return "Lapsed High-History"
        return "Dormant / Long-Gap"

    out["segment"] = out.apply(_assign_segment, axis=1)

    # Cohort buckets by tenure (months since first donation)
    out["tenure_cohort"] = pd.cut(
        t,
        bins=[-1, 12, 24, 48, 72, 1000],
        labels=["0–12 mo", "13–24 mo", "25–48 mo", "49–72 mo", "73+ mo"],
    ).astype(str)

    # Recency buckets
    out["recency_bucket"] = pd.cut(
        r,
        bins=[-1, 2, 6, 12, 24, 1000],
        labels=["0–2 mo", "3–6 mo", "7–12 mo", "13–24 mo", "25+ mo"],
    ).astype(str)

    return out


def compute_segment_summary(segmented_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate segment-level statistics safely without exposing individual donor IDs."""
    summary = (
        segmented_df.groupby("segment", observed=False)
        .agg(
            donor_count=("target", "size"),
            avg_recency_mo=("recency", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_tenure_mo=("time", "mean"),
            avg_engagement_score=("engagement_score", "mean"),
            observed_return_rate=("target", "mean"),
        )
        .reset_index()
    )
    summary["share_pct"] = (summary["donor_count"] / max(len(segmented_df), 1)) * 100.0
    return summary.sort_values("observed_return_rate", ascending=False).reset_index(drop=True)
