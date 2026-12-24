"""Synthetic-frame tests for research.pattern_timeline episode scans."""

import os
import sqlite3
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from data.nse_bhav import SCHEMA  # noqa: E402
from research.pattern_timeline import _load_symbols, build_timeline, scan_symbol  # noqa: E402


def frame(rows):
    n = len(rows)
    return pd.DataFrame({
        "symbol": ["AAA"] * n,
        "date": pd.bdate_range("2026-01-01", periods=n),
        "open": [r[0] for r in rows],
        "high": [r[1] for r in rows],
        "low": [r[2] for r in rows],
        "close": [r[3] for r in rows],
        "qty": [r[4] for r in rows],
    })


def p1_rows(breakout=True, tail=15):
    rows = [(100, 101, 99, 100, 1000)] * 30
    rows.append((100, 101, 99, 100.8, 1000))  # forming: within 2% below base high
    if breakout:
        rows.append((100, 104, 100, 103, 3000))  # triggered on volume
    else:
        rows += [(100, 101, 99, 100.5, 1000)] * tail
    return rows


def of_pattern(events, pattern):
    return [e for e in events if e["pattern"] == pattern]


def test_p1_forming_then_triggered_windows():
    df = frame(p1_rows())
    events = of_pattern(scan_symbol(df), "P1")
    assert [e["state"] for e in events] == ["forming", "triggered"]
    forming, triggered = events
    assert forming["from_date"] == df["date"].iloc[30].strftime("%Y-%m-%d")
    assert forming["to_date"] == df["date"].iloc[31].strftime("%Y-%m-%d")
    assert triggered["from_date"] == df["date"].iloc[31].strftime("%Y-%m-%d")
    assert triggered["to_date"] == df["date"].iloc[-1].strftime("%Y-%m-%d")


def test_p1_prolonged_base_emits_one_forming():
    df = frame(p1_rows(breakout=False, tail=15))
    events = of_pattern(scan_symbol(df), "P1")
    assert [e["state"] for e in events] == ["forming"]


def test_p3_forming_then_triggered():
    rows = [(100, 102, 98, 100, 1000)] * 21
    rows[5] = (100, 101, 90, 92, 1000)
    rows[15] = (100, 101, 91, 93, 1000)
    rows[20] = (100, 102, 99, 101, 1000)
    df = frame(rows)
    events = of_pattern(scan_symbol(df), "P3")
    assert [e["state"] for e in events] == ["forming", "triggered"]
    assert events[0]["date"] == df["date"].iloc[15].strftime("%Y-%m-%d")
    assert events[1]["date"] == df["date"].iloc[20].strftime("%Y-%m-%d")


def test_p5_fill_before_confirm_emits_forming_only():
    rows = [(100, 100, 100, 100, 1000)] * 10
    rows[6] = (103, 104, 102.5, 103.5, 1000)
    rows[7] = (103, 103, 99, 100, 1000)  # fill before t+2 confirmation
    df = frame(rows)
    events = of_pattern(scan_symbol(df), "P5")
    assert [e["state"] for e in events] == ["forming"]


def test_p1_trigger_survives_earlier_episode():
    # Shape of the INFY 2020 case: an early base episode ends, then a later
    # base breaks out. The trigger pass must not be consumed by the first.
    rows = [(100, 101, 99, 100, 1000)] * 30
    rows += [(100 - k, 101 - k, 99 - k, 100 - k, 1000) for k in range(1, 16)]
    rows += [(70, 71, 69, 70, 1000)] * 30
    rows += [(70, 81, 70, 80, 3000)]
    df = frame(rows)
    triggers = [e for e in of_pattern(scan_symbol(df), "P1") if e["state"] == "triggered"]
    assert triggers
    assert triggers[0]["date"] == df["date"].iloc[-1].strftime("%Y-%m-%d")


def test_load_symbols_csv_header(tmp_path):
    path = tmp_path / "n500.csv"
    path.write_text("Company Name,Industry,Symbol,Series,ISIN Code\n"
                    "Alpha Ltd,Financials,AAA,EQ,INE1\nBeta Ltd,Energy,BBB,EQ,INE2\n")
    assert _load_symbols(str(path)) == ["AAA", "BBB"]


def test_load_symbols_one_per_line(tmp_path):
    path = tmp_path / "list.txt"
    path.write_text("# comment\nAAA\n\nBBB  # note\n")
    assert _load_symbols(str(path)) == ["AAA", "BBB"]


def test_build_timeline_all_symbols(tmp_path):
    db = tmp_path / "bhav.db"
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    dates = pd.bdate_range(end="2026-06-30", periods=13)
    rows = []
    for sym in ("ZZZAAA", "ZZZBBB"):
        for i, day in enumerate(dates):
            if i < 10:
                o = h = l = c = 100.0
            elif i == 10:
                o, h, l, c = 103.0, 104.0, 102.5, 103.5
            elif i == 11:
                o, h, l, c = 103.0, 103.5, 102.8, 103.2
            else:
                o, h, l, c = 103.2, 104.0, 102.9, 103.8
            rows.append((sym, "EQ", day.strftime("%Y-%m-%d"), None, o, h, l, c,
                         None, 1000.0, 1000.0, None, None, 60.0))
    con.executemany("INSERT INTO bhav_eq VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    con.commit()
    con.close()
    events = build_timeline(str(db), "ALL")
    assert {e["symbol"] for e in events} == {"ZZZAAA", "ZZZBBB"}
    assert any(e["pattern"] == "P5" and e["state"] == "triggered" for e in events)
    trig = [e for e in events if e["pattern"] == "P5" and e["state"] == "triggered"]
    # Trigger is the last fixture bar, so there is no next-bar actual entry.
    assert trig and all(e.get("filter_actual") is None for e in trig)


def test_annotate_actual_fills_triggered_only(tmp_path):
    from research.pattern_timeline import annotate_actual

    dates = pd.bdate_range("2026-01-01", periods=8)
    bars = pd.DataFrame({
        "symbol": ["AAA"] * 8,
        "date": dates,
        "open": [100.0] * 8,
        "high": [101.0] * 8,
        "low": [99.0] * 8,
        "close": [100.0] * 8,
        "qty": [1000.0] * 8,
        "turnover_lacs": [1000.0] * 8,
        "deliv_per": [60.0] * 8,
    })
    trig_date = dates[3].strftime("%Y-%m-%d")
    events = [
        {"symbol": "AAA", "pattern": "P1", "state": "triggered", "date": trig_date,
         "from_date": trig_date, "to_date": trig_date, "close": 100.0,
         "invalidation": 98.0, "target": 110.0, "level": 99.0},
        {"symbol": "AAA", "pattern": "P1", "state": "forming", "date": trig_date,
         "from_date": trig_date, "to_date": trig_date, "close": 100.0,
         "invalidation": 98.0, "target": 110.0, "level": 99.0},
        {"symbol": "MISSING", "pattern": "P1", "state": "triggered", "date": trig_date,
         "from_date": trig_date, "to_date": trig_date, "close": 100.0,
         "invalidation": 98.0, "target": 110.0, "level": 99.0},
    ]
    out = annotate_actual(events, {"AAA": bars})
    assert "filter_actual" not in events[0]  # inputs unmutated
    assert out[0]["filter_actual"]["entry_date"] == dates[4].strftime("%Y-%m-%d")
    assert out[0]["filter_actual"]["entry_price"] == 100.0
    assert out[0]["filter_actual"]["verdict"] in ("PASS", "REJECT")
    assert "filter_actual" not in out[1]
    assert out[2]["filter_actual"] is None
