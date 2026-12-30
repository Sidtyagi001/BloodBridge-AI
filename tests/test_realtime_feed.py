"""Unit tests for the realtime CSV/JSON data feed connector."""

from __future__ import annotations

import json

from src.data.realtime_feed import (
    fetch_realtime_dataset,
    parse_feed_payload,
    validate_feed_url,
)


def test_validate_feed_url_accepts_http_and_https():
    ok_https, cleaned = validate_feed_url(" https://example.org/data.json ")
    assert ok_https is True
    assert cleaned == "https://example.org/data.json"

    ok_http, _ = validate_feed_url("http://localhost:8000/feed.csv")
    assert ok_http is True


def test_validate_feed_url_rejects_unsafe_or_empty():
    for bad in ["", "file:///etc/passwd", "ftp://example.com/a.csv", "javascript:alert(1)", "https://"]:
        ok, msg = validate_feed_url(bad)
        assert ok is False
        assert msg


def test_parse_feed_payload_csv_and_json_shapes():
    csv_bytes = b"date,blood_group,units_demanded\n2026-12-01,O+,12\n2026-12-02,O-,4\n"
    df_csv, fmt_csv = parse_feed_payload(csv_bytes, content_type="text/csv", fmt="auto")
    assert fmt_csv == "csv"
    assert len(df_csv) == 2

    json_list = json.dumps([{"batch_id": "B1", "blood_group": "O+", "units_available": 10, "expiry_date": "2027-01-10"}]).encode()
    df_jl, fmt_jl = parse_feed_payload(json_list, content_type="application/json", fmt="auto")
    assert fmt_jl == "json"
    assert len(df_jl) == 1

    json_wrapped = json.dumps({"data": [{"recency": 2, "frequency": 5, "time": 20, "target": 1}]}).encode()
    df_jw, fmt_jw = parse_feed_payload(json_wrapped, content_type="text/plain", fmt="auto")
    assert fmt_jw == "json"
    assert len(df_jw) == 1


def test_fetch_realtime_dataset_validation_guards():
    bad_type = fetch_realtime_dataset("https://example.org/x.csv", dataset_type="Unknown")
    assert bad_type.ok is False
    assert "Unsupported dataset type" in (bad_type.error or "")

    bad_url = fetch_realtime_dataset("file:///local.csv", dataset_type="Blood Demand")
    assert bad_url.ok is False
    assert "http://" in (bad_url.error or "")
