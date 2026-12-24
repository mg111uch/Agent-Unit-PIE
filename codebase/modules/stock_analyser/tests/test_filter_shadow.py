"""Equivalence + smoke tests for the fast shadow simulator/report."""

import os
import sqlite3
import sys
from datetime import date, timedelta

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from data.nse_bhav import SCHEMA  # noqa: E402
from research import manual_journal  # noqa: E402
from research.filter_shadow import run_shadow, simulate_event, summarize_outcomes  # noqa: E402


def _days(start, n):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _db(tmp_path, bars_by_symbol):
    db = tmp_path / "bhav.db"
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    for symbol, bars in bars_by_symbol.items():
        for day, o, h, l, c in bars:
            con.execute(
                "INSERT INTO bhav_eq VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (symbol, "EQ", day, None, o, h, l, c, None, 1000.0, 1000.0, None, None, 60.0))
    con.commit()
    con.close()
    return str(db)


def _bars(days, closes, open0=None):
    return [(d, closes[i], closes[i] + 1, closes[i] - 1, closes[i]) for i, d in enumerate(days)]


def _check(tmp_path, bars, event):
    db = _db(tmp_path, {"AAA": bars})
    row = {"symbol": "AAA", "pattern": event["pattern"], "recorded_at": event["date"],
           "decision": "take", "entry": event["close"], "invalidation": event["invalidation"],
           "target": event["target"]}
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        ref = manual_journal.simulate_row(con, row)
    finally:
        con.close()
    fast_bars = [{"date": d, "open": o, "high": h, "low": l, "close": c} for d, o, h, l, c in bars]
    got = simulate_event(fast_bars, event)
    for key in ("status", "sim_entry", "entry_date", "exit_date", "exit_price",
                "exit_reason", "gross_bps", "net_bps", "stress_net_bps", "R_gross"):
        assert got.get(key) == ref.get(key), f"{key}: fast={got.get(key)} ref={ref.get(key)}"
    return got


def test_target_exit_equivalence(tmp_path):
    days = _days(date(2026, 1, 1), 8)
    closes = [100.0] * 5 + [101.0, 130.0, 131.0]
    bars = _bars(days, closes)
    # Entry bar (idx 5) opens at 101 (< target 115) so the following bar's
    # high trip is a plain "target" exit, not a gap_target.
    bars[6] = (days[6], 102.0, 130.0, 101.0, 130.0)
    event = {"symbol": "AAA", "pattern": "P1", "date": days[4], "close": 100.0,
             "invalidation": 98.0, "target": 115.0}
    got = _check(tmp_path, bars, event)
    assert got["status"] == "CLOSED" and got["exit_reason"] == "target"


def test_same_day_invalidation_equivalence(tmp_path):
    days = _days(date(2026, 1, 1), 6)
    bars = _bars(days, [100.0] * 6)
    bars[4] = (days[4], 100.0, 101.0, 99.0, 100.0)  # trigger bar
    bars[5] = (days[5], 100.0, 100.5, 90.0, 92.0)   # entry bar collapses through inv
    event = {"symbol": "AAA", "pattern": "P1", "date": days[4], "close": 100.0,
             "invalidation": 98.95, "target": 120.0}
    got = _check(tmp_path, bars, event)
    assert got["exit_reason"] == "invalidation"


def test_gap_and_time_stop_equivalence(tmp_path):
    days = _days(date(2026, 1, 1), 25)
    event = {"symbol": "AAA", "pattern": "P2", "date": days[2], "close": 100.0,
             "invalidation": 98.0, "target": 110.0}
    # gap_target on entry bar
    bars = _bars(days, [100.0] * 25)
    bars[3] = (days[3], 111.0, 112.0, 110.5, 111.0)
    assert _check(tmp_path, bars, event)["exit_reason"] == "gap_target"
    # flat tape -> time stop at session 15 (fresh tmp subdir: _check writes bhav.db)
    bars2 = _bars(days, [100.0] * 25)
    sub = tmp_path / "second"
    sub.mkdir()
    assert _check(sub, bars2, event)["exit_reason"] == "time_stop"


def test_no_future_bar_and_aggregation(tmp_path):
    days = _days(date(2026, 1, 1), 3)
    bars = _bars(days, [100.0, 100.0, 100.0])
    event = {"symbol": "AAA", "pattern": "P1", "date": days[-1], "close": 100.0,
             "invalidation": 98.0, "target": 110.0}
    got = simulate_event([{"date": d, "open": o, "high": h, "low": l, "close": c} for d, o, h, l, c in bars], event)
    assert got["status"] == "OPEN_PENDING"
    items = [
        {"event": {**event, "filter_verdict": "PASS", "filter_reasons": []},
         "outcome": {"status": "CLOSED", "net_bps": 100.0, "R_gross": 1.0}},
        {"event": {**event, "filter_verdict": "REJECT", "filter_reasons": ["N1_LOCK"]},
         "outcome": {"status": "CLOSED", "net_bps": -200.0, "R_gross": -1.0}},
    ]
    summary = summarize_outcomes(items)
    assert summary["cohorts"]["PASS"]["expectancy_net46_bps"] == 100.0
    assert summary["gates"]["N1_LOCK"]["expectancy_net46_bps"] == -200.0
    assert summary["gates"]["N1_LOCK"]["label"] == "avoided losses prevented"


def test_run_shadow_smoke(tmp_path):
    days = _days(date(2026, 1, 1), 40)
    closes = [100.0] * 40
    closes[31] = 110.0
    bars = _bars(days, closes)
    db = _db(tmp_path, {"AAA": bars})
    import json as _json
    tl = tmp_path / "tl.json"
    tl.write_text(_json.dumps([
        {"symbol": "AAA", "pattern": "P1", "state": "triggered", "date": days[30],
         "close": 100.0, "invalidation": 98.0, "target": 115.0,
         "filter_verdict": "PASS", "filter_reasons": []},
    ]))
    summary, report = run_shadow(str(tl), db)
    assert summary["n_items"] == 1
    assert "Filter false-negative shadow report" in report
    assert "PASS" in report
