"""Fixtures locking the Python replay engine to the JS behaviour it replaces."""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from research.replay_engine import (  # noqa: E402
    compute_position, risk_capped_qty, roundtrip_cost,
)

D0, D1, D2 = "2026-01-02", "2026-01-05", "2026-01-06"
BARS = [
    {"date": D0, "open": 100, "high": 101, "low": 99, "close": 100},
    {"date": D1, "open": 103, "high": 111, "low": 102, "close": 109},
    {"date": D2, "open": 100, "high": 105, "low": 95, "close": 96},
]


def _pos(entry=100, inv=95, target=110, entry_date=D0):
    return {"entry_date": entry_date, "entry_price": entry, "invalidation": inv,
            "target": target}


def test_pending_before_entry():
    out = compute_position(_pos(), BARS, "2025-12-31")
    assert out["status"] == "PENDING_ENTRY" and out["sessions_held"] == 0


def test_open_position_marks_and_distances():
    out = compute_position(_pos(target=130), BARS, D1)
    assert out["status"] == "OPEN" and out["now_price"] == 109
    assert out["gross"] == pytest.approx(9) and out["net"] == pytest.approx(8.54)
    assert round(out["dist_inv"], 2) == 12.84 and round(out["dist_target"], 2) == 19.27
    assert out["sessions_held"] == 2


def test_target_hit_sticks_after_exit():
    out = compute_position(_pos(), BARS, D1)
    assert out["status"] == "TARGET_HIT" and out["exit"]["reason"] == "target"
    assert out["now_price"] == 110 and out["gross"] == pytest.approx(10)
    later = compute_position(_pos(), BARS, D2)
    assert later["status"] == "TARGET_HIT" and later["exit"]["date"] == D1


def test_gap_invalidation_uses_open():
    out = compute_position(_pos(target=120), BARS + [
        {"date": "2026-01-07", "open": 90, "high": 91, "low": 89, "close": 90}],
        "2026-01-07")
    assert out["status"] == "INVALIDATED" and out["exit"]["reason"] == "gap_invalidation"
    assert out["now_price"] == 90


def test_time_stop_at_15th_session():
    bars = [{"date": f"2026-02-{i + 1:02d}", "open": 100, "high": 101,
             "low": 99, "close": 100} for i in range(20)]
    out = compute_position(_pos(inv=90, target=120, entry_date=bars[0]["date"]),
                           bars, bars[-1]["date"])
    assert out["status"] == "TIME_STOP" and out["exit"]["date"] == bars[14]["date"]
    # mirrors the JS: sessions_held counts up to the cursor, not the exit
    assert out["sessions_held"] == 20


def test_roundtrip_cost_formula():
    assert roundtrip_cost(0) == 0
    assert roundtrip_cost(10000) == 46.29
    assert roundtrip_cost(50000) > roundtrip_cost(10000)


def test_risk_capped_qty():
    assert risk_capped_qty(16666.67, 100, 90) == 50      # risk binds
    assert risk_capped_qty(16666.67, 1000, 990) == 16    # sleeve binds
    assert risk_capped_qty(16666.67, 100, 100) == 166    # no stop distance


def test_replay_actions_closed_retry_and_slots():
    from research.replay_engine import replay_actions
    positions = [
        {"symbol": "AAA", "entry_date": D0, "entry_price": 100, "invalidation": 95,
         "target": 110, "_slot": 0},
        {"symbol": "BBB", "entry_date": D0, "entry_price": 100, "invalidation": 95,
         "target": 130, "_slot": 1},
    ]
    bars = {"AAA": BARS, "BBB": BARS}
    out = replay_actions(positions, {}, bars, D1, [D0, D1, D2])
    assert [a["symbol"] for a in out["closed"]] == ["AAA"]
    assert out["free_slots"] == [2]        # slot 0 awaits its replacement, 1 is active
    key = "0|AAA|" + D1
    out2 = replay_actions(positions, {}, bars, D2, [D0, D1, D2],
                          replaced_for=out["replaced_for"] + [key],
                          replace_retry=out["replace_retry"])
    assert out2["closed"][0]["retry"] is True
    out3 = replay_actions(positions, {}, bars, D2, [D0, D1, D2],
                          replaced_for=out["replaced_for"] + [key],
                          replace_retry=out2["replace_retry"])
    assert out3["closed"] == []


def test_replay_export_payload():
    from research.replay_engine import replay_export
    positions = [{"symbol": "AAA", "pattern": "P1_base_breakout", "entry_date": D0,
                  "entry_price": 100, "invalidation": 95, "target": 110, "_qty": 10}]
    fwd = {D1: [{"symbol": "AAA", "gain_pct": 3.2, "trigger_date": D0}]}
    out = replay_export(positions, {}, {"AAA": BARS}, fwd, [D0, D1, D2], 1, 3,
                        ["P1"], "n500", include_ohlcv=True, x_pct=5, generated_at="T")
    assert out["window"]["start"] == D0 and out["window"]["end"] == D2
    assert out["patterns"] == ["P1"] and out["generated_at"] == "T"
    assert out["trades"][0]["status"] == "TARGET_HIT"
    assert out["trades"][0]["pnl"] == 82
    assert out["steps"][1]["lookahead"] == [{"symbol": "AAA", "gain_pct": 3.2}]
    assert out["lookahead_bars"][0]["symbol"] == "AAA"
    assert len(out["lookahead_bars"][0]["bars"]) == 1
    assert "definitions" in out


def test_replay_view_rows_capital_and_days():
    from research.replay_engine import replay_view
    calendar = [D0, D1, D2, "2026-01-07"]
    bars = {"AAA": BARS, "BBB": BARS}
    positions = [
        {"symbol": "AAA", "pattern": "P1_base_breakout", "entry_date": D0,
         "entry_price": 100, "invalidation": 95, "target": 110, "_qty": 10},
        {"symbol": "BBB", "pattern": "P5_gap_continuation", "entry_date": D0,
         "entry_price": 100, "invalidation": 95, "target": 130, "_qty": 10},
    ]
    vm = replay_view(positions, {"BBB": {"date": D2, "price": 105}}, bars, D1, calendar)
    assert vm["outcomes"] == {"TARGET_HIT": 1, "BOOKED": 1}
    aaa, bbb = vm["rows"]
    assert aaa["status"] == "TARGET_HIT" and aaa["days"] == 1
    assert aaa["qty"] == 10 and aaa["pct_target"] == 100
    assert bbb["status"] == "BOOKED" and bbb["now_price"] == 105
    assert bbb["can_book"] is False
    assert bbb["gross"] == pytest.approx(5) and bbb["days"] == 2
    assert vm["charges_total"] == pytest.approx(36.24)
    assert vm["mtm_total"] == pytest.approx(150)
    assert vm["capital_now"] == pytest.approx(50113.76)
