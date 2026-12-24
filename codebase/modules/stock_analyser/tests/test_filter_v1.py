"""Filter v1 gate tests: trap rejection, clean pass, chase/economics/freshness, screener attach."""

import os
import sqlite3
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from data.nse_bhav import SCHEMA  # noqa: E402
from research.filter_v1 import evaluate_filter  # noqa: E402


def frame(rows, deliv=None):
    n = len(rows)
    return pd.DataFrame({
        "symbol": ["AAA"] * n,
        "date": pd.bdate_range("2026-01-01", periods=n),
        "open": [r[0] for r in rows], "high": [r[1] for r in rows],
        "low": [r[2] for r in rows], "close": [r[3] for r in rows],
        "qty": [r[4] for r in rows], "turnover_lacs": [r[5] for r in rows],
        "deliv_per": deliv if deliv is not None else [60.0] * n,
    })


def trap_frame():
    rows = [(99, 101, 98, 100, 1000, 1000)] * 10
    price = 100.0
    for _ in range(7):
        price *= 1.045
        rows.append((price, price, price, price, 1000, 1000))  # locked sessions
    rows.append((135, 138, 134, 137, 2000, 1000))
    return frame(rows)


def clean_rows():
    rows = [(99.5, 101, 99, 100, 1000, 1000)] * 20
    for c in [102, 104, 103.5, 106, 108, 107.5, 112, 114, 116]:
        rows.append((c - 0.5, c + 1, c - 1, c, 1000, 1000))
    for c, q in zip([115, 114.5, 114, 113.5, 113, 112.5, 112, 111.5],
                    [1200, 1100, 1000, 900, 800, 700, 650, 600]):
        rows.append((c - 0.5, c + 1, c - 1, c, q, 1000))
    rows.append((112.5, 113.5, 111, 113, 1800, 1000))
    return rows


def clean_frame(extra=0):
    rows = clean_rows() + [(112.5, 114, 112, 113, 1000, 1000)] * extra
    return frame(rows)


def clean_candidate():
    df = clean_frame()
    return {"trigger_date": df["date"].iloc[37].strftime("%Y-%m-%d"),
            "invalidation": 110.5, "target": 129.0}


def test_trap_rejects_lock_and_stretch():
    df = trap_frame()
    out = evaluate_filter(df, {"trigger_date": df["date"].iloc[-1].strftime("%Y-%m-%d"),
                               "invalidation": 130.0, "target": 160.0})
    assert out["verdict"] == "REJECT"
    assert "N1_LOCK" in out["reasons"] and "N2_STRETCH" in out["reasons"]
    assert out["metrics"]["locks_in_10"] >= 2


def test_clean_pass():
    df = clean_frame()
    out = evaluate_filter(df, clean_candidate())
    assert out["verdict"] == "PASS", out
    assert out["reasons"] == []
    assert out["entry_basis"] == "trigger_close"


def test_chase_rejected():
    df = clean_frame()
    out = evaluate_filter(df, clean_candidate(), entry_price=113 * 1.10)
    assert out["verdict"] == "REJECT"
    assert "N3_CHASE" in out["reasons"]


def test_economics_only():
    df = clean_frame()
    cand = {"trigger_date": df["date"].iloc[37].strftime("%Y-%m-%d"),
            "invalidation": 90.0, "target": 115.0}
    out = evaluate_filter(df, cand, entry_price=100.0)
    assert "N4_ECONOMICS" in out["reasons"]
    assert "N3_CHASE" not in out["reasons"]


def test_freshness_rejected():
    df = clean_frame(extra=3)
    out = evaluate_filter(df, clean_candidate(), asof=df["date"].iloc[-1])
    assert "A2_FRESHNESS" in out["reasons"]


def test_screener_attaches_filter(tmp_path, monkeypatch):
    db = tmp_path / "bhav.db"
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    dates = pd.bdate_range(end="2026-06-30", periods=31)
    for symbol, turnover in (("LIQ", 1000.0),):
        for i, day in enumerate(dates):
            breakout = i == 30
            con.execute(
                "INSERT INTO bhav_eq VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (symbol, "EQ", day.strftime("%Y-%m-%d"), None, 100.0,
                 104.0 if breakout else 101.0, 100.0 if breakout else 99.0,
                 103.0 if breakout else 100.0, None, 3000.0 if breakout else 1000.0,
                 turnover, None, None, None))
    con.commit()
    con.close()
    out = manual_screen_screen(str(db), asof="2026-06-30", universe="all")
    assert out
    assert out[0]["filter_verdict"] in ("PASS", "REJECT")
    assert isinstance(out[0]["filter_v1"], dict)
    assert "filter_reasons" in out[0]


def manual_screen_screen(db, asof, universe):
    from research import manual_screen
    return manual_screen.screen(db, asof=asof, universe=universe)


def test_marginal_breakout_rejected():
    cand = clean_candidate()
    cand["level"] = 111.33  # trigger close 113 -> clearance ~1.5%
    out = evaluate_filter(clean_frame(), cand)
    assert out["verdict"] == "REJECT"
    assert "N5_MARGINAL" in out["reasons"]
    assert "A5_CLEARANCE" in out["reasons"]
    assert out["metrics"]["breakout_clearance_pct"] == pytest.approx(1.5, abs=1e-2)


def test_low_delivery_rejected():
    df = clean_frame()
    df.loc[37, "deliv_per"] = 21.6
    cand = clean_candidate()
    cand["level"] = 108.0  # clearance 4.6%, close location 0.8 -> A5 passes
    out = evaluate_filter(df, cand)
    assert "N6_CHURN" in out["reasons"]
    assert out["metrics"]["delivery_trigger_pct"] == 21.6


def test_clearance_pass_no_level_skip():
    out = evaluate_filter(clean_frame(), clean_candidate())
    assert out["verdict"] == "PASS"
    assert "N5_MARGINAL" not in out["reasons"]
    assert out["metrics"]["breakout_clearance_pct"] is None


def test_p4_p5_level_none_skip():
    cand = clean_candidate()
    cand["level"] = None
    out = evaluate_filter(clean_frame(), cand)
    assert "N5_MARGINAL" not in out["reasons"]
    assert "A5_CLEARANCE" not in out["reasons"]
    assert out["metrics"]["breakout_clearance_pct"] is None
    assert out["metrics"]["close_location"] is None


def test_pattern_profile_relaxes_p4_volume_band():
    df = clean_frame()
    df.loc[37, "qty"] = 1000  # vol_ratio ~1.06: below default 1.3, inside P4 [1.0, 4.0]
    p1 = evaluate_filter(df, clean_candidate())
    p4 = evaluate_filter(df, {**clean_candidate(), "pattern": "P4_support_bounce"})
    assert "A4_VOLUME_LIQUIDITY" in p1["reasons"]
    assert "A4_VOLUME_LIQUIDITY" not in p4["reasons"]
    assert p4["profile"] == "P4"


def test_a1_skip_by_profile():
    df = clean_frame()
    df.loc[34:36, "qty"] = 2000  # non-contracting volume: A1 fails by default
    p4 = evaluate_filter(df, {**clean_candidate(), "pattern": "P4_support_bounce"})
    p2 = evaluate_filter(df, {**clean_candidate(), "pattern": "P2_bull_flag"})
    assert "A1_BASE" not in p4["reasons"]
    assert "A1_BASE" in p2["reasons"]


def test_profile_field_names():
    df = clean_frame()
    assert evaluate_filter(df, {**clean_candidate(), "pattern": "P3_double_bottom"})["profile"] == "P3"
    assert evaluate_filter(df, clean_candidate())["profile"] == "default"


def test_gates_v1_skips_v2_only_reasons():
    df = clean_frame()
    df.loc[37, "deliv_per"] = 21.6
    cand = {**clean_candidate(), "level": 111.33}
    v2 = evaluate_filter(df, cand, gates="v2")
    v1 = evaluate_filter(df, cand, gates="v1")
    assert {"N5_MARGINAL", "N6_CHURN", "A5_CLEARANCE"} <= set(v2["reasons"])
    assert not ({"N5_MARGINAL", "N6_CHURN", "A5_CLEARANCE"} & set(v1["reasons"]))


def test_gates_unknown_raises():
    with pytest.raises(ValueError):
        evaluate_filter(clean_frame(), clean_candidate(), gates="v4")


def test_gates_v3_gap_risk_rejects_wide_atr():
    df = clean_frame()
    # Widen the last 5 bars' ranges (~8% ATR) without moving closes.
    for i in range(33, 38):
        df.loc[i, "high"] = 122.0
        df.loc[i, "low"] = 104.0
    # one -9% overnight gap inside the 60-bar window
    df.loc[30, "open"] = 91.0
    cand = clean_candidate()
    v3 = evaluate_filter(df, cand, gates="v3")
    v2 = evaluate_filter(df, cand, gates="v2")
    assert "N7_GAP_RISK" in v3["reasons"]
    assert "N7_GAP_RISK" not in v2["reasons"]
    assert v3["metrics"]["atr14_pct"] is not None and v3["metrics"]["atr14_pct"] > 4.0
    assert v3["metrics"]["worst_gap_60_pct"] is not None and v3["metrics"]["worst_gap_60_pct"] < -5.0


def test_gates_v3_clean_pass_has_no_gap_reason():
    out = evaluate_filter(clean_frame(), clean_candidate(), gates="v3")
    assert out["verdict"] == "PASS", out
    assert "N7_GAP_RISK" not in out["reasons"]
