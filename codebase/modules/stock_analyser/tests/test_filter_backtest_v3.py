"""v3 gap-risk preregistration + tiny-fixture run tests."""

import json
import os
import sqlite3
import subprocess
import sys
from datetime import date, timedelta


def _days(start, n):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from data.nse_bhav import SCHEMA  # noqa: E402
from research.filter_backtest_v3 import build_prereg, verify_prereg  # noqa: E402


def _fixture(tmp_path):
    db = tmp_path / "bhav.db"
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    days = _days(date(2026, 1, 1), 45)
    closes = [100.0] * 45
    closes[40] = 125.0
    for i, day in enumerate(days):
        o = h = l = c = closes[i]
        if i == 30:
            o, h, l, c = 100.0, 104.0, 100.0, 103.0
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


def test_v3_prereg_sha_and_tamper_refusal():
    prereg = build_prereg()
    assert verify_prereg(prereg) == []
    tampered = json.loads(json.dumps(prereg))
    tampered["gap_thresholds"]["GAP_ATR_PCT_MAX"] = 0.99
    assert verify_prereg(tampered)


def test_v3_run_appends_trial_line(tmp_path):
    tl, db = _fixture(tmp_path)
    prereg_path = tmp_path / "prereg3.json"
    trials_path = tmp_path / "trials3.jsonl"
    script = os.path.join(os.path.dirname(__file__), "..", "research", "filter_backtest_v3.py")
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
    assert set(line["arms"]) == {"v2", "v3"}
    assert "n7_only_rejects" in line
    prereg = json.loads(prereg_path.read_text())
    prereg["gap_thresholds"]["GAP_WORST_60_MAX"] = -0.5
    prereg_path.write_text(json.dumps(prereg))
    before = trials_path.read_text()
    r = subprocess.run([sys.executable, script, "--prereg", str(prereg_path),
                        "--trials", str(trials_path), "--timeline", tl, "--db", db,
                        "run"], capture_output=True, text=True, env=env)
    assert r.returncode == 2
    assert trials_path.read_text() == before
