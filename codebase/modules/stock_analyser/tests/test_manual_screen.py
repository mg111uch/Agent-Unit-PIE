"""Synthetic-bar tests for research.manual_screen (no live DB, no writes)."""

import os
import sqlite3
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from data.nse_bhav import SCHEMA  # noqa: E402
from research.manual_screen import (  # noqa: E402
    _screen_frame,
    benchmark_series, detect_p1, detect_p2, detect_p3, detect_p4, detect_p5,
    detect_p6, detect_p7, detect_p8, detect_p9, detect_p10, detect_p11, detect_p12,
    detect_p13,
    quality_score, rs_percentile, screen, weekly_pass,
)


def frame(closes, highs=None, lows=None, opens=None, qtys=None, symbol="AAA"):
    n = len(closes)
    return pd.DataFrame({
        "symbol": [symbol] * n,
        "date": pd.bdate_range("2026-01-01", periods=n),
        "open": opens if opens is not None else closes,
        "high": highs if highs is not None else closes,
        "low": lows if lows is not None else closes,
        "close": closes,
        "qty": qtys if qtys is not None else [1000] * n,
    })


def p1_frame(breakout_close=103.0, base_high=101.0, base_low=99.0, breakout_qty=3000):
    closes = [100.0] * 30 + [breakout_close]
    highs = [base_high] * 30 + [breakout_close + 1]
    lows = [base_low] * 30 + [100.0]
    qtys = [1000] * 30 + [breakout_qty]
    return frame(closes, highs, lows, qtys=qtys)


def test_p1_trigger_fields():
    df = p1_frame()
    out = detect_p1(df, df["date"].iloc[-1])
    assert out["pattern"] == "P1_base_breakout"
    assert out["trigger_date"] == df["date"].iloc[-1].strftime("%Y-%m-%d")
    assert out["base_high"] == 101.0 and out["invalidation"] == 101.0
    assert out["base_range_pct"] == 0.02
    assert out["vol_ratio"] == 3.0
    assert out["target"] == 105.0


def test_p1_near_miss_range():
    assert detect_p1(p1_frame(base_high=108.0, base_low=93.0, breakout_close=110.0),
                     p1_frame()["date"].iloc[-1]) is None


def test_p1_near_miss_volume():
    assert detect_p1(p1_frame(breakout_qty=1200), p1_frame()["date"].iloc[-1]) is None


def p5_frame(lows=None):
    closes = [100.0] * 6 + [103.5, 104.0, 105.0, 106.0]
    opens = [100.0] * 6 + [103.0, 104.0, 105.0, 106.0]
    highs = [100.0] * 6 + [104.0, 105.0, 106.0, 107.0]
    lows = lows or [100.0] * 6 + [102.5, 103.0, 104.0, 105.0]
    return frame(closes, highs, lows, opens)


def test_p5_trigger_fields():
    df = p5_frame()
    out = detect_p5(df, df["date"].iloc[-1])
    assert out["pattern"] == "P5_gap_continuation"
    assert out["trigger_date"] == df["date"].iloc[6].strftime("%Y-%m-%d")
    assert out["gap_ref"] == 100.0 and out["invalidation"] == 100.0
    assert out["gap_pct"] == 0.03
    assert out["target"] == 107.0
    assert out["close"] == 106.0


def test_p5_filled_gap_returns_none():
    lows = [100.0] * 6 + [102.5, 103.0, 99.0, 105.0]
    df = p5_frame(lows)
    assert detect_p5(df, df["date"].iloc[-1]) is None


def test_screen_excludes_illiquid_symbol(tmp_path):
    db = tmp_path / "bhav.db"
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    dates = pd.bdate_range(end="2026-06-30", periods=31)
    for symbol, turnover in (("LIQ", 1000.0), ("ILLQ", 10.0)):
        for i, day in enumerate(dates):
            breakout = i == 30
            con.execute(
                "INSERT INTO bhav_eq VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (symbol, "EQ", day.strftime("%Y-%m-%d"), None,
                 100.0, 104.0 if breakout else 101.0, 100.0 if breakout else 99.0,
                 103.0 if breakout else 100.0, None, 3000.0 if breakout else 1000.0,
                 turnover, None, None, None),
            )
    con.commit()
    con.close()
    out = screen(str(db), asof="2026-06-30", universe="all", min_avg_turnover_lacs=500)
    assert {c["symbol"] for c in out} == {"LIQ"}
    assert any(c["pattern"] == "P1_base_breakout" for c in out)


def test_benchmark_series_equal_weight():
    panel = pd.DataFrame({
        "symbol": ["A", "A", "B", "B"],
        "date": pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-01", "2026-01-02"]),
        "close": [100.0, 110.0, 100.0, 90.0],
    })
    assert list(benchmark_series(panel).round(4)) == [1.0, 1.0]
    both_up = panel.copy()
    both_up["close"] = [100.0, 110.0, 100.0, 110.0]
    assert list(benchmark_series(both_up).round(4)) == [1.0, 1.1]


def test_rs_percentile_known_values():
    out = rs_percentile({"A": 0.10, "B": 0.20, "C": 0.05, "BAD": "x"})
    assert out["C"] == 33.3333
    assert out["A"] == 66.6667
    assert out["B"] == 100.0
    assert "BAD" not in out


def weekly_frame(closes):
    return pd.DataFrame({
        "symbol": ["AAA"] * len(closes),
        "date": pd.date_range("2025-01-06", periods=len(closes), freq="7D"),
        "close": closes,
    })


def test_weekly_pass_rising_and_falling():
    rising = list(range(100, 121))
    assert weekly_pass(weekly_frame(rising)) == (True, 110.5)
    falling = list(range(120, 99, -1))
    assert weekly_pass(weekly_frame(falling)) == (False, 109.5)
    assert weekly_pass(weekly_frame([100] * 5)) == (False, None)


def test_quality_score_bounds_and_tight_beats_loose():
    tight = p1_frame()
    cand_tight = detect_p1(tight, tight["date"].iloc[-1])
    q_tight = quality_score(cand_tight, tight, rs_pct=50)
    loose = p1_frame(breakout_close=106.0, base_high=105.0, base_low=95.0)
    cand_loose = detect_p1(loose, loose["date"].iloc[-1])
    q_loose = quality_score(cand_loose, loose, rs_pct=50)
    assert 0 <= q_tight <= 100 and 0 <= q_loose <= 100
    assert q_tight > q_loose


def p2_frame(flag_qty=500):
    closes = [100.0] * 15 + [116.0] + [115, 114, 113, 112, 115, 114, 113, 112, 114, 113]
    n = len(closes)
    qtys = [1000] * 16 + [flag_qty] * (n - 16)
    return frame(closes, [c + 1 for c in closes], [c - 1 for c in closes], qtys=qtys)


def test_p2_trigger_fields():
    df = p2_frame()
    out = detect_p2(df, df["date"].iloc[-1])
    assert out["pattern"] == "P2_bull_flag"
    assert out["trigger_date"] == df["date"].iloc[-1].strftime("%Y-%m-%d")
    assert out["invalidation"] == 111.0
    assert out["target"] == 113 + (116 - 99)
    assert out["breakout_confirmed"] is False       # O2: unbroken flag is provisional


def test_p2_breakout_confirmed_freezes_target_at_trigger():
    closes = ([100.0] * 15 + [116.0]
              + [115, 114, 113, 112, 115, 114, 113, 112, 114, 113, 113, 112, 113, 112, 113]
              + [117.0])
    n = len(closes)
    df = frame(closes, [c + 1 for c in closes], [c - 1 for c in closes],
              qtys=[1000] * 16 + [500] * (n - 16))
    out = detect_p2(df, df["date"].iloc[-1])
    assert out["breakout_confirmed"] is True
    assert out["trigger_date"] == df["date"].iloc[-1].strftime("%Y-%m-%d")
    assert out["target"] == round(117.0 + (116.0 - 99.0), 4)   # frozen at trigger


def test_screen_frame_excludes_stale_symbol():
    dates = pd.bdate_range(end="2026-06-30", periods=30)
    rows = []
    for symbol, end in (("FRESH", 30), ("STALE", 20)):
        for day in dates[:end]:
            rows.append({"symbol": symbol, "date": day, "open": 100.0,
                         "high": 101.0, "low": 99.0, "close": 100.0,
                         "qty": 1000.0, "turnover_lacs": 1000.0})
    _, scanned = _screen_frame(pd.DataFrame(rows), dates[-1], "all", 0)
    assert scanned == 1      # STALE's last bar < frame max date


def test_quality_score_p1_fixtures_unchanged():
    """Captured before the constant duration term was simplified (O11d)."""
    tight = p1_frame()
    assert quality_score(detect_p1(tight, tight["date"].iloc[-1]), tight, rs_pct=50) == 91.4
    loose = p1_frame(breakout_close=106.0, base_high=105.0, base_low=95.0)
    assert quality_score(detect_p1(loose, loose["date"].iloc[-1]), loose, rs_pct=50) == 64.8


def test_p2_near_miss_volume_not_contracting():
    df = p2_frame(flag_qty=1500)
    assert detect_p2(df, df["date"].iloc[-1]) is None


def p3_frame(second_low=91.0):
    n = 40
    closes = [100.0] * n
    lows = [98.0] * n
    closes[5], lows[5] = 92.0, 90.0
    closes[15], lows[15] = 100.0, 99.0
    closes[20], lows[20] = 93.0, second_low
    closes[37], closes[38], closes[39] = 100.0, 101.0, 102.0
    return frame(closes, [102.0] * n, lows)


def test_p3_trigger_fields():
    df = p3_frame()
    out = detect_p3(df, df["date"].iloc[-1])
    assert out["pattern"] == "P3_double_bottom"
    assert out["trigger_date"] == df["date"].iloc[38].strftime("%Y-%m-%d")
    assert out["invalidation"] == round(90 * 0.99, 4)
    assert out["target"] == 110.0


def test_p3_near_miss_lows_differ_5pct():
    df = p3_frame(second_low=94.5)
    assert detect_p3(df, df["date"].iloc[-1]) is None


def p4_frame(last_candle=None):
    n = 70
    closes, opens, highs, lows = [100.0] * n, [100.0] * n, [100.8] * n, [99.0] * n
    if last_candle:
        opens[-1], closes[-1], highs[-1], lows[-1] = last_candle
    return frame(closes, highs, lows, opens)


def test_p4_trigger_fields():
    df = p4_frame((100.0, 100.5, 100.8, 98.5))
    out = detect_p4(df, df["date"].iloc[-1])
    assert out["pattern"] == "P4_support_bounce"
    assert out["trigger_date"] == df["date"].iloc[-1].strftime("%Y-%m-%d")
    assert out["target"] == 100.8
    assert out["invalidation"] > 0


def test_p4_near_miss_no_bullish_candle():
    df = p4_frame((100.5, 100.0, 100.6, 99.9))
    assert detect_p4(df, df["date"].iloc[-1]) is None


def _mini_db(path):
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    for day in pd.bdate_range(end="2026-06-30", periods=31):
        con.execute(
            "INSERT INTO bhav_eq VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            ("AAA", "EQ", day.strftime("%Y-%m-%d"), None, 100.0, 101.0, 99.0,
             100.0, None, 1000.0, 1000.0, None, None, None))
    con.commit()
    con.close()


def test_screen_frame_stamps_detector_version():
    """O2: every candidate carries the detector version it was produced by."""
    from research import manual_screen as ms
    df = p1_frame()
    df["turnover_lacs"] = 1000.0
    out, _ = _screen_frame(df, df["date"].iloc[-1], "all", 0)
    assert out and all(c["detector_version"] == ms.DETECTOR_VERSION for c in out)
    assert "detector_version" in ms.RESULT_FIELDS


def test_screen_cache_key_covers_source_digest(tmp_path, monkeypatch):
    """O4: a changed detector/filter source digest must miss the screen cache."""
    from research import manual_screen as ms
    db = tmp_path / "bhav.db"
    _mini_db(db)
    cache = tmp_path / "cache"
    digests = iter(["digest-a", "digest-a", "digest-b"])
    monkeypatch.setattr(ms, "_source_digest", lambda paths: next(digests))
    ms._screen_cached(str(db), universe="all", min_avg_turnover_lacs=0, cache_dir=str(cache))
    ms._screen_cached(str(db), universe="all", min_avg_turnover_lacs=0, cache_dir=str(cache))
    assert len(list(cache.glob("*.json"))) == 1          # same digest -> cache hit
    ms._screen_cached(str(db), universe="all", min_avg_turnover_lacs=0, cache_dir=str(cache))
    assert len(list(cache.glob("*.json"))) == 2          # digest changed -> new key


def test_source_digest_covers_n500_and_module_sources():
    """O4: the digest is sha256[:16] over every existing source path."""
    from research import manual_screen as ms
    paths = [__file__, ms.N500_PATH, ms.__file__]
    digest = ms._source_digest(paths)
    assert len(digest) == 16 and int(digest, 16) >= 0
    assert ms._source_digest([tmp_missing := "/nonexistent/xyz.py"]) == \
        ms._source_digest([tmp_missing])


def test_new_detectors_run_and_shape():
    """P6-P9: no crash on a long frame; well formed when they fire."""
    import numpy as np
    n = 320
    rng = np.random.default_rng(3)
    closes = 100 * np.exp(np.cumsum(0.004 + 0.01 * rng.standard_normal(n)))
    df = frame(list(closes), qtys=list(1000 + 50 * np.arange(n)))
    for detect in (detect_p6, detect_p7, detect_p8, detect_p9,
                   detect_p10, detect_p11, detect_p12, detect_p13):
        out = detect(df, df["date"].iloc[-1])
        if out is not None:
            assert {"symbol", "pattern", "trigger_date", "close", "invalidation",
                    "target", "level"} <= set(out)
            assert out["pattern"].startswith("P")


def test_p6_52w_breakout_trigger():
    closes = [100.0 + 0.05 * i for i in range(270)]
    closes[-1] = 120.0                       # new 250-session high
    df = frame(closes, qtys=[1000.0] * 269 + [3000.0])
    out = detect_p6(df, df["date"].iloc[-1])
    assert out and out["pattern"] == "P6_52w_breakout"
    assert out["level"] < out["close"]


def test_p8_squeeze_breakout_trigger():
    closes = [100.0] * 10 + [101.0]
    highs = [101.0] * 10 + [101.5]
    lows = [99.0] * 10 + [100.5]
    highs[-2], lows[-2] = 100.2, 99.9        # narrow prior bar
    df = frame(closes, highs=highs, lows=lows)
    out = detect_p8(df, df["date"].iloc[-1])
    assert out and out["pattern"] == "P8_nr7_breakout"


def test_p10_morning_star_trigger():
    df = frame([101, 100, 99.2, 99.3, 101],
               highs=[102.5, 101.5, 100.0, 99.8, 101.5],
               lows=[100.5, 99.5, 98.8, 98.8, 99.0],
               opens=[102, 101, 99.8, 99.3, 99.4])
    out = detect_p10(df, df["date"].iloc[-1])
    assert out and out["pattern"] == "P10_morning_star"


def test_p11_three_soldiers_trigger():
    df = frame([100, 100.5, 100.2, 101.5, 102.8, 104.2],
               highs=[100.3, 100.8, 100.5, 101.6, 102.9, 104.3],
               lows=[99.5, 99.9, 99.6, 99.9, 101.0, 102.2],
               opens=[99.8, 100.2, 100.0, 100.0, 101.2, 102.5])
    out = detect_p11(df, df["date"].iloc[-1])
    assert out and out["pattern"] == "P11_three_soldiers"


def test_p12_bearish_reversal_is_review_only():
    df = frame([100, 101, 99.0],
               highs=[100.5, 102.0, 101.2],
               lows=[99.5, 100.5, 98.6],
               opens=[99.8, 100.5, 101.0])
    out = detect_p12(df, df["date"].iloc[-1])
    assert out and out["review_only"] is True


def test_p13_rising_three_methods_loose():
    """BSE 2020-06-25..07-01 shape: green, three reds piercing the first range, green."""
    df = frame([459.85, 453.2, 453.0, 443.75, 471.85],
               highs=[462.9, 464.05, 462.2, 460.0, 478.0],
               lows=[441.0, 450.5, 436.5, 442.05, 440.5],
               opens=[441.0, 462.0, 453.2, 459.9, 440.5])
    out = detect_p13(df, df["date"].iloc[-1])
    assert out and out["pattern"] == "P13_rising_three"
    assert out["invalidation"] == 436.5
