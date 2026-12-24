"""Q4 detector fixtures: locks the documented screener/timeline divergences.

These are divergence locks, not alignment tests. The screener
(``manual_screen``) and the timeline (``pattern_timeline``) intentionally use
different P2 trigger windows, and timeline events carry short pattern names
("P1") while ``quality_score`` branches on canonical long names
("P1_base_breakout"). A change that silently "fixes" either difference will
fail here and force an explicit decision.
"""

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from research.manual_screen import detect_p2, quality_score  # noqa: E402
from research.pattern_timeline import _scan_p2  # noqa: E402


def _p2_frame():
    """Single impulse to bar 20 then a tight, monotonically fading flag."""
    closes = [100.0] * 20 + [120.0]
    closes += [119.5 - 0.25 * i for i in range(15)]   # flag bars 21..35, ends as-of
    n = len(closes)
    return pd.DataFrame({
        "symbol": "AAA", "date": pd.bdate_range("2026-01-01", periods=n),
        "open": [c - 0.2 for c in closes], "high": [c + 0.5 for c in closes],
        "low": [c - 0.5 for c in closes], "close": closes,
        "qty": [2000.0] * 21 + [1000.0] * (n - 21),
    })


def test_p2_unbroken_flag_provisional_in_screener_never_triggered_in_timeline():
    df = _p2_frame()
    scr = detect_p2(df, df["date"].iloc[-1])
    assert scr is not None and scr["breakout_confirmed"] is False
    events = _scan_p2("AAA", [str(d)[:10] for d in df["date"]],
                      df["open"].to_numpy(float), df["high"].to_numpy(float),
                      df["low"].to_numpy(float), df["close"].to_numpy(float),
                      df["qty"].to_numpy(float))
    assert not [e for e in events if e["state"] == "triggered"]


def test_quality_score_needs_canonical_pattern_names():
    """Timeline short names fall into the generic branch; ranking changes."""
    df = _p2_frame()
    cand = {"close": 120.0, "base_range_pct": 0.05, "vol_ratio": 2.0,
            "invalidation": 110.0, "target": 140.0}
    long_name = quality_score({**cand, "pattern": "P1_base_breakout"}, df, rs_pct=50)
    short_name = quality_score({**cand, "pattern": "P1"}, df, rs_pct=50)
    assert long_name != short_name


def test_gate_modes_none_and_neg():
    from research.filter_v1 import evaluate_filter
    df = _p2_frame()
    cand = {"pattern": "P2", "trigger_date": str(df["date"].iloc[-1])[:10],
            "close": 119.0, "invalidation": 112.0, "target": 130.0, "level": 118.0}
    none = evaluate_filter(df, cand, asof=df["date"].iloc[-1], gates="none")
    assert none["verdict"] == "PASS" and none["reasons"] == []
    neg = evaluate_filter(df, cand, asof=df["date"].iloc[-1], gates="neg")
    assert all(r.startswith("N") for r in neg["reasons"])
