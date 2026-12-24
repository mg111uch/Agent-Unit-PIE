"""Tests for the pattern-timeline SQLite index and DB-accelerated endpoints."""

import base64
import hashlib
import hmac
import json
import sqlite3
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

STOCK = Path(__file__).resolve().parents[1] / "codebase" / "modules" / "stock_analyser"
sys.path.insert(0, str(STOCK))

from agent_core.config import JWT_SECRET  # noqa: E402
from agent_core.server import app, auth  # noqa: E402
from research.pattern_timeline import query_timeline_index, write_timeline_index  # noqa: E402

EVENTS = [
    {"symbol": "AAA", "pattern": "P1", "state": "triggered", "date": "2020-06-26",
     "from_date": "2020-06-26", "to_date": "2020-06-30", "filter_verdict": "PASS",
     "filter_reasons": [], "close": 100.0},
    {"symbol": "BBB", "pattern": "P1", "state": "triggered", "date": "2020-06-29",
     "from_date": "2020-06-29", "to_date": "2020-07-01", "filter_verdict": "REJECT",
     "filter_reasons": ["N5_MARGINAL", "A5_CLEARANCE"], "close": 50.0},
    {"symbol": "CCC", "pattern": "P2", "state": "triggered", "date": "2020-06-29",
     "from_date": "2020-06-29", "to_date": "2020-07-01", "filter_verdict": "REJECT",
     "filter_reasons": ["N1_LOCK"], "close": 25.0},
    {"symbol": "DDD", "pattern": "P2", "state": "forming", "date": "2020-06-29",
     "from_date": "2020-06-29", "to_date": "2020-07-01", "filter_verdict": None,
     "filter_reasons": [], "close": 20.0},
    {"symbol": "EEE", "pattern": "P5", "state": "triggered", "date": "2020-06-29",
     "from_date": "2020-06-29", "to_date": "2020-07-02", "filter_verdict": "REJECT",
     "filter_reasons": ["N1_LOCK", "N5_MARGINAL"], "close": 10.0},
    {"symbol": "FFF", "pattern": "P5", "state": "triggered", "date": "2020-07-06",
     "from_date": "2020-07-06", "to_date": "2020-07-08", "filter_verdict": "PASS",
     "filter_reasons": [], "close": 5.0,
     "filter_actual": {"verdict": "REJECT", "reasons": ["N3_CHASE"],
                       "entry_date": "2020-07-07", "entry_price": 5.1}},
]


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _token(role: str = "operator") -> str:
    head = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = _b64(json.dumps({"username": "u", "role": role, "exp": time.time() + 60}).encode())
    sig = hmac.new(JWT_SECRET.encode(), f"{head}.{body}".encode(), hashlib.sha256).digest()
    return f"{head}.{body}.{_b64(sig)}"


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(auth, "SKIP_AUTH", False)
    return TestClient(app)


def _headers():
    return {"Authorization": f"Bearer {_token()}"}


def test_index_roundtrip_and_windows(tmp_path):
    db = tmp_path / "tl.db"
    out = write_timeline_index(EVENTS, db)
    assert out["rows"] == len(EVENTS)
    assert out["max_to"] == "2020-07-08"
    assert out["bytes"] == db.stat().st_size
    events, max_to = query_timeline_index(db, "2020-06-29")
    assert max_to == "2020-07-08"
    assert {e["symbol"] for e in events} == {"AAA", "BBB", "CCC", "DDD", "EEE"}
    later, _ = query_timeline_index(db, "2020-07-07")
    assert [e["symbol"] for e in later] == ["FFF"]


def test_index_actual_columns_and_schema(tmp_path):
    db = tmp_path / "tl.db"
    write_timeline_index(EVENTS, db)
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        meta = dict(con.execute("SELECT key, value FROM meta").fetchall())
        row = con.execute(
            "SELECT actual_verdict, actual_reasons_json FROM events WHERE symbol='FFF'").fetchone()
        legacy = con.execute(
            "SELECT actual_verdict, actual_reasons_json FROM events WHERE symbol='AAA'").fetchone()
        idx = {r[1] for r in con.execute("PRAGMA index_list(events)").fetchall()}
    finally:
        con.close()
    assert meta["schema_version"] == "2"
    assert row == ("REJECT", '["N3_CHASE"]')
    assert legacy == (None, "[]")
    assert "ix_actual" in idx


def test_index_query_missing_or_meta_less(tmp_path):
    assert query_timeline_index(tmp_path / "absent.db", "2020-06-29") is None
    empty = tmp_path / "empty.db"
    sqlite3.connect(empty).close()
    assert query_timeline_index(empty, "2020-06-29") is None


def _write_sources(tmp_path):
    json_path = tmp_path / "pattern_timeline.json"
    json_path.write_text(json.dumps(EVENTS))
    db_path = tmp_path / "pattern_timeline.db"
    write_timeline_index(EVENTS, db_path)
    return json_path, db_path


def test_timeline_endpoint_serves_db(tmp_path, client, monkeypatch):
    json_path, db_path = _write_sources(tmp_path)
    monkeypatch.setenv("PIE_PATTERN_TIMELINE", str(json_path))
    monkeypatch.setenv("PIE_PATTERN_TIMELINE_DB", str(db_path))
    r = client.get("/api/paper/manual/timeline?date=2020-06-29", headers=_headers())
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["generated_to"] == "2020-07-08"
    assert {e["symbol"] for e in body["events"]} == {"AAA", "BBB", "CCC", "DDD", "EEE"}


def test_filter_analytics_counts(tmp_path, client, monkeypatch):
    json_path, db_path = _write_sources(tmp_path)
    monkeypatch.setenv("PIE_PATTERN_TIMELINE", str(json_path))
    monkeypatch.setenv("PIE_PATTERN_TIMELINE_DB", str(db_path))
    r = client.get("/api/paper/manual/filter-analytics", headers=_headers())
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total_triggered"] == 5
    assert body["pass"] == 2 and body["reject"] == 3
    assert body["pass_rate"] == 0.4
    assert body["by_pattern"]["P1"] == {
        "triggered": 2, "pass": 1, "reject": 1, "pass_rate": 0.5}
    assert body["by_pattern"]["P5"] == {
        "triggered": 2, "pass": 1, "reject": 1, "pass_rate": 0.5}
    assert body["by_pattern"]["P2"]["pass_rate"] == 0.0
    assert body["reasons"] == {"N1_LOCK": 2, "N5_MARGINAL": 2, "A5_CLEARANCE": 1}
    assert body["generated_to"] == "2020-07-08"
