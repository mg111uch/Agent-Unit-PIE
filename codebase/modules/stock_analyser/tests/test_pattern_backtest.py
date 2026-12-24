"""Frozen-spec tests for research.pattern_backtest (synthetic series, no DB)."""

import json
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from research.pattern_backtest import (  # noqa: E402
    build_trades, entry_skip, placebo_means, require_prereg, scan_symbol_p1,
    scan_symbol_p5, simulate_trade, twin_targets, write_prereg,
)


def arrays(n, **overrides):
    base = {
        "open": np.full(n, 100.0), "high": np.full(n, 101.0), "low": np.full(n, 99.0),
        "close": np.full(n, 100.0), "qty": np.full(n, 1000.0), "turnover": np.full(n, 1000.0),
    }
    base.update({k: np.asarray(v, dtype=float) for k, v in overrides.items()})
    return base


def scan_p1(a):
    return scan_symbol_p1(a["open"], a["high"], a["low"], a["close"], a["qty"], a["turnover"])


def scan_p5(a):
    return scan_symbol_p5(a["open"], a["high"], a["low"], a["close"], a["qty"], a["turnover"])


def test_p1_breakout_at_exact_idx():
    a = arrays(64)
    a["close"][60] = 103
    a["high"][60] = 104
    a["qty"][60] = 3000
    events = scan_p1(a)
    assert [e["idx"] for e in events] == [60]
    assert events[0]["entry_idx"] == 61
    assert events[0]["target"] == pytest.approx(103 + (101 - 99))
    assert events[0]["invalidation"] == pytest.approx(101)


def test_p1_rejects_wide_range():
    a = arrays(64)
    a["high"][:60] = 108
    a["low"][:60] = 93
    a["close"][60] = 110
    a["high"][60] = 111
    a["qty"][60] = 3000
    assert scan_p1(a) == []


def test_p1_rejects_low_volume():
    a = arrays(64)
    a["close"][60] = 103
    a["high"][60] = 104
    a["qty"][60] = 1200  # 1.2x the 20d average
    assert scan_p1(a) == []


def test_p5_confirms_with_no_fill():
    a = arrays(70)
    a["open"][60], a["close"][60], a["high"][60], a["low"][60] = 103, 103.5, 104, 102.5
    a["low"][61], a["low"][62] = 102, 102
    events = scan_p5(a)
    assert [e["idx"] for e in events] == [60]
    assert events[0]["entry_idx"] == 63
    assert events[0]["invalidation"] == pytest.approx(100)
    assert events[0]["target"] == pytest.approx(104 + 3)


def test_p5_rejects_filled_gap():
    a = arrays(70)
    a["open"][60], a["close"][60], a["high"][60], a["low"][60] = 103, 103.5, 104, 102.5
    a["low"][62] = 99  # fill before confirmation
    assert scan_p5(a) == []


def bars(ohlc):
    o, h, l, c = zip(*ohlc)
    return {"open": np.array(o, float), "high": np.array(h, float),
            "low": np.array(l, float), "close": np.array(c, float)}


def test_simulate_target_hit():
    sim = simulate_trade(bars([(100, 102, 99, 101), (103, 111, 102, 109)]), 0, 100, 110, 95)
    assert (sim["reason"], sim["exit"], sim["exit_idx"]) == ("target", 110, 1)
    assert sim["MAE_pct"] == pytest.approx(-0.01)
    assert sim["MFE_pct"] == pytest.approx(0.11)


def test_simulate_invalidation_close():
    sim = simulate_trade(bars([(100, 101, 98, 98), (96, 97, 94, 94)]), 0, 100, 120, 95)
    assert (sim["reason"], sim["exit"]) == ("invalidation", 94)


def test_simulate_gap_through_open():
    sim = simulate_trade(bars([(100, 101, 99, 99), (90, 91, 89, 90)]), 0, 100, 120, 95)
    assert (sim["reason"], sim["exit"]) == ("gap_invalidation", 90)


def test_simulate_time_stop_15th():
    flat = [(100, 101, 99, 100)] + [(100, 100, 100, 100)] * 15
    sim = simulate_trade(bars(flat), 0, 100, 130, 90)
    assert (sim["reason"], sim["exit_idx"]) == ("time_stop", 14)


def test_entry_skips():
    assert entry_skip(111, 110, 95, 0, 10) == "target_already_exceeded"
    assert entry_skip(94, 120, 95, 0, 10) == "entry_below_invalidation"
    assert entry_skip(100, 120, 95, 9, 10) == "no_bars_after_entry"
    assert entry_skip(100, 120, 95, 0, 10) is None


def test_twin_geometry_preserves_pct_distances():
    target, invalidation = twin_targets(100, 110, 95, 50)
    assert target == pytest.approx(55)
    assert invalidation == pytest.approx(47.5)
    assert (target - 50) / 50 == pytest.approx((110 - 100) / 100)


def test_placebo_deterministic_with_seed():
    b = {"open": np.array([10.0, 10, 10, 10]), "high": np.array([10.0, 11, 10, 10]),
         "low": np.array([9.0, 9, 9, 9]), "close": np.array([10.0, 10, 10, 10])}
    trade = {"symbol": "X", "entry": 10, "target": 11, "invalidation": 9}
    first = placebo_means([trade], {"X": b}, {"X": [0, 1, 2]}, seed=7, iterations=5)
    second = placebo_means([trade], {"X": b}, {"X": [0, 1, 2]}, seed=7, iterations=5)
    assert first == second
    assert len(first) == 5


def test_preregister_refuses_mismatch(tmp_path):
    path = tmp_path / "prereg.json"
    assert write_prereg(path)["ok"]
    assert "already registered" in write_prereg(path)["note"]
    path.write_text(json.dumps({"params_sha": "deadbeef", "detector_sha": "deadbeef"}))
    with pytest.raises(SystemExit) as excinfo:
        write_prereg(path)
    assert excinfo.value.code == 2
    with pytest.raises(SystemExit):
        require_prereg(tmp_path / "absent.json")


def test_exclude_artifact_opt_in():
    """O9: a >20% action-like day in the hold window drops the trade only when enabled."""
    n = 40
    bars = {
        "date": np.array([f"2026-01-{i + 1:02d}" for i in range(n)]),
        "open": np.full(n, 100.0), "high": np.full(n, 101.0), "low": np.full(n, 99.0),
        "close": np.full(n, 100.0), "prev_close": np.full(n, 100.0),
    }
    bars["close"][25:] = 150.0                       # split-like jump at index 25
    bars["high"][25:] = 151.0
    bars["low"][25:] = 149.0
    event = {"idx": 20, "entry_idx": 21, "target": 105.0, "invalidation": 95.0}

    kept, skipped = build_trades("P1", "AAA", bars, [event])
    assert len(kept) == 1 and not skipped
    dropped, skipped2 = build_trades("P1", "AAA", bars, [event], exclude_artifact=True)
    assert dropped == [] and skipped2["corp_action_020"] == 1
