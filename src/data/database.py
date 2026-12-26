"""Database persistence layer (SQLite by default, PostgreSQL-compatible via SQLAlchemy)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Column, DateTime, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from src.config.settings import DEFAULT_DB_URL, DEFAULT_MIN_THRESHOLDS

Base = declarative_base()


class StockThresholdRecord(Base):
    __tablename__ = "stock_thresholds"

    blood_group = Column(String(10), primary_key=True)
    min_units = Column(Integer, nullable=False)
    updated_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


class ModelRunRecord(Base):
    __tablename__ = "model_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    engine = Column(String(50), nullable=False)
    model_name = Column(String(100), nullable=False)
    dataset_label = Column(String(150), nullable=False)
    metrics_json = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


class SavedScenarioRecord(Base):
    __tablename__ = "saved_scenarios"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(150), nullable=False)
    assumptions_json = Column(Text, nullable=False)
    summary_json = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


def get_engine(db_url: str | None = None):
    url = db_url or DEFAULT_DB_URL
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, future=True)


def init_db(db_url: str | None = None) -> None:
    engine = get_engine(db_url)
    Base.metadata.create_all(engine)


def load_thresholds(db_url: str | None = None) -> dict[str, int]:
    """Load persisted blood group minimum thresholds, seeding defaults if empty."""
    thresholds = dict(DEFAULT_MIN_THRESHOLDS)
    try:
        init_db(db_url)
        engine = get_engine(db_url)
        Session = sessionmaker(bind=engine)
        with Session() as session:
            rows = session.query(StockThresholdRecord).all()
            if not rows:
                for bg, val in DEFAULT_MIN_THRESHOLDS.items():
                    session.add(StockThresholdRecord(blood_group=bg, min_units=int(val)))
                session.commit()
            else:
                for row in rows:
                    thresholds[row.blood_group] = int(row.min_units)
    except Exception:
        return dict(DEFAULT_MIN_THRESHOLDS)
    return thresholds


def save_thresholds(thresholds: dict[str, int], db_url: str | None = None) -> None:
    init_db(db_url)
    engine = get_engine(db_url)
    Session = sessionmaker(bind=engine)
    now = datetime.now(timezone.utc)
    with Session() as session:
        for bg, val in thresholds.items():
            rec = session.get(StockThresholdRecord, bg)
            if rec is None:
                session.add(StockThresholdRecord(blood_group=bg, min_units=max(0, int(val)), updated_at=now))
            else:
                rec.min_units = max(0, int(val))
                rec.updated_at = now
        session.commit()


def log_model_run(
    engine_name: str,
    model_name: str,
    dataset_label: str,
    metrics: dict[str, Any],
    db_url: str | None = None,
) -> None:
    try:
        init_db(db_url)
        engine = get_engine(db_url)
        Session = sessionmaker(bind=engine)
        with Session() as session:
            session.add(
                ModelRunRecord(
                    engine=engine_name,
                    model_name=model_name,
                    dataset_label=dataset_label,
                    metrics_json=json.dumps(metrics, default=str),
                )
            )
            session.commit()
    except Exception:
        # Logging metadata must never crash core UI workflows
        pass


def get_recent_model_runs(limit: int = 20, db_url: str | None = None) -> list[dict[str, Any]]:
    try:
        init_db(db_url)
        engine = get_engine(db_url)
        Session = sessionmaker(bind=engine)
        with Session() as session:
            rows = (
                session.query(ModelRunRecord)
                .order_by(ModelRunRecord.created_at.desc())
                .limit(limit)
                .all()
            )
            return [
                {
                    "id": r.id,
                    "engine": r.engine,
                    "model_name": r.model_name,
                    "dataset_label": r.dataset_label,
                    "metrics": json.loads(r.metrics_json),
                    "created_at": r.created_at.isoformat(),
                }
                for r in rows
            ]
    except Exception:
        return []


def save_scenario(
    name: str,
    assumptions: dict[str, Any],
    summary: dict[str, Any],
    db_url: str | None = None,
) -> None:
    init_db(db_url)
    engine = get_engine(db_url)
    Session = sessionmaker(bind=engine)
    with Session() as session:
        session.add(
            SavedScenarioRecord(
                name=name.strip() or "Unnamed Scenario",
                assumptions_json=json.dumps(assumptions, default=str),
                summary_json=json.dumps(summary, default=str),
            )
        )
        session.commit()


def load_saved_scenarios(limit: int = 15, db_url: str | None = None) -> list[dict[str, Any]]:
    try:
        init_db(db_url)
        engine = get_engine(db_url)
        Session = sessionmaker(bind=engine)
        with Session() as session:
            rows = (
                session.query(SavedScenarioRecord)
                .order_by(SavedScenarioRecord.created_at.desc())
                .limit(limit)
                .all()
            )
            return [
                {
                    "id": r.id,
                    "name": r.name,
                    "assumptions": json.loads(r.assumptions_json),
                    "summary": json.loads(r.summary_json),
                    "created_at": r.created_at.isoformat(),
                }
                for r in rows
            ]
    except Exception:
        return []
