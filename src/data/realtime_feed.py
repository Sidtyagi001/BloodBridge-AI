"""Realtime HTTP/HTTPS data feed connector (CSV & JSON) with strict schema validation.

Allows users to configure live public or authenticated (in-memory token only) data feeds
directly from the Data Centre without ever persisting secrets to disk.
"""

from __future__ import annotations

import io
import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import pandas as pd

from src.data.schemas import (
    ValidationResult,
    normalize_donor_dataframe,
    validate_demand_dataframe,
    validate_inventory_dataframe,
)

DATASET_VALIDATORS = {
    "Donor History": normalize_donor_dataframe,
    "Blood Demand": validate_demand_dataframe,
    "Blood Inventory": validate_inventory_dataframe,
}

SUPPORTED_FORMATS = ("auto", "csv", "json")
JSON_WRAPPER_KEYS = ("data", "records", "rows", "items", "results")


@dataclass
class RealtimeFetchResult:
    dataset_type: str
    url: str
    detected_format: str
    fetched_at: str
    status_code: int | None
    validation: ValidationResult | None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and self.validation is not None and self.validation.is_valid


def validate_feed_url(url: str) -> tuple[bool, str]:
    """Ensure the feed URL uses http or https and contains a hostname."""
    if not url or not isinstance(url, str):
        return False, "Feed URL cannot be empty."
    cleaned = url.strip()
    parsed = urllib.parse.urlparse(cleaned)
    if parsed.scheme.lower() not in {"http", "https"}:
        return False, "Only http:// and https:// feed URLs are allowed."
    if not parsed.netloc:
        return False, "Feed URL must include a valid host name."
    return True, cleaned


def _extract_json_records(payload: Any) -> list[dict[str, Any]]:
    """Extract a list of row dicts from common JSON response shapes."""
    if isinstance(payload, list):
        if payload and not isinstance(payload[0], dict):
            raise ValueError("JSON array must contain row objects (dicts).")
        return payload
    if isinstance(payload, dict):
        for key in JSON_WRAPPER_KEYS:
            if key in payload and isinstance(payload[key], list):
                return _extract_json_records(payload[key])
        raise ValueError(
            "JSON object must contain an array under one of: "
            + ", ".join(JSON_WRAPPER_KEYS)
        )
    raise ValueError("Unsupported JSON root type; expected an array of objects or a wrapped object.")


def parse_feed_payload(
    raw_bytes: bytes,
    content_type: str = "",
    fmt: str = "auto",
) -> tuple[pd.DataFrame, str]:
    """Parse CSV or JSON bytes into a DataFrame."""
    if not raw_bytes or not raw_bytes.strip():
        raise ValueError("Realtime endpoint returned an empty response body.")

    chosen = fmt.lower().strip()
    if chosen not in SUPPORTED_FORMATS:
        raise ValueError(f"Unsupported format '{fmt}'. Choose one of: {', '.join(SUPPORTED_FORMATS)}.")

    text = raw_bytes.decode("utf-8-sig", errors="replace").strip()
    if chosen == "auto":
        ct = (content_type or "").lower()
        if "json" in ct or text.startswith("[") or text.startswith("{"):
            chosen = "json"
        else:
            chosen = "csv"

    if chosen == "json":
        payload = json.loads(text)
        records = _extract_json_records(payload)
        return pd.DataFrame(records), "json"

    df = pd.read_csv(io.StringIO(text))
    return df, "csv"


def fetch_realtime_dataset(
    url: str,
    dataset_type: str,
    fmt: str = "auto",
    bearer_token: str | None = None,
    timeout_s: int = 10,
) -> RealtimeFetchResult:
    """Fetch, parse, and validate a live HTTP/HTTPS CSV or JSON feed.

    Note: `bearer_token` (if supplied) is sent only in the request Authorization header
    and is never logged or persisted to disk.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    if dataset_type not in DATASET_VALIDATORS:
        return RealtimeFetchResult(
            dataset_type=dataset_type,
            url=url,
            detected_format="unknown",
            fetched_at=now_iso,
            status_code=None,
            validation=None,
            error=f"Unsupported dataset type '{dataset_type}'.",
        )

    ok, checked_url = validate_feed_url(url)
    if not ok:
        return RealtimeFetchResult(
            dataset_type=dataset_type,
            url=url,
            detected_format="unknown",
            fetched_at=now_iso,
            status_code=None,
            validation=None,
            error=checked_url,
        )

    headers = {
        "User-Agent": "BloodBridge-AI/2.0 (Realtime Data Centre Connector)",
        "Accept": "application/json, text/csv, text/plain;q=0.9, */*;q=0.8",
    }
    if bearer_token and bearer_token.strip():
        headers["Authorization"] = f"Bearer {bearer_token.strip()}"

    req = urllib.request.Request(checked_url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            status_code = getattr(resp, "status", 200)
            content_type = resp.headers.get("Content-Type", "")
            raw = resp.read(10 * 1024 * 1024)  # 10 MB safety cap
    except urllib.error.HTTPError as exc:
        return RealtimeFetchResult(
            dataset_type=dataset_type,
            url=checked_url,
            detected_format="unknown",
            fetched_at=now_iso,
            status_code=exc.code,
            validation=None,
            error=f"HTTP error {exc.code}: {exc.reason}",
        )
    except urllib.error.URLError as exc:
        return RealtimeFetchResult(
            dataset_type=dataset_type,
            url=checked_url,
            detected_format="unknown",
            fetched_at=now_iso,
            status_code=None,
            validation=None,
            error=f"Could not reach feed URL: {exc.reason}",
        )
    except Exception as exc:
        return RealtimeFetchResult(
            dataset_type=dataset_type,
            url=checked_url,
            detected_format="unknown",
            fetched_at=now_iso,
            status_code=None,
            validation=None,
            error=f"Request failed: {exc}",
        )

    try:
        df, detected = parse_feed_payload(raw, content_type=content_type, fmt=fmt)
    except Exception as exc:
        return RealtimeFetchResult(
            dataset_type=dataset_type,
            url=checked_url,
            detected_format=fmt,
            fetched_at=now_iso,
            status_code=status_code,
            validation=None,
            error=f"Failed to parse response payload: {exc}",
        )

    validator = DATASET_VALIDATORS[dataset_type]
    validation = validator(df)
    return RealtimeFetchResult(
        dataset_type=dataset_type,
        url=checked_url,
        detected_format=detected,
        fetched_at=now_iso,
        status_code=status_code,
        validation=validation,
        error=None if validation.is_valid else "; ".join(validation.errors),
    )
