"""Tests for scripts/dev/evening_loop.py (pure helpers + injected run paths)."""

import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))

import evening_loop as el  # noqa: E402


@pytest.fixture(autouse=True)
def _stub_bulk_fetch(monkeypatch):
    """Never hit NSE or write snapshots from tests (step 3b)."""
    monkeypatch.setattr(el, "bulk_fetch", lambda: {"ok": True, "stub": True})


def test_is_fresh_weekend_and_tolerance():
    assert el.is_fresh("2026-12-18", date(2026, 12, 20))  # Sunday: last weekday is Friday
    assert el.is_fresh("2026-12-15", date(2026, 12, 18))
    assert not el.is_fresh("2026-12-10", date(2026, 12, 18))
    assert not el.is_fresh(None, date(2026, 12, 18))
    assert not el.is_fresh("not-a-date", date(2026, 12, 18))


def test_plan_already_stepped():
    out = el.plan("2026-12-18", date(2026, 12, 20), {"last_stepped_date": "2026-12-18"})
    assert out["fresh"] is True
    assert out["already_stepped"] is True
    assert el.plan("2026-12-18", date(2026, 12, 20), {})["already_stepped"] is False


def test_run_refuses_when_stale(tmp_path, monkeypatch):
    monkeypatch.setattr(el, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setattr(el, "RECEIPT_PATH", tmp_path / "receipt.jsonl")
    stepped, backfilled = [], []
    rc = el.run(str(tmp_path / "b.db"), str(tmp_path / "m.db"), today=date(2026, 12, 20),
                max_date_fn=lambda db: "2026-12-01",
                next_day_fn=lambda *a, **k: stepped.append(1),
                backfill_fn=lambda *a, **k: backfilled.append(1))
    assert rc == 2
    assert stepped == []
    assert not (tmp_path / "receipt.jsonl").exists()


def test_run_skips_when_already_stepped(tmp_path, monkeypatch):
    state = tmp_path / "state.json"
    state.write_text('{"last_stepped_date": "2026-12-18"}')
    monkeypatch.setattr(el, "STATE_PATH", state)
    monkeypatch.setattr(el, "RECEIPT_PATH", tmp_path / "receipt.jsonl")
    stepped = []
    rc = el.run(str(tmp_path / "b.db"), str(tmp_path / "m.db"), today=date(2026, 12, 20),
                max_date_fn=lambda db: "2026-12-18",
                next_day_fn=lambda *a, **k: stepped.append(1),
                backfill_fn=lambda *a, **k: None)
    assert rc == 0
    assert stepped == []  # idempotent: already stepped for this trading date
    assert (tmp_path / "receipt.jsonl").exists()


def test_run_steps_once_and_writes_state(tmp_path, monkeypatch):
    monkeypatch.setattr(el, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setattr(el, "RECEIPT_PATH", tmp_path / "receipt.jsonl")
    stepped = []
    rc = el.run(str(tmp_path / "b.db"), str(tmp_path / "m.db"), today=date(2026, 12, 20),
                max_date_fn=lambda db: "2026-12-18",
                next_day_fn=lambda *a, **k: stepped.append(1),
                backfill_fn=lambda *a, **k: None)
    assert rc == 0 and stepped == [1]
    assert '"last_stepped_date": "2026-12-18"' in (tmp_path / "state.json").read_text()


def test_dry_run_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(el, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setattr(el, "RECEIPT_PATH", tmp_path / "receipt.jsonl")
    stepped, backfilled = [], []
    rc = el.run(str(tmp_path / "b.db"), str(tmp_path / "m.db"), today=date(2026, 12, 20),
                dry_run=True, max_date_fn=lambda db: "2026-12-18",
                next_day_fn=lambda *a, **k: stepped.append(1),
                backfill_fn=lambda *a, **k: backfilled.append(1))
    assert rc == 0
    assert stepped == [] and backfilled == []
    assert not (tmp_path / "state.json").exists()
    assert not (tmp_path / "receipt.jsonl").exists()


def test_bulk_fetch_hook_records_summary(tmp_path, monkeypatch):
    monkeypatch.setattr(el, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setattr(el, "RECEIPT_PATH", tmp_path / "receipt.jsonl")
    calls = []

    def fake():
        calls.append(1)
        return {"ok": True, "date": "2026-12-18", "bulk_rows": 3, "block_rows": 0}

    rc = el.run(str(tmp_path / "b.db"), str(tmp_path / "m.db"), today=date(2026, 12, 20),
                max_date_fn=lambda db: "2026-12-18",
                next_day_fn=lambda *a, **k: None, backfill_fn=lambda *a, **k: None,
                bulk_fetch_fn=fake)
    assert rc == 0 and calls == [1]
    receipt = json.loads((tmp_path / "receipt.jsonl").read_text().splitlines()[-1])
    assert receipt["actions"]["bulk_fetch"]["date"] == "2026-12-18"


def test_bulk_fetch_hook_error_never_blocks(tmp_path, monkeypatch):
    monkeypatch.setattr(el, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setattr(el, "RECEIPT_PATH", tmp_path / "receipt.jsonl")

    def boom():
        raise RuntimeError("nse down")

    rc = el.run(str(tmp_path / "b.db"), str(tmp_path / "m.db"), today=date(2026, 12, 20),
                max_date_fn=lambda db: "2026-12-18",
                next_day_fn=lambda *a, **k: None, backfill_fn=lambda *a, **k: None,
                bulk_fetch_fn=boom)
    assert rc == 0
    receipt = json.loads((tmp_path / "receipt.jsonl").read_text().splitlines()[-1])
    assert receipt["actions"]["bulk_fetch_error"] == "RuntimeError: nse down"
    assert receipt["actions"]["stepped"] is True


def test_dry_run_would_list_includes_bulk(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(el, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setattr(el, "RECEIPT_PATH", tmp_path / "receipt.jsonl")
    calls = []
    rc = el.run(str(tmp_path / "b.db"), str(tmp_path / "m.db"), today=date(2026, 12, 20),
                dry_run=True, max_date_fn=lambda db: "2026-12-18",
                next_day_fn=lambda *a, **k: None, backfill_fn=lambda *a, **k: None,
                bulk_fetch_fn=lambda: calls.append(1))
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert "fetch bulk/block snapshots" in out["would"]
    assert calls == []  # dry-run never fetches or writes snapshots
