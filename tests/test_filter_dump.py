"""Tests for the D6 filter-verdict markdown dump endpoint (paper_routes)."""

import base64
import hashlib
import hmac
import json
import time

import pytest
from fastapi.testclient import TestClient

from agent_core.config import JWT_SECRET
from agent_core.server import app, auth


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


@pytest.fixture()
def dump(tmp_path, monkeypatch):
    path = tmp_path / "dump.md"
    monkeypatch.setenv("PIE_FILTER_DUMP_MD", str(path))
    return path


def _headers(role: str = "operator"):
    return {"Authorization": f"Bearer {_token(role)}"}


def _body(**overrides):
    doc = {"cursor_date": "2020-06-30", "symbol": "BHEL", "pattern": "P2",
           "verdict": "REJECT", "reasons": ["N1_LOCK", "A2_FRESHNESS"],
           "entry": 100.5, "invalidation": 95.0, "target": 120.0,
           "slot_replaces": "INFY/2020-06-29"}
    doc.update(overrides)
    return doc


def test_reject_row_appended(client, dump):
    r = client.post("/api/paper/manual/filter-dump", headers=_headers(), json=_body(symbol="bhel"))
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["ok"] is True and out["rows"] >= 1
    text = dump.read_text()
    assert "# Filter verdicts dump" in text
    assert "| BHEL |" in text and "N1_LOCK;A2_FRESHNESS" in text
    assert "INFY/2020-06-29" in text


def test_pass_row_appended(client, dump):
    r = client.post("/api/paper/manual/filter-dump", headers=_headers(),
                    json=_body(symbol="INFY", pattern="P1", verdict="PASS", reasons=[]))
    assert r.status_code == 200
    assert "| PASS |" in dump.read_text()


def test_bad_verdict_422(client, dump):
    r = client.post("/api/paper/manual/filter-dump", headers=_headers(),
                    json=_body(verdict="MAYBE"))
    assert r.status_code == 422


def test_missing_symbol_422(client, dump):
    r = client.post("/api/paper/manual/filter-dump", headers=_headers(), json=_body(symbol=""))
    assert r.status_code == 422


def test_unauthenticated_401(client, dump):
    r = client.post("/api/paper/manual/filter-dump", json=_body())
    assert r.status_code == 401


def test_dump_rotates_at_max_bytes(client, dump, monkeypatch):
    monkeypatch.setenv("PIE_FILTER_DUMP_MAX_BYTES", "300")
    for i in range(6):
        r = client.post("/api/paper/manual/filter-dump", headers=_headers(),
                        json=_body(symbol=f"SYM{i}"))
        assert r.status_code == 200, r.text
    backup = dump.with_name(dump.name + ".1")
    assert backup.exists()
    assert dump.read_text().startswith("# Filter verdicts dump")


def test_dump_clear_then_recreate(client, dump):
    client.post("/api/paper/manual/filter-dump", headers=_headers(), json=_body())
    assert dump.exists()
    r = client.post("/api/paper/manual/filter-dump/clear", headers=_headers())
    assert r.status_code == 200
    assert not dump.exists()
    client.post("/api/paper/manual/filter-dump", headers=_headers(), json=_body(symbol="ZYDUS"))
    assert dump.read_text().startswith("# Filter verdicts dump")


def test_dump_file_download(client, dump):
    r = client.get("/api/paper/manual/filter-dump/file", headers=_headers())
    assert r.status_code == 404
    client.post("/api/paper/manual/filter-dump", headers=_headers(), json=_body(symbol="ZYDUS"))
    r = client.get("/api/paper/manual/filter-dump/file", headers=_headers())
    assert r.status_code == 200
    assert "text/markdown" in r.headers["content-type"]
    assert "ZYDUS" in r.text


def test_dump_clear_requires_auth(client, dump):
    r = client.post("/api/paper/manual/filter-dump/clear")
    assert r.status_code == 401


def test_dump_dedupe_same_candidate(client, dump):
    body = _body()
    first = client.post("/api/paper/manual/filter-dump", headers=_headers(), json=body).json()
    second = client.post("/api/paper/manual/filter-dump", headers=_headers(), json=body).json()
    assert first["rows"] == 1 and second["rows"] == 1
    data_rows = [ln for ln in dump.read_text().splitlines() if ln.startswith("| 20")]
    assert len(data_rows) == 1
    third = client.post("/api/paper/manual/filter-dump", headers=_headers(),
                        json=_body(entry=101.0)).json()
    assert third["rows"] == 2


def test_dump_run_id_folded_into_replaces(client, dump):
    r = client.post("/api/paper/manual/filter-dump", headers=_headers(),
                    json=_body(symbol="XYZ", run_id="run-x"))
    assert r.status_code == 200
    row = [ln for ln in dump.read_text().splitlines() if "XYZ" in ln][0]
    assert "run-x INFY/2020-06-29" in row


def test_dump_batch_appends_and_dedupes(client, dump):
    batch = {"verdicts": [_body(symbol="BATCHA"), _body(symbol="BATCHB", verdict="PASS", reasons=[])]}
    r = client.post("/api/paper/manual/filter-dump/batch", headers=_headers(), json=batch)
    assert r.status_code == 200, r.text
    assert r.json()["appended_or_deduped"] == 2 and r.json()["rows"] == 2
    again = client.post("/api/paper/manual/filter-dump/batch", headers=_headers(), json=batch)
    assert again.json()["rows"] == 2  # dedupe: re-posting the same scan adds nothing
    data_rows = [ln for ln in dump.read_text().splitlines() if ln.startswith("| 20")]
    assert len(data_rows) == 2


def test_dump_batch_validation(client, dump):
    assert client.post("/api/paper/manual/filter-dump/batch", headers=_headers(), json={}).status_code == 422
    assert client.post("/api/paper/manual/filter-dump/batch", headers=_headers(),
                       json={"verdicts": []}).status_code == 422
    many = {"verdicts": [_body(symbol=f"S{i}") for i in range(501)]}
    assert client.post("/api/paper/manual/filter-dump/batch", headers=_headers(), json=many).status_code == 422
    assert client.post("/api/paper/manual/filter-dump/batch", json={"verdicts": [_body()]}).status_code == 401


def test_scan_entry_endpoint(client, tmp_path, monkeypatch):
    import sqlite3 as _sq
    from agent_core.server import paper_routes as _pr
    from data.nse_bhav import SCHEMA as _SCHEMA
    db = tmp_path / "bhav.db"
    con = _sq.connect(db)
    con.executescript(_SCHEMA)
    for i in range(30):
        con.execute(
            "INSERT INTO bhav_eq VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            ("AAA", "EQ", f"2020-01-{i + 1:02d}", None, 100.0 + i, 101.0 + i, 99.0 + i,
             100.0 + i, None, 1000.0, 1000.0, None, None, 60.0))
    con.commit()
    con.close()
    monkeypatch.setattr(_pr, "_bhav_ro", lambda: _sq.connect(f"file:{db}?mode=ro", uri=True))
    r = client.get("/api/paper/manual/scan-entry?symbol=AAA&cursor_date=2020-01-15", headers=_headers())
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["entry_bar"]["date"] == "2020-01-16" and body["entry_bar"]["open"] == 115.0
    assert len(body["history_rows"]) == 15
    assert body["history_rows"][-1]["date"] == "2020-01-15"
    assert client.get("/api/paper/manual/scan-entry?symbol=AAA&cursor_date=bad",
                      headers=_headers()).status_code == 422
    assert client.get("/api/paper/manual/scan-entry?symbol=AAA&cursor_date=2020-01-15").status_code == 401


def test_journal_dedupe(client, tmp_path, monkeypatch):
    from agent_core.server import paper_routes
    monkeypatch.setattr(paper_routes, "_MANUAL_JOURNAL", tmp_path / "journal.csv")
    row = {"symbol": "AAA", "pattern": "P1", "decision": "take", "entry": 100.0,
           "invalidation": 95.0, "target": 110.0, "size_shares": 10, "risk_inr": 50,
           "thesis": "manual test"}
    first = client.post("/api/paper/manual/journal", headers=_headers(), json=row)
    second = client.post("/api/paper/manual/journal", headers=_headers(), json=row)
    assert first.status_code == 200 and second.status_code == 200
    assert second.json().get("deduped") is True
    listed = client.get("/api/paper/manual/journal", headers=_headers()).json()["rows"]
    assert len(listed) == 1
    client.post("/api/paper/manual/journal", headers=_headers(), json={**row, "thesis": "different"})
    assert len(client.get("/api/paper/manual/journal", headers=_headers()).json()["rows"]) == 2
    client.post("/api/paper/manual/journal", headers=_headers(), json={**row, "run_id": "run-x"})
    rows = client.get("/api/paper/manual/journal", headers=_headers()).json()["rows"]
    assert len(rows) == 3
    assert any("[run:run-x]" in str(r.get("thesis")) for r in rows)
    # O7: labels never enter the journal; they go to /manual/label
    for extra in ({"run_id": "run-y", "label": "approve"}, {"label": "approve"}):
        bad = client.post("/api/paper/manual/journal", headers=_headers(),
                          json={**row, **extra})
        assert bad.status_code == 422


def test_label_endpoint_blind_hash_chain(client, tmp_path, monkeypatch):
    from datetime import date
    from agent_core.server import paper_routes
    labels = tmp_path / "labels.jsonl"
    manifest = tmp_path / "manifest.json"
    monkeypatch.setenv("PIE_MANUAL_LABELS", str(labels))
    monkeypatch.setenv("PIE_MANUAL_MANIFEST", str(manifest))
    monkeypatch.setenv("PIE_MANUAL_MANIFEST_DIR", str(tmp_path / "manifests"))
    today = date.today().isoformat()

    class _Con:
        def execute(self, *a): return self
        def fetchone(self): return (today,)
        def close(self): pass

    monkeypatch.setattr(paper_routes, "_bhav_ro", lambda: _Con())
    base = {"symbol": "AAA", "pattern": "P1_base_breakout", "trigger_date": today,
            "target_pct": 12.0, "breakout_confirmed": None}
    items = {f"AAA|P1|{today}": base,
             f"BBB|P2|{today}": {**base, "symbol": "BBB", "pattern": "P2_bull_flag",
                                 "breakout_confirmed": False},
             f"CCC|P1|{today}": {**base, "symbol": "CCC", "target_pct": 4.0}}
    manifest.write_text(json.dumps({"screen_date": today, "manifest_sha": "abc",
                                    "items": items}))
    body = {"symbol": "AAA", "pattern": "P1", "trigger_date": today,
            "label": "APPROVE", "reason": "clean base"}
    first = client.post("/api/paper/manual/label", headers=_headers(), json=body)
    assert first.status_code == 200, first.text
    row = json.loads(labels.read_text().splitlines()[0])
    assert row["prev_hash"] == "0" * 64 and len(row["entry_hash"]) == 64
    assert client.post("/api/paper/manual/label", headers=_headers(),
                       json=body).status_code == 409
    assert client.post("/api/paper/manual/label", headers=_headers(),
                       json={**body, "symbol": "BBB", "pattern": "P2",
                             "label": "REJECT"}).status_code == 422
    assert client.post("/api/paper/manual/label", headers=_headers(),
                       json={**body, "symbol": "CCC", "label": "REJECT"}).status_code == 422
    assert client.post("/api/paper/manual/label", headers=_headers(),
                       json={**body, "label": "MAYBE"}).status_code == 422


def test_candidates_blind_until_labelled(client, tmp_path, monkeypatch):
    from agent_core.server import paper_routes
    cand = tmp_path / "cands.json"
    cand.write_text(json.dumps([{"symbol": "AAA", "pattern": "P1_base_breakout",
                                 "trigger_date": "2026-12-23", "quality_score": 90,
                                 "filter_v1": {"verdict": "PASS"},
                                 "filter_verdict": "PASS", "filter_reasons": []}]))
    labels = tmp_path / "labels.jsonl"
    monkeypatch.setattr(paper_routes, "_MANUAL_CANDIDATES", cand)
    monkeypatch.setenv("PIE_MANUAL_LABELS", str(labels))
    out = client.get("/api/paper/manual/candidates", headers=_headers()).json()["items"][0]
    assert out["blind"] is True and "quality_score" not in out and "filter_v1" not in out
    labels.write_text(json.dumps({"key": "AAA|P1|2026-12-23", "label": "APPROVE"}) + "\n")
    out = client.get("/api/paper/manual/candidates", headers=_headers()).json()["items"][0]
    assert out["quality_score"] == 90 and out["filter_v1"] == {"verdict": "PASS"}


def test_pattern_token_does_not_merge_p1_family():
    from agent_core.server.paper_routes import _pattern_token
    assert _pattern_token("P1_base_breakout") == "P1"
    assert _pattern_token("P10_morning_star") == "P10"
    assert _pattern_token("p13") == "P13"
    assert _pattern_token(None) == ""


def test_scan_replace_core_enforces_floors_and_pass():
    from agent_core.server.paper_routes import _scan_replace_core
    items = [{"symbol": "A", "target_pct": 9, "pass": False},
             {"symbol": "B", "target_pct": 9, "pass": True}]
    out = _scan_replace_core(items)
    assert out["found"] and out["symbol"] == "B" and out["floor"] == 8
    assert _scan_replace_core([{"symbol": "C", "target_pct": 4, "pass": True}])["floor"] == 3
    assert not _scan_replace_core([{"symbol": "D", "target_pct": 9, "pass": False}])["found"]


def test_toon_encode_endpoint(client):
    r = client.post("/api/paper/manual/toon", headers=_headers(),
                    json={"data": {"users": [{"id": 1, "name": "Ada"}]}})
    assert r.status_code == 200, r.text
    assert "users[1]{id,name}:" in r.json()["toon"]


def test_scan_replace_pool_keeps_p1_and_p10_distinct(client, tmp_path, monkeypatch):
    from agent_core.server import paper_routes
    monkeypatch.setenv("PIE_FILTER_DUMP_MD", str(tmp_path / "dump.md"))

    class _Cur(list):
        def fetchall(self): return list(self)
        def fetchone(self): return self[0] if self else None

    class _Con:
        def execute(self, sql, params=()):
            if "DISTINCT date" in sql:
                return _Cur([("2026-01-05",), ("2026-01-02",)])
            if "SELECT open FROM" in sql:
                return _Cur([(100.0,)])
            if "SELECT date FROM" in sql:
                return _Cur([("2026-01-05",)])
            return _Cur([("2026-01-02", 100, 101, 99, 100, 1000, 50.0, 1000.0)] * 30)

        def close(self):
            pass

    def _fake_timeline(path, day):
        return {"events": [
            {"symbol": "AAA", "pattern": "P10", "state": "triggered", "date": day,
             "target_pct": 12.0, "invalidation": 95, "target": 120, "close": 100},
            {"symbol": "BBB", "pattern": "P1", "state": "triggered", "date": day,
             "target_pct": 12.0, "invalidation": 95, "target": 120, "close": 100}]}

    monkeypatch.setattr(paper_routes, "_bhav_ro", lambda: _Con())
    monkeypatch.setattr(paper_routes, "_timeline_lazy_query", _fake_timeline)
    r = client.post("/api/paper/manual/scan-replace", headers=_headers(), json={
        "cursor_date": "2026-01-05", "sleeve": 16666.67,
        "enabled_patterns": ["P1"], "universe": "all", "slot": 0})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["funnel"]["total"] == 2      # two P1 events (one per session), no P10
    assert body.get("symbol") != "AAA"


def test_replay_export_endpoint(client, monkeypatch):
    from agent_core.server import paper_routes

    class _Con:
        def execute(self, sql, params=()):
            return [("2026-01-02", 100, 101, 99, 100, 1000, 900.0, 55.0),
                    ("2026-01-05", 103, 111, 102, 109, 1200, 1100.0, 60.0)]

        def close(self):
            pass

    monkeypatch.setattr(paper_routes, "_bhav_ro", lambda: _Con())
    r = client.post("/api/paper/manual/replay/export", headers=_headers(), json={
        "format": "json", "from_session": 1, "to_session": 2,
        "calendar": ["2026-01-02", "2026-01-05"],
        "positions": [{"symbol": "AAA", "pattern": "P1_base_breakout",
                       "entry_date": "2026-01-02", "entry_price": 100,
                       "invalidation": 95, "target": 110, "_qty": 10}],
        "fwd_history": {"2026-01-05": [{"symbol": "AAA", "gain_pct": 3.2,
                                       "trigger_date": "2026-01-02"}]},
        "patterns": ["P1"], "universe": "n500", "include_ohlcv": True, "x_pct": 5})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["n_trades"] == 1 and body["format"] == "json"
    payload = json.loads(body["text"])
    assert payload["lookahead_bars"][0]["bars"][0]["turnover"] == 900.0


def test_replay_state_endpoint(client, monkeypatch):
    from agent_core.server import paper_routes

    class _Con:
        def execute(self, sql, params=()):
            if "DISTINCT date" in sql:
                return [("2026-01-02",), ("2026-01-05",)]
            return [("2026-01-02", 100, 101, 99, 100),
                    ("2026-01-05", 103, 111, 102, 109)]

        def close(self):
            pass

    monkeypatch.setattr(paper_routes, "_bhav_ro", lambda: _Con())
    r = client.post("/api/paper/manual/replay/state", headers=_headers(), json={
        "cursor_date": "2026-01-05",
        "positions": [{"symbol": "AAA", "entry_date": "2026-01-02", "entry_price": 100,
                       "invalidation": 95, "target": 110, "_qty": 10}],
        "booked": {}})
    assert r.status_code == 200, r.text
    row = r.json()["rows"][0]
    assert row["status"] == "TARGET_HIT" and row["qty"] == 10
    assert row["days"] == 1 and row["pct_target"] == 100
    acts = r.json()["actions"]
    assert acts["closed"][0]["symbol"] == "AAA"
    assert acts["free_slots"] == [1, 2]   # slot 0 awaits its replacement
