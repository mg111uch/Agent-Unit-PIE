"""Fixtures for the ported candlestick detector."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from research.candle_patterns import (  # noqa: E402
    Candle, bearish_signal, bullish_signal, candle_signals, detect_patterns,
)


def _bar(o, h, l, c, **kw):
    return {"open": o, "high": h, "low": l, "close": c, **kw}


def test_hammer_is_bullish():
    cs = [Candle(100, 101, 99, 100), Candle(100, 100.5, 95, 100.2)]
    names = {p["name"] for p in detect_patterns(cs) if p["direction"] == "bullish"}
    assert "Hammer" in names
    assert bullish_signal([_bar(100, 101, 99, 100), _bar(100, 100.5, 95, 100.2)])["name"] == "Hammer"


def test_bullish_engulfing():
    sig = bullish_signal([_bar(100, 101, 98, 99), _bar(98.5, 103, 98, 102)])
    assert sig["name"] == "Bullish Engulfing"


def test_morning_star():
    sig = bullish_signal([_bar(102, 103, 99, 100), _bar(100.2, 100.6, 99.8, 100.3),
                          _bar(100.5, 103, 100.2, 102.5)])
    assert sig["name"] == "Morning Star"


def test_shooting_star_is_bearish():
    sig = bearish_signal([_bar(100, 101, 99, 100.5), _bar(100.5, 106, 100.4, 100.8)])
    assert sig and sig["name"] == "Shooting Star"


def test_bar_aliases_and_signal_shape():
    pats = candle_signals([{"date": "2020-07-06", "open": 1, "high": 2, "low": 0.5,
                            "close": 1.5, "qty": 10, "turnover_lacs": 5.0,
                            "deliv_per": 42.0}])
    assert isinstance(pats, list)
    for pat in pats:
        assert {"name", "direction", "candles", "family", "quality"} <= set(pat)


def test_select_bullish_requires_confirmation_and_context():
    from research.candle_patterns import select_bullish
    bars = [_bar(100 + i, 101 + i, 99 + i, 100.5 + i, qty=1000, deliv_per=50)
            for i in range(25)]
    bars += [_bar(125, 126, 123, 124, qty=1000, deliv_per=50),
             _bar(123.5, 127, 123, 126.5, qty=3000, deliv_per=70)]
    out = select_bullish(bars)
    assert out and out["pattern"]["name"] == "Bullish Engulfing"
    assert out["rel_volume"] >= 1.2 and out["change20_pct"] > 0
    assert select_bullish([_bar(100, 101, 99, 100)]) is None


def test_select_bullish_missing_delivery_is_not_a_reject():
    from research.candle_patterns import select_bullish
    bars = [_bar(100 + i, 101 + i, 99 + i, 100.5 + i, qty=1000) for i in range(25)]
    bars += [_bar(125, 126, 123, 124, qty=1000),
             _bar(123.5, 127, 123, 126.5, qty=3000)]
    out = select_bullish(bars)
    assert out and out["delivery"] is None
