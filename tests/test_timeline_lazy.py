"""Lazy chunked pattern timeline + full-timeline toggle (pattern_timeline_lazy)."""

import base64
import hashlib
import hmac
import json
import sqlite3
import sys
import threading
import time
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

STOCK = Path(__file__).resolve().parents[1] / "codebase" / "modules" / "stock_analyser"
sys.path.insert(0, str(STOCK))

from agent_core.config import JWT_SECRET  # noqa: E402
from agent_core.server import app, auth, paper_routes  # noqa: E402
from data.nse_bhav import SCHEMA  # noqa: E402
from research import pattern_timeline_lazy as lazy  # noqa: E402
from research.pattern_timeline import build_timeline, write_timeline_index  # noqa: E402

N_DAYS = 200
DATES = pd.bdate_range("2026-01-01", periods=N_DAYS)


def _bhav_db(tmp_path) -> Path:
    """2 symbols x 200 business days, flat stretches + a held P5 gap each."""
    db = tmp_path / "bhav.db"
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    rows = []
    for sym, gap in (("AAA", 50), ("BBB", 80)):
        price = 100.0
        for i, day in enumerate(DATES):
            if gap <= i <= gap + 2:
                k = i - gap
                o = price * (1.03 + 0.005 * k)
                c = o * 1.004
                h, l = c * 1.01, price * (1.005 + 0.004 * k)
            else:
                o, h, l, c = price, price + 0.2, price - 0.2, price
            rows.append((sym, "EQ", day.strftime("%Y-%m-%d"), None, o, h, l, c,
                         None, 1000.0, 1000.0, None, None, 60.0))
            price = c
    con.executemany("INSERT INTO bhav_eq VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    con.commit()
    con.close()
    return db


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _token(role: str = "operator") -> str:
    head = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = _b64(json.dumps({"username": "u", "role": role, "exp": time.time() + 60}).encode())
    sig = hmac.new(JWT_SECRET.encode(), f"{head}.{body}".encode(), hashlib.sha256).digest()
    return f"{head}.{body}.{_b64(sig)}"


def _headers():
    return {"Authorization": f"Bearer {_token()}"}


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(auth, "SKIP_AUTH", False)
    return TestClient(app)


@pytest.fixture(autouse=True)
def _reset_full_job():
    with paper_routes._TIMELINE_FULL_LOCK:
        paper_routes._TIMELINE_FULL_JOB.update(
            running=False, started_at=None, finished_at=None, error=None, result=None)
    yield


def _sig(events):
    return [(e["symbol"], e["pattern"], e["state"], e["date"],
             (e.get("filter_actual") or {}).get("verdict")) for e in events]


def _oracle(db) -> list:
    return build_timeline(str(db), "ALL")


def test_lazy_equals_full_timeline(tmp_path):
    db = _bhav_db(tmp_path)
    chunks = tmp_path / "chunks.db"
    oracle = _oracle(db)
    assert oracle, "fixture must yield events"
    calendar = lazy.trading_calendar(str(db))
    assert len(calendar) == N_DAYS
    checked_trig = 0
    for date in calendar[:120]:  # chunks 0 and 1
        out = lazy.get_chunk_events(str(db), str(chunks), date)
        assert out is not None
        visible, generated_to, chunk_start, chunk_end = out
        expect = [e for e in oracle
                  if e.get("from_date", "") <= date <= e.get("to_date", "")]
        assert _sig(visible) == _sig(expect), date
        assert visible == expect, date  # enrichment field-for-field
        assert chunk_start <= date <= chunk_end
        assert generated_to == calendar[-1]
        checked_trig += sum(1 for e in visible if e["state"] == "triggered")
    assert checked_trig, "fixture must expose triggered events"


def test_outside_calendar_returns_none(tmp_path):
    db = _bhav_db(tmp_path)
    chunks = tmp_path / "chunks.db"
    assert lazy.get_chunk_events(str(db), str(chunks), "1999-01-01") is None
    assert lazy.get_chunk_events(str(db), str(chunks), "2099-01-01") is None


def test_cache_avoids_recompute(tmp_path, monkeypatch):
    db = _bhav_db(tmp_path)
    chunks = tmp_path / "chunks.db"
    date = lazy.trading_calendar(str(db))[5]
    first = lazy.get_chunk_events(str(db), str(chunks), date)
    assert first is not None and chunks.is_file()

    def boom(*args, **kwargs):
        raise AssertionError("compute_chunk must not run on a cache hit")

    monkeypatch.setattr(lazy, "compute_chunk", boom)
    second = lazy.get_chunk_events(str(db), str(chunks), date)
    assert second[0] == first[0]
    assert second[2:] == first[2:]


def _env_lazy(tmp_path, monkeypatch):
    db = _bhav_db(tmp_path)
    chunks = tmp_path / "chunks.db"
    monkeypatch.setenv("PIE_PATTERN_TIMELINE", str(tmp_path / "missing.json"))
    monkeypatch.setenv("PIE_PATTERN_TIMELINE_DB", str(tmp_path / "missing.db"))
    monkeypatch.setenv("PIE_TIMELINE_CHUNKS_DB", str(chunks))
    monkeypatch.setenv("PIE_BHAV_DB", str(db))
    monkeypatch.delenv("PIE_TIMELINE_LAZY", raising=False)
    return db, chunks, lazy.trading_calendar(str(db))[5]


def test_timeline_endpoint_lazy(tmp_path, client, monkeypatch):
    _, _, date = _env_lazy(tmp_path, monkeypatch)
    r = client.get(f"/api/paper/manual/timeline?date={date}", headers=_headers())
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["lazy_chunk"][0] <= date <= body["lazy_chunk"][1]
    assert body["generated_to"] == DATES[-1].strftime("%Y-%m-%d")
    assert isinstance(body["events"], list)
    assert all(not ({"filter_verdict", "filter_reasons", "filter_metrics", "filter_actual"} & set(e))
               for e in body["events"])


def test_timeline_endpoint_lazy_disabled_falls_through(tmp_path, client, monkeypatch):
    _, _, date = _env_lazy(tmp_path, monkeypatch)
    monkeypatch.setenv("PIE_TIMELINE_LAZY", "0")
    lock = threading.Lock()
    lock.acquire()  # screener path short-circuits on a busy lock (no subprocess)
    monkeypatch.setattr(paper_routes, "_SCREEN_LOCK", lock)
    try:
        r = client.get(f"/api/paper/manual/timeline?date={date}", headers=_headers())
    finally:
        lock.release()
    assert r.status_code == 200, r.text
    assert "lazy_chunk" not in r.json()


def _write_full_sources(tmp_path, oracle):
    json_path = tmp_path / "pattern_timeline.json"
    json_path.write_text(json.dumps(oracle))
    db_path = tmp_path / "pattern_timeline.db"
    write_timeline_index(oracle, db_path)
    return json_path, db_path


def test_timeline_source_full_serves_precomputed(tmp_path, client, monkeypatch):
    db, chunks, _ = _env_lazy(tmp_path, monkeypatch)
    oracle = _oracle(db)
    date = oracle[0]["date"]  # a date that actually has visible events
    json_path, db_path = _write_full_sources(tmp_path, oracle)
    monkeypatch.setenv("PIE_PATTERN_TIMELINE", str(json_path))
    monkeypatch.setenv("PIE_PATTERN_TIMELINE_DB", str(db_path))

    full = client.get(f"/api/paper/manual/timeline?date={date}&source=full",
                      headers=_headers())
    assert full.status_code == 200, full.text
    lazy_resp = client.get(f"/api/paper/manual/timeline?date={date}", headers=_headers())
    assert lazy_resp.status_code == 200, lazy_resp.text
    assert _sig(full.json()["events"]) == _sig(lazy_resp.json()["events"])
    assert full.json()["events"], "sampled date must have visible events"
    assert all(not ({"filter_verdict", "filter_reasons", "filter_metrics", "filter_actual"} & set(e))
               for e in full.json()["events"])


def test_timeline_source_full_missing(tmp_path, client, monkeypatch):
    monkeypatch.setenv("PIE_PATTERN_TIMELINE", str(tmp_path / "absent.json"))
    monkeypatch.setenv("PIE_PATTERN_TIMELINE_DB", str(tmp_path / "absent.db"))
    r = client.get("/api/paper/manual/timeline?date=2026-02-01&source=full",
                   headers=_headers())
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["full_missing"] is True and body["events"] == []
    assert body["generated_to"] == ""


def test_timeline_source_bogus_422(tmp_path, client, monkeypatch):
    monkeypatch.setenv("PIE_PATTERN_TIMELINE", str(tmp_path / "absent.json"))
    r = client.get("/api/paper/manual/timeline?date=2026-02-01&source=bogus",
                   headers=_headers())
    assert r.status_code == 422


def _wait_not_generating(client, tries=100):
    status = {}
    for _ in range(tries):
        status = client.get("/api/paper/manual/timeline/status",
                            headers=_headers()).json()
        if not status["generating"]:
            return status
        time.sleep(0.02)
    return status


def test_generate_full_endpoint(tmp_path, client, monkeypatch):
    json_path, db_path = tmp_path / "tl.json", tmp_path / "tl.db"
    monkeypatch.setenv("PIE_PATTERN_TIMELINE", str(json_path))
    monkeypatch.setenv("PIE_PATTERN_TIMELINE_DB", str(db_path))

    def fake(jp, dp):
        jp.write_text("[]")
        dp.write_text("dummy")
        with paper_routes._TIMELINE_FULL_LOCK:
            paper_routes._TIMELINE_FULL_JOB.update(
                running=False, finished_at=paper_routes._now_iso(),
                error=None, result={"returncode": 0})

    monkeypatch.setattr(paper_routes, "_run_full_generation", fake)
    r = client.post("/api/paper/manual/timeline/generate-full", headers=_headers())
    assert r.status_code == 200 and r.json()["started"] is True, r.text
    status = _wait_not_generating(client)
    assert status["generating"] is False and status["result"] == {"returncode": 0}
    assert json_path.is_file() and db_path.is_file()


def test_generate_full_already_running(tmp_path, client, monkeypatch):
    json_path, db_path = tmp_path / "tl.json", tmp_path / "tl.db"
    monkeypatch.setenv("PIE_PATTERN_TIMELINE", str(json_path))
    monkeypatch.setenv("PIE_PATTERN_TIMELINE_DB", str(db_path))
    release = threading.Event()

    def slow(jp, dp):
        release.wait(2.0)
        with paper_routes._TIMELINE_FULL_LOCK:
            paper_routes._TIMELINE_FULL_JOB.update(
                running=False, finished_at=paper_routes._now_iso())

    monkeypatch.setattr(paper_routes, "_run_full_generation", slow)
    first = client.post("/api/paper/manual/timeline/generate-full", headers=_headers())
    assert first.json()["started"] is True
    second = client.post("/api/paper/manual/timeline/generate-full", headers=_headers())
    assert second.json()["started"] is False
    assert second.json()["already_running"] is True
    release.set()
    _wait_not_generating(client)


def test_timeline_status_requires_auth(tmp_path, client, monkeypatch):
    monkeypatch.setenv("PIE_PATTERN_TIMELINE", str(tmp_path / "absent.json"))
    r = client.get("/api/paper/manual/timeline/status")
    assert r.status_code == 401
