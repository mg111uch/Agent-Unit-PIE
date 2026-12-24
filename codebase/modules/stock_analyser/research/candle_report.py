"""Scoring and JSON report output for candle patterns.

Ported from ``system_devpt_reports/stock_analyser/candlestick_pattern_detector.py``
without file I/O: bars and pattern dicts in, report dict out.
"""
from __future__ import annotations

import statistics

from .candle_patterns import Candle, detect_patterns


def trend_context(cs: list[Candle]) -> dict:
    closes = [c.close for c in cs]
    out = {}
    for period in (5, 10, 20):
        if len(closes) > period:
            out[f"price_change_{period}s_pct"] = round(
                (closes[-1] / closes[-1 - period] - 1) * 100, 3)
        elif period == 5 and len(closes) >= 5:
            out["price_change_5s_pct"] = round((closes[-1] / closes[0] - 1) * 100, 3)
        else:
            out[f"price_change_{period}s_pct"] = None
    return out


def confirmation(cs: list[Candle]) -> dict:
    last = cs[-1]
    prior = cs[:-1]
    avg_qty = (statistics.mean([c.qty for c in prior if c.qty is not None])
               if any(c.qty is not None for c in prior) else None)
    avg_delivery = (statistics.mean([c.delivery for c in prior if c.delivery is not None])
                    if any(c.delivery is not None for c in prior) else None)
    delivery_qty = (last.qty * last.delivery / 100
                    if last.qty is not None and last.delivery is not None else None)
    relative_volume = (last.qty / avg_qty
                       if last.qty is not None and avg_qty and avg_qty > 0 else None)
    volume_score = (None if relative_volume is None
                    else round(min(100, max(0, relative_volume / 2 * 100)), 1))
    delivery_score = None
    if last.delivery is not None and avg_delivery is not None:
        delivery_score = round(min(100, max(0, 50 + (last.delivery - avg_delivery) * 2)), 1)
    available = [x for x in (volume_score, delivery_score) if x is not None]
    combined = round(sum(available) / len(available), 1) if available else None
    return {
        "relative_volume_vs_available_prior_candles": (
            round(relative_volume, 3) if relative_volume is not None else None),
        "average_prior_delivery_pct_available_window": (
            round(avg_delivery, 3) if avg_delivery is not None else None),
        "delivery_pct": last.delivery,
        "delivery_quantity_estimate": (
            round(delivery_qty, 3) if delivery_qty is not None else None),
        "volume_component_score": volume_score,
        "delivery_component_score": delivery_score,
        "combined_confirmation_score_0_100": combined,
        "limitations": [
            "Available-window averages are not 5/20-session averages unless that many "
            "prior sessions are supplied."],
    }


def score_components(pattern: dict, cs: list[Candle]) -> dict:
    trend = trend_context(cs)
    change5 = trend.get("price_change_5s_pct")
    trend_score = None
    if change5 is not None:
        direction = pattern.get("direction")
        aligned = (change5 >= 0 if direction == "bullish"
                   else change5 <= 0 if direction == "bearish" else None)
        trend_score = 65.0 if aligned else 35.0 if aligned is not None else None
    confirm = confirmation(cs)
    candle = cs[-1]
    volatility_pct = (round((candle.high - candle.low) / candle.close * 100, 3)
                      if candle.close else None)
    return {
        "pattern_quality_score": pattern.get("quality"),
        "trend_context_score": trend_score,
        "volume_confirmation_score": confirm["volume_component_score"],
        "delivery_confirmation_score": confirm["delivery_component_score"],
        "volatility_context_score": (
            min(100, round(volatility_pct * 10, 1))
            if volatility_pct is not None else None),
        "confirmation": confirm,
        "trend": trend,
        "volatility_range_pct": volatility_pct,
        "overall_score": None,
    }


def build_output(data: dict[str, list[Candle]], strictness: str = "moderate") -> dict:
    """Build the standalone detector's JSON report from parsed bars."""
    signals = []
    for symbol, cs in sorted(data.items()):
        for pat in detect_patterns(cs, strictness):
            comp = score_components(pat, cs)
            available = [comp[k] for k in (
                "pattern_quality_score", "trend_context_score",
                "volume_confirmation_score", "delivery_confirmation_score",
                "volatility_context_score") if comp[k] is not None]
            comp["overall_score"] = (
                round(sum(available) / len(available), 1) if available else None)
            signals.append({
                "symbol": symbol,
                "pattern": pat["name"],
                "direction": pat["direction"],
                "pattern_family": pat["family"],
                "pattern_candles": pat["candles"],
                "signal_candle_index_1_based": len(cs),
                "entry": {"type": "signal_candle_close", "price": cs[-1].close,
                          "date": cs[-1].date},
                "strictness": strictness,
                "rule_variant": pat["rule_variant"],
                "rule_parameters": pat.get("parameters", {}),
                "scores": comp,
                "performance": {
                    "bullish_target_pct": 8.0, "bearish_target_pct": -8.0,
                    "maximum_adverse_pct": (-3.0 if pat["direction"] == "bullish"
                                            else 3.0 if pat["direction"] == "bearish"
                                            else None),
                    "evaluation_horizon_sessions": 5,
                    "status": "not_evaluated_future_bars_required",
                },
            })
    return {
        "schema_version": "1.0",
        "engine": "mechanical_candlestick_pattern_detector",
        "input_symbols": len(data),
        "signals_count": len(signals),
        "settings": {
            "strictness": strictness,
            "entry": "close_of_final_pattern_candle",
            "atr_used": False,
            "pattern_variations": [
                "base", "long_body_min_50pct", "long_body_min_60pct",
                "long_body_min_70pct", "long_body_min_80pct"],
            "all_matches_returned": True,
        },
        "data_limitations": [
            "The input export contains a lookahead section selected using future "
            "outcomes; this engine ignores it completely.",
            "No future bars are present for target/adverse-movement evaluation.",
            "Five candles cannot support reliable 10-session or 20-session context "
            "or historical averages.",
            "The delivery quantity estimate is qty multiplied by delivery percentage; "
            "confirm units against the source feed.",
            "Candlestick names marked approximate are mechanical approximations and "
            "need domain review before research use.",
            "No transaction costs, slippage, circuit limits, or execution constraints "
            "are modelled.",
        ],
        "signals": signals,
    }
