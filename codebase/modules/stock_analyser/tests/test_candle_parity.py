"""Parity tests for the ported candle detector, report and CLI."""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from research import candle_cli  # noqa: E402
from research.candle_patterns import Candle, detect_patterns  # noqa: E402
from research.candle_report import build_output  # noqa: E402


def _bar(o, h, l, c, **kw):
    return {"open": o, "high": h, "low": l, "close": c, **kw}


def test_stick_sandwich_patterns_are_detected():
    bearish = [Candle(10, 12, 10, 12), Candle(12.0, 12.3, 11.6, 12.05),
               Candle(13, 13, 10, 10)]
    names = {p["name"] for p in detect_patterns(bearish)}
    assert "Bearish Stick Sandwich (approx.)" in names
    bullish = [Candle(12, 12, 10, 10), Candle(12.0, 12.3, 11.6, 12.05),
               Candle(10, 13, 10, 13)]
    names = {p["name"] for p in detect_patterns(bullish)}
    assert "Bullish Stick Sandwich (approx.)" in names


def test_build_output_matches_standalone_signal_shape():
    bars = [
        _bar(100, 101, 99, 99.5, date="2020-07-01", qty=1000, turnover=100,
             delivery=50),
        _bar(99.5, 103, 99, 102.5, date="2020-07-02", qty=3000, turnover=300,
             delivery=70),
    ]
    out = build_output({"TEST": [Candle(**b) for b in bars]})
    assert out["schema_version"] == "1.0"
    assert out["input_symbols"] == 1 and out["signals_count"] == len(out["signals"])
    sig = next(s for s in out["signals"] if s["pattern"] == "Bullish Engulfing")
    assert sig["entry"] == {"type": "signal_candle_close", "price": 102.5,
                            "date": "2020-07-02"}
    assert sig["rule_parameters"]["engulf_tol"] >= 0
    scores = sig["scores"]
    assert scores["pattern_quality_score"] == 88.0
    assert scores["volume_confirmation_score"] == 100.0
    assert scores["overall_score"] is not None
    assert sig["performance"]["status"] == "not_evaluated_future_bars_required"


def test_parse_csv_and_parse_export(tmp_path):
    csv_path = tmp_path / "bars.csv"
    csv_path.write_text(
        "symbol,date,open,high,low,close,qty,turnover,delivery\n"
        "abc,2020-07-02,1,2,0.5,1.5,10,5,42\n"
        "ABC,2020-07-01,1,2,0.5,1.2,8,4,40\n", encoding="utf-8")
    parsed = candle_cli.parse_csv(csv_path)
    assert list(parsed) == ["ABC"]
    assert [c.date for c in parsed["ABC"]] == ["2020-07-01", "2020-07-02"]
    assert parsed["ABC"][0].delivery == 40.0

    export = tmp_path / "trades.yaml"
    export.write_text(
        "@meta:\n  window: {}\nlookahead_bars:\n  TEST:\n    bars:\n"
        "      10,12,9,11,100,200,50\n"
        "      11,13,10,12.5,150,250,60\n", encoding="utf-8")
    bars = candle_cli.parse_export(export)["TEST"]
    assert len(bars) == 2 and bars[-1].close == 12.5 and bars[-1].delivery == 60


def test_cli_writes_json_report(tmp_path, monkeypatch):
    export = tmp_path / "trades.yaml"
    export.write_text(
        "lookahead_bars:\n  TEST:\n    bars:\n"
        "      10,12,9,11,100,200,50\n"
        "      11,13,10,12.5,150,250,60\n", encoding="utf-8")
    out = tmp_path / "signals.json"
    monkeypatch.setattr(sys, "argv", ["candle_cli", str(export), "-o", str(out)])
    candle_cli.main()
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["schema_version"] == "1.0"
    assert report["input_symbols"] == 1
