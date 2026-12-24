"""Variant trials (PAPER plan §7): be1r / partial / resistcap / time5 / r2filter."""
from __future__ import annotations

import numpy as np
import pytest

from research.pattern_backtest import simulate_trade
from research.pattern_backtest_variants import build_variant_trades, simulate_variant


def _bars(rows):
    return {"date": np.array([r[0] for r in rows]),
            "open": np.array([r[1] for r in rows], float),
            "high": np.array([r[2] for r in rows], float),
            "low": np.array([r[3] for r in rows], float),
            "close": np.array([r[4] for r in rows], float)}


# entry=100 @idx0, R=5 (inv 95), one_r=105
BE_BARS = _bars([
    ("2020-01-01", 100, 106, 99, 105),    # hits +1R (high 106)
    ("2020-01-02", 104, 104.5, 99, 100),  # close 100 < be-stop 100.46; base inv 95 not hit
    ("2020-01-03", 99, 101, 90, 94),      # base invalidation here
    ("2020-01-06", 93, 95, 92, 94),
])


def test_be1r_exits_at_breakeven_before_full_loss():
    sim = simulate_variant(BE_BARS, 0, 100.0, 120.0, 95.0, "be1r")
    assert sim["exit_idx"] == 1 and sim["exit"] == 100.0 and sim["reason"] == "invalidation"
    base = simulate_trade(BE_BARS, 0, 100.0, 120.0, 95.0)
    assert base["exit_idx"] == 2  # base rides to the real invalidation


def test_partial_blends_half_at_1r():
    bars = _bars([
        ("2020-01-01", 100, 106, 99, 105),
        ("2020-01-02", 106, 121, 105, 120),  # target hit on remainder
    ])
    sim = simulate_variant(bars, 0, 100.0, 120.0, 95.0, "partial")
    assert sim["exit"] == 0.5 * 105 + 0.5 * 120.0
    assert sim["reason"].startswith("partial+")


def test_partial_charges_second_sell_leg():
    bars = _bars([
        ("2020-01-01", 100, 106, 99, 105),   # books 50% at +1R, moves stop
        ("2020-01-02", 104, 104.5, 99, 100), # close < be stop -> final leg exits
    ])
    trades, _ = build_variant_trades("P5", "AAA", bars,
                                     [{"idx": 0, "entry_idx": 0, "target": 120.0,
                                       "invalidation": 95.0}], set(), "partial")
    trade = trades[0]
    assert trade["exit_reason"].startswith("partial+")
    assert trade["net46"] == round(trade["gross_bps"] - 46 - 11.5, 4)
    assert trade["net92"] == round(trade["gross_bps"] - 92 - 11.5, 4)


def test_time5_exits_fifth_session():
    rows = [("2020-01-0%d" % (i + 1), 100, 101, 99, 100) for i in range(8)]
    sim = simulate_variant(_bars(rows), 0, 100.0, 120.0, 95.0, "time5")
    assert sim["exit_idx"] == 4 and sim["reason"] == "time_stop"


def test_base_variant_matches_simulate_trade():
    sim_v = simulate_variant(BE_BARS, 0, 100.0, 120.0, 95.0, "base")
    sim_b = simulate_trade(BE_BARS, 0, 100.0, 120.0, 95.0)
    assert sim_v["exit"] == sim_b["exit"] and sim_v["exit_idx"] == sim_b["exit_idx"]


def _event(idx=60, target=150.0, inv=95.0):
    return {"idx": idx, "entry_idx": idx, "target": target, "invalidation": inv}


def _flat_bars(n=80, base_high=120.0):
    rows = []
    for i in range(n):
        hi = base_high if i == 59 else 110.0
        rows.append((f"2020-{(i // 28) + 1:02d}-{(i % 28) + 1:02d}", 100, hi, 99, 100))
    return _bars(rows)


def test_resistcap_caps_target():
    trades, skipped = build_variant_trades("P1", "AAA", _flat_bars(), [_event()], set(), "resistcap")
    # entry open=100 at idx60; prior 250-bar high = 120 (idx59) -> target capped 120
    assert trades and trades[0]["target"] == 120.0


def test_r2filter_skips_low_reward_risk():
    ev = _event(target=120.0, inv=85.0)  # R = 20/15 = 1.33 < 2
    trades, skipped = build_variant_trades("P5", "AAA", _flat_bars(80, 115.0), [ev], set(), "r2filter")
    assert trades == [] and skipped["r2_filter"] == 1
