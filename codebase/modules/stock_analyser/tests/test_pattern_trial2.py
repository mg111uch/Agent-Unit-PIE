"""Trial 2 tests: portfolio slots, risk cap, two-leg cost, bootstrap, prereg, BE stop."""

import json
import os
import random
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from research.pattern_trial2 import (  # noqa: E402
    be_stop_price, bootstrap_lb, params2_sha, portfolio_sim, require_prereg_trial2,
    simulate_trial2, sized_qty, trade_metrics, write_prereg_trial2,
)


def bars(rows):
    return {"date": np.array([r[0] for r in rows]),
            "open": np.array([r[1] for r in rows], float),
            "high": np.array([r[2] for r in rows], float),
            "low": np.array([r[3] for r in rows], float),
            "close": np.array([r[4] for r in rows], float)}


def test_portfolio_slot_contention():
    cands = [{"symbol": s, "entry_date": "2026-01-05", "exit_date": "2026-01-09", "net46": 1.0}
             for s in "ABCDE"]
    taken, skipped = portfolio_sim(cands, random.Random(7))
    assert len(taken) == 3 and skipped == 2
    again, _ = portfolio_sim(cands, random.Random(7))
    assert [t["symbol"] for t in taken] == [t["symbol"] for t in again]


def test_sized_qty_risk_cap():
    sleeve = 50000 / 3
    assert sized_qty(100, 90, sleeve) == 50        # ₹500 / ₹10 stop
    assert sized_qty(100, 95, sleeve) == 100       # ₹500 / ₹5 stop
    assert sized_qty(100, 99.9, sleeve) == 166     # sleeve-bound
    assert sized_qty(100, 90, sleeve, risk_cap=1000) == 100


def test_partial_two_leg_cost_exceeds_single_leg():
    single = trade_metrics(100, 110, None, 10)
    partial = trade_metrics(100, 110, 105, 10)
    assert partial["cost_inr"] > single["cost_inr"]
    assert partial["net46"] < single["net46"]


def test_bootstrap_lb_positive_on_all_positive():
    trades = [{"entry_date": f"2026-01-{i:02d}", "net46": 10.0} for i in range(1, 6)]
    cal = {t["entry_date"]: i for i, t in enumerate(trades)}
    assert bootstrap_lb(trades, cal, reps=200, block=20, seed=7) > 0


def test_prereg_refuses_mismatch(tmp_path):
    path = tmp_path / "p2.json"
    assert write_prereg_trial2(path)["params_sha"] == params2_sha()
    assert write_prereg_trial2(path)["params_sha"] == params2_sha()
    doc = json.loads(path.read_text())
    doc["params_sha"] = "deadbeef"
    path.write_text(json.dumps(doc))
    with pytest.raises(SystemExit):
        write_prereg_trial2(path)
    with pytest.raises(SystemExit):
        require_prereg_trial2(tmp_path / "absent.json")


def test_simulate_breakeven_stop_uses_actual_cost():
    b = bars([
        ("2026-01-01", 100, 106, 99, 105),   # books 50% at +1R (105)
        ("2026-01-02", 105, 106, 99, 100),   # closes below BE stop -> final leg out
    ])
    sim = simulate_trial2(b, 0, 100.0, 200.0, 95.0, 10)
    assert sim["booked_price"] == 105
    assert sim["be_stop"] == pytest.approx(be_stop_price(100, 10))
    assert sim["reason"] == "partial+invalidation"
    assert sim["exit_leg"] == 100.0
    assert sim["exit"] == pytest.approx(0.5 * 105 + 0.5 * 100.0)
