"""O8 golden parity vectors for the stock filter paths (Python/server).

JS parity is by construction: ``paper_replace.js`` no longer re-implements the
filter -- it posts to ``/api/paper/manual/scan-replace`` and the server runs
``filter_v1.evaluate_filter``, so the server stays authoritative and there is no
JS mirror to drift. These vectors lock the Python paths shared by the screener,
the timeline and the server scan. No frontend test is added (project policy:
no frontend/Playwright tests).
"""

import math
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from research.filter_v1 import PATTERN_PROFILES, evaluate_filter, pattern_of  # noqa: E402
from research.pattern_timeline import _actual_filter  # noqa: E402


def _frame(n=80, symbol="AAA"):
    dates = pd.bdate_range("2026-01-01", periods=n)
    close = pd.Series([100.0 + 0.05 * i + 2 * math.sin(i / 5) for i in range(n)])
    qty = [1200.0] * n
    qty[-4:-1] = [900.0, 900.0, 900.0]     # contracting into the trigger
    qty[-1] = 2200.0                      # expansion on the trigger bar
    return pd.DataFrame({
        "symbol": symbol, "date": dates,
        "open": close - 0.2, "high": close + 0.4, "low": close - 1.0,
        "close": close, "qty": qty,
        "turnover_lacs": [1000.0] * n, "deliv_per": [50.0] * n,
    })


def _cand(df, pattern, **kw):
    last = df.iloc[-1]
    cand = {"symbol": "AAA", "pattern": pattern,
            "trigger_date": last["date"].strftime("%Y-%m-%d"),
            "close": float(last["close"]), "invalidation": float(last["close"] * 0.95),
            "target": float(last["close"] * 1.10), "level": float(last["high"])}
    cand.update(kw)
    return cand


_DF = _frame()
_CLOSE = float(_DF["close"].iloc[-1])


def _p1():
    return _cand(_DF, "P1_base_breakout", base_range_pct=0.05, vol_ratio=2.0,
                 invalidation=_CLOSE * 0.96, target=_CLOSE * 1.15, level=_CLOSE * 0.95)


VECTORS = [
    ("P1-v2", _p1(), "v2", None),
    ("P1-v3", _p1(), "v3", None),
    ("P1-actual", _p1(), "v2", 101.5),
    ("P5-v2", _cand(_DF, "P5_gap_continuation", gap_pct=0.03, gap_ref=98.0), "v2", None),
    ("P2-v2", _cand(_DF, "P2_bull_flag", breakout_confirmed=False), "v2", None),
]


def _run(cand, gates, entry_price, df=None):
    df = _DF if df is None else df
    return evaluate_filter(df, cand, asof=df["date"].iloc[-1], entry_price=entry_price,
                           gates=gates)


def _summary(out):
    return (out["verdict"], out["reasons"], out["entry_basis"], out["profile"])


GOLDEN = {
    "P1-v2": ("PASS", [], "trigger_close", "P1"),
    "P1-v3": ("PASS", [], "trigger_close", "P1"),
    "P1-actual": ("PASS", [], "actual", "P1"),
    "P5-v2": ("REJECT", ["N4_ECONOMICS"], "trigger_close", "P5"),
    "P2-v2": ("REJECT", ["N4_ECONOMICS", "N5_MARGINAL", "A5_CLEARANCE"],
              "trigger_close", "P2"),
}


def test_golden_vectors():
    got = {name: _summary(_run(c, g, e)) for name, c, g, e in VECTORS}
    if GOLDEN is None:
        raise AssertionError(f"fill GOLDEN: {got!r}")
    assert got == GOLDEN


def test_profile_default_matches_explicit_resolution():
    for _, cand, gates, entry in VECTORS:
        direct = _run(cand, gates, entry)
        explicit = evaluate_filter(_DF, cand, asof=_DF["date"].iloc[-1], entry_price=entry,
                                   gates=gates, profile=PATTERN_PROFILES.get(pattern_of(cand), {}))
        assert direct == explicit


def test_v3_extends_v2_only_with_gap_risk():
    for _, cand, _, entry in VECTORS:
        v2 = _run(cand, "v2", entry)
        v3 = _run(cand, "v3", entry)
        assert set(v3["reasons"]) - set(v2["reasons"]) <= {"N7_GAP_RISK"}
        assert set(v3["metrics"]) == set(v2["metrics"])


def test_actual_entry_basis_matches_timeline_path():
    group = pd.concat([_DF, _DF.iloc[[-1]].assign(
        date=_DF["date"].iloc[-1] + pd.Timedelta(days=1), open=101.5)], ignore_index=True)
    trig_idx = len(group) - 2
    event = _cand(_DF, "P1_base_breakout", base_range_pct=0.05, vol_ratio=2.0)
    event["date"] = event["trigger_date"]
    timeline = _actual_filter(group, event, trig_idx)
    direct = evaluate_filter(group, event, asof=event["trigger_date"],
                             entry_price=float(group.iloc[trig_idx + 1]["open"]))
    assert timeline["verdict"] == direct["verdict"]
    assert timeline["reasons"] == direct["reasons"]
    assert timeline["entry_price"] == float(group.iloc[trig_idx + 1]["open"])


def test_missing_delivery_column_does_not_crash():
    df = _DF.drop(columns=["deliv_per"])
    out = evaluate_filter(df, VECTORS[0][1], asof=df["date"].iloc[-1])
    assert out["verdict"] in ("PASS", "REJECT")
    assert out["metrics"]["delivery_trigger_pct"] is None
