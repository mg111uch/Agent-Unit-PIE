"""Preregistration + tiny-fixture run tests for filter_backtest."""

import json
import os
import sqlite3
import subprocess
import sys
from datetime import date, timedelta

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from data.nse_bhav import SCHEMA  # noqa: E402
from research.filter_backtest import build_prereg, verify_prereg  # noqa: E402
from research.filter_v1 import evaluate_filter  # noqa: E402


def _days(start, n):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _fixture(tmp_path):
    db = tmp_path / "bhav.db"
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    days = _days(date(2026, 1, 1), 45)
    closes = [100.0] * 45
    closes[40] = 125.0  # pop after trigger for one winner
    for i, day in enumerate(days):
        o = h = l = c = closes[i]
        if i == 30:
            o, h, l, c = 100.0, 104.0, 100.0, 103.0  # P1-ish trigger bar
        if i == 40:
            o, h, l, c = 101.0, 126.0, 100.0, 125.0
        con.execute(
            "INSERT INTO bhav_eq VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            ("AAA", "EQ", day, None, o, h, l, c, None, 3000.0 if i == 30 else 1000.0,
             1000.0, None, None, 60.0))
    con.commit()
    con.close()
    tl = tmp_path / "tl.json"
    tl.write_text(json.dumps([
        {"symbol": "AAA", "pattern": "P1", "state": "triggered", "date": days[30],
         "close": 103.0, "invalidation": 101.0, "target": 105.0, "level": 101.0,
         "target_pct": 10.0},
        {"symbol": "AAA", "pattern": "P1", "state": "forming", "date": days[30],
         "close": 103.0, "invalidation": 101.0, "target": 105.0, "level": 101.0,
         "target_pct": 10.0},
    ]))
    return str(tl), str(db)


def test_prereg_sha_and_tamper_refusal(tmp_path):
    prereg = build_prereg()
    assert verify_prereg(prereg) == []
    tampered = json.loads(json.dumps(prereg))
    tampered["thresholds_snapshot"]["NET_RR_MIN"] = 9.9
    assert verify_prereg(tampered)


def test_gates_v1_excludes_v2_reasons():
    import pandas as pd
    n = 38
    df = pd.DataFrame({
        "symbol": ["AAA"] * n, "date": pd.bdate_range("2026-01-01", periods=n),
        "open": [112.5] * n, "high": [113.5] * n, "low": [111.0] * n,
        "close": [113.0] * n, "qty": [1800.0] * n,
        "turnover_lacs": [1000.0] * n, "deliv_per": [21.6] * n,
    })
    cand = {"trigger_date": df["date"].iloc[-1].strftime("%Y-%m-%d"),
            "invalidation": 110.5, "target": 129.0, "level": 111.33}
    v2 = evaluate_filter(df, cand, gates="v2")
    v1 = evaluate_filter(df, cand, gates="v1")
    assert "N6_CHURN" in v2["reasons"] and "N5_MARGINAL" in v2["reasons"]
    assert "N6_CHURN" not in v1["reasons"] and "N5_MARGINAL" not in v1["reasons"]
    with pytest.raises(ValueError):
        evaluate_filter(df, cand, gates="v4")


def test_run_appends_trial_line(tmp_path):
    tl, db = _fixture(tmp_path)
    prereg_path = tmp_path / "prereg.json"
    trials_path = tmp_path / "trials.jsonl"
    script = os.path.join(os.path.dirname(__file__), "..", "research", "filter_backtest.py")
    env = {**os.environ, "PYTHONPATH": os.path.join(os.path.dirname(__file__), "..")}
    r = subprocess.run([sys.executable, script, "--prereg", str(prereg_path),
                        "--trials", str(trials_path), "--timeline", tl, "--db", db,
                        "preregister"], capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    r = subprocess.run([sys.executable, script, "--prereg", str(prereg_path),
                        "--trials", str(trials_path), "--timeline", tl, "--db", db,
                        "run"], capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    line = json.loads(trials_path.read_text().strip().splitlines()[-1])
    assert set(line["arms"]) == {"none", "v1", "v2", "v2_profiles"}
    for arm_stats in line["arms"].values():
        for key in ("n_closed", "expectancy_net46_bps", "median_net46_bps", "hit_rate", "avg_R_gross"):
            assert key in arm_stats
    # tamper -> refusal, no append
    prereg = json.loads(prereg_path.read_text())
    prereg["thresholds_snapshot"]["NET_RR_MIN"] = 9.9
    prereg_path.write_text(json.dumps(prereg))
    before = trials_path.read_text()
    r = subprocess.run([sys.executable, script, "--prereg", str(prereg_path),
                        "--trials", str(trials_path), "--timeline", tl, "--db", db,
                        "run"], capture_output=True, text=True, env=env)
    assert r.returncode == 2
    assert trials_path.read_text() == before
