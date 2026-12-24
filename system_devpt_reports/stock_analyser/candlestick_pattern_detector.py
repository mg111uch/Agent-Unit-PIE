#!/usr/bin/env python3
"""
Mechanical candlestick pattern scanner.

Input:
  * Supports the trades_121_122.yaml research-export layout shown in the
    accompanying example. Its custom CSV-like sections are parsed directly.
  * Also supports ordinary CSV with columns:
      symbol,date,open,high,low,close,qty,turnover,delivery

IMPORTANT:
  * The lookahead section is deliberately ignored.
  * The last candle for each symbol is treated as the signal candle.
  * Five candles are insufficient for reliable 10/20-session context or
    averages. Missing context is emitted as null, not fabricated.
  * No ATR is used. Volatility context is candle range / close.
  * The script detects patterns; it does not place orders or recommend trades.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Iterable

FIELDS = ("open", "high", "low", "close", "qty", "turnover", "delivery")


@dataclass
class Candle:
    open: float
    high: float
    low: float
    close: float
    qty: float | None = None
    turnover: float | None = None
    delivery: float | None = None
    date: str | None = None

    @property
    def body(self): return abs(self.close - self.open)
    @property
    def span(self): return max(self.high - self.low, 1e-12)
    @property
    def upper(self): return self.high - max(self.open, self.close)
    @property
    def lower(self): return min(self.open, self.close) - self.low
    @property
    def bullish(self): return self.close > self.open
    @property
    def bearish(self): return self.close < self.open
    @property
    def body_ratio(self): return self.body / self.span


@dataclass
class Pattern:
    name: str
    direction: str
    candles: int
    family: str
    quality: float
    rule_variant: str
    parameters: dict


def number(x):
    if x is None or x == "":
        return None
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def parse_export(path: Path) -> dict[str, list[Candle]]:
    """Parse the custom trades_*.yaml export; deliberately ignores lookahead."""
    lines = path.read_text(encoding="utf-8").splitlines()
    bars: dict[str, list[Candle]] = {}
    in_bars = False
    symbol = None
    for raw in lines:
        line = raw.rstrip()
        if line.strip() == "lookahead_bars:":
            in_bars = True
            continue
        if not in_bars:
            continue
        m = re.match(r"^  ([A-Z0-9_.&-]+):\s*$", line)
        if m:
            symbol = m.group(1)
            bars.setdefault(symbol, [])
            continue
        m = re.match(r"^\s{4,}(\d+(?:\.\d+)?(?:,\s*[-+]?\d+(?:\.\d+)?){6})\s*$", line)
        if m and symbol:
            vals = [number(v.strip()) for v in m.group(1).split(",")]
            if len(vals) == 7 and all(v is not None for v in vals):
                o, h, l, c, qty, turnover, delivery = vals
                bars[symbol].append(Candle(o, h, l, c, qty, turnover, delivery))
    return {s: cs for s, cs in bars.items() if cs}


def parse_csv(path: Path) -> dict[str, list[Candle]]:
    out: dict[str, list[Candle]] = {}
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        required = {"symbol", "open", "high", "low", "close"}
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError(f"CSV requires columns: {sorted(required)}")
        for r in reader:
            s = r["symbol"].strip().upper()
            c = Candle(*(number(r.get(k)) for k in ("open","high","low","close")),
                       number(r.get("qty")), number(r.get("turnover")),
                       number(r.get("delivery")), r.get("date") or None)
            out.setdefault(s, []).append(c)
    for cs in out.values():
        cs.sort(key=lambda x: x.date or "")
    return out


def candle_shape(c: Candle, p: dict) -> tuple[bool, bool]:
    """Returns (small_body, long_body) under configurable body thresholds."""
    return c.body_ratio <= p["small_body_max"], c.body_ratio >= p["long_body_min"]


def detect_patterns(cs: list[Candle], strictness: str, custom: dict | None = None) -> list[Pattern]:
    if not cs:
        return []
    p = {
        "strict":  {"small_body_max": .10, "long_body_min": .65, "shadow_tol": .15, "gap_tol_pct": 0.0, "engulf_tol": 0.0},
        "moderate":{"small_body_max": .20, "long_body_min": .55, "shadow_tol": .25, "gap_tol_pct": .10, "engulf_tol": .03},
        "relaxed": {"small_body_max": .30, "long_body_min": .45, "shadow_tol": .40, "gap_tol_pct": .25, "engulf_tol": .08},
    }[strictness].copy()
    if custom:
        p.update(custom)
    # Generate independently testable variants around standard body thresholds.
    variants = [("base", p)]
    for threshold in (.50, .60, .70, .80):
        q = p.copy()
        q["long_body_min"] = threshold
        variants.append((f"body_min_{int(threshold*100)}pct", q))

    results: list[Pattern] = []
    n = len(cs)
    # use each pattern's shortest relevant tail, latest candle must be the end.
    def add(name, direction, k, family, quality, variant, rules):
        results.append(Pattern(name, direction, k, family,
                               round(max(0, min(100, quality)), 1),
                               variant, rules.copy()))

    for variant, q in variants:
        last = cs[-1]
        small, long = candle_shape(last, q)
        # Single-candle patterns
        if last.body_ratio <= q["small_body_max"]:
            add("Doji", "both", 1, "indecision", 72, variant, q)
        if last.body_ratio >= q["long_body_min"]:
            add("Marubozu", "bullish" if last.bullish else "bearish", 1, "continuation", 78, variant, q)
        if last.lower >= max(last.body*2, last.span*.55) and last.upper <= last.span*q["shadow_tol"]:
            add("Hammer", "bullish", 1, "reversal", 76, variant, q)
            add("Hanging Man", "bearish", 1, "reversal", 68, variant, q)
        if last.upper >= max(last.body*2, last.span*.55) and last.lower <= last.span*q["shadow_tol"]:
            add("Inverted Hammer", "bullish", 1, "reversal", 72, variant, q)
            add("Shooting Star", "bearish", 1, "reversal", 76, variant, q)
        if last.body_ratio <= .35 and last.upper > last.body and last.lower > last.body:
            add("Spinning Top", "both", 1, "indecision", 60, variant, q)
        if last.body_ratio <= .15 and abs(last.upper-last.lower) <= last.span*.15:
            add("Four Price Doji", "both", 1, "indecision", 85, variant, q)

        if n >= 2:
            a, b = cs[-2], cs[-1]
            # Engulfing and harami
            engulf_bull = a.bearish and b.bullish and b.open <= a.close*(1+q["engulf_tol"]) and b.close >= a.open*(1-q["engulf_tol"])
            engulf_bear = a.bullish and b.bearish and b.open >= a.close*(1-q["engulf_tol"]) and b.close <= a.open*(1+q["engulf_tol"])
            if engulf_bull: add("Bullish Engulfing", "bullish", 2, "reversal", 88, variant, q)
            if engulf_bear: add("Bearish Engulfing", "bearish", 2, "reversal", 88, variant, q)
            inside = min(a.open,a.close) <= min(b.open,b.close) and max(b.open,b.close) <= max(a.open,a.close)
            if a.bearish and b.bullish and inside: add("Bullish Harami", "bullish", 2, "reversal", 72, variant, q)
            if a.bullish and b.bearish and inside: add("Bearish Harami", "bearish", 2, "reversal", 72, variant, q)
            if a.bearish and b.bullish and b.open < a.low and b.close > (a.open+a.close)/2:
                add("Piercing Line", "bullish", 2, "reversal", 80, variant, q)
            if a.bullish and b.bearish and b.open > a.high and b.close < (a.open+a.close)/2:
                add("Dark Cloud Cover", "bearish", 2, "reversal", 80, variant, q)
            if a.bearish and b.bullish and abs(b.open-a.close)/max(a.close,1e-9) <= q["gap_tol_pct"]/100 and b.close > (a.open+a.close)/2:
                add("Bullish Counterattack", "bullish", 2, "reversal", 65, variant, q)
            if a.bullish and b.bearish and abs(b.open-a.close)/max(a.close,1e-9) <= q["gap_tol_pct"]/100 and b.close < (a.open+a.close)/2:
                add("Bearish Counterattack", "bearish", 2, "reversal", 65, variant, q)
            if a.bullish and b.bullish and b.open > a.open and b.close > a.close:
                add("Bullish Meeting/Continuation", "bullish", 2, "continuation", 62, variant, q)
            if a.bearish and b.bearish and b.open < a.open and b.close < a.close:
                add("Bearish Meeting/Continuation", "bearish", 2, "continuation", 62, variant, q)
            if a.body_ratio > .5 and b.body_ratio < .3 and b.high < a.high and b.low > a.low:
                add("Inside Bar", "both", 2, "consolidation", 65, variant, q)
            if a.bearish and b.bullish and b.low < a.low and b.close > a.close:
                add("Tweezer Bottom", "bullish", 2, "reversal", 70, variant, q)
            if a.bullish and b.bearish and abs(b.high-a.high)/max(a.high,1e-9) <= .003:
                add("Tweezer Top", "bearish", 2, "reversal", 70, variant, q)

        if n >= 3:
            a,b,c = cs[-3:]
            small_b, _ = candle_shape(b, q)
            if a.bearish and small_b and c.bullish and c.close > (a.open+a.close)/2:
                add("Morning Star", "bullish", 3, "reversal", 90, variant, q)
            if a.bullish and small_b and c.bearish and c.close < (a.open+a.close)/2:
                add("Evening Star", "bearish", 3, "reversal", 90, variant, q)
            if a.bearish and b.bullish and c.bullish and c.close > b.close > a.open:
                add("Three White Soldiers", "bullish", 3, "continuation", 88, variant, q)
            if a.bullish and b.bearish and c.bearish and c.close < b.close < a.open:
                add("Three Black Crows", "bearish", 3, "continuation", 88, variant, q)
            if all(x.bullish for x in (a,b,c)) and a.close < b.close < c.close and a.open < b.open < c.open:
                add("Three Advancing Soldiers", "bullish", 3, "continuation", 82, variant, q)
            if all(x.bearish for x in (a,b,c)) and a.close > b.close > c.close and a.open > b.open > c.open:
                add("Three Declining Crows", "bearish", 3, "continuation", 82, variant, q)
            if a.bearish and b.bullish and c.bearish and c.close < a.close and c.open > b.close:
                add("Three Inside Down", "bearish", 3, "reversal", 76, variant, q)
            if a.bullish and b.bearish and c.bullish and c.close > a.close and c.open < b.close:
                add("Three Inside Up", "bullish", 3, "reversal", 76, variant, q)
            if a.bearish and b.bullish and c.bullish and c.close > a.high:
                add("Three Outside Up", "bullish", 3, "reversal", 82, variant, q)
            if a.bullish and b.bearish and c.bearish and c.close < a.low:
                add("Three Outside Down", "bearish", 3, "reversal", 82, variant, q)
            if a.bullish and b.bearish and c.bullish and b.low > a.low and c.close > a.high:
                add("Bullish Abandoned Baby (approx.)", "bullish", 3, "reversal", 75, variant, q)
            if a.bearish and b.bullish and c.bearish and b.high < a.high and c.close < a.low:
                add("Bearish Abandoned Baby (approx.)", "bearish", 3, "reversal", 75, variant, q)
            if a.body_ratio > .55 and b.body_ratio < .25 and c.body_ratio > .55 and a.bullish and c.bearish:
                add("Bearish Stick Sandwich (approx.)", "bearish", 3, "reversal", 65, variant, q)
            if a.body_ratio > .55 and b.body_ratio < .25 and c.body_ratio > .55 and a.bearish and c.bullish:
                add("Bullish Stick Sandwich (approx.)", "bullish", 3, "reversal", 65, variant, q)

        if n >= 4:
            a,b,c,d = cs[-4:]
            if a.bearish and b.body_ratio < .3 and c.body_ratio < .3 and d.bullish and d.close > (a.open+a.close)/2:
                add("Bullish Four-Candle Reversal", "bullish", 4, "reversal", 70, variant, q)
            if a.bullish and b.body_ratio < .3 and c.body_ratio < .3 and d.bearish and d.close < (a.open+a.close)/2:
                add("Bearish Four-Candle Reversal", "bearish", 4, "reversal", 70, variant, q)
            if all(x.bullish for x in (a,b,c,d)) and a.close < b.close < c.close < d.close:
                add("Four Rising Candles", "bullish", 4, "continuation", 78, variant, q)
            if all(x.bearish for x in (a,b,c,d)) and a.close > b.close > c.close > d.close:
                add("Four Falling Candles", "bearish", 4, "continuation", 78, variant, q)

    # Deduplicate exact name/direction/variant matches.
    unique = {}
    for r in results:
        unique[(r.name, r.direction, r.rule_variant)] = r
    return list(unique.values())


def trend_context(cs: list[Candle]) -> dict:
    closes = [c.close for c in cs]
    out = {}
    for period in (5, 10, 20):
        if len(closes) > period:
            out[f"price_change_{period}s_pct"] = round((closes[-1]/closes[-1-period]-1)*100, 3)
        elif period == 5 and len(closes) >= 5:
            out["price_change_5s_pct"] = round((closes[-1]/closes[0]-1)*100, 3)
        else:
            out[f"price_change_{period}s_pct"] = None
    return out


def confirmation(cs: list[Candle]) -> dict:
    last = cs[-1]
    prior = cs[:-1]
    avg_qty = statistics.mean([c.qty for c in prior if c.qty is not None]) if any(c.qty is not None for c in prior) else None
    avg_delivery = statistics.mean([c.delivery for c in prior if c.delivery is not None]) if any(c.delivery is not None for c in prior) else None
    delivery_qty = (last.qty * last.delivery / 100) if last.qty is not None and last.delivery is not None else None
    relative_volume = last.qty / avg_qty if last.qty is not None and avg_qty and avg_qty > 0 else None
    volume_score = None if relative_volume is None else round(min(100, max(0, relative_volume/2*100)), 1)
    delivery_score = None
    if last.delivery is not None and avg_delivery is not None:
        delivery_score = round(min(100, max(0, 50 + (last.delivery-avg_delivery)*2)), 1)
    available = [x for x in (volume_score, delivery_score) if x is not None]
    combined = round(sum(available)/len(available), 1) if available else None
    return {
        "relative_volume_vs_available_prior_candles": round(relative_volume, 3) if relative_volume is not None else None,
        "average_prior_delivery_pct_available_window": round(avg_delivery, 3) if avg_delivery is not None else None,
        "delivery_pct": last.delivery,
        "delivery_quantity_estimate": round(delivery_qty, 3) if delivery_qty is not None else None,
        "volume_component_score": volume_score,
        "delivery_component_score": delivery_score,
        "combined_confirmation_score_0_100": combined,
        "limitations": ["Available-window averages are not 5/20-session averages unless that many prior sessions are supplied."]
    }


def score_components(pattern: Pattern, cs: list[Candle]) -> dict:
    trend = trend_context(cs)
    change5 = trend.get("price_change_5s_pct")
    trend_score = None
    if change5 is not None:
        aligned = (change5 >= 0 if pattern.direction == "bullish" else change5 <= 0 if pattern.direction == "bearish" else None)
        trend_score = 65.0 if aligned else 35.0 if aligned is not None else None
    confirm = confirmation(cs)
    candle = cs[-1]
    volatility_pct = round((candle.high-candle.low)/candle.close*100, 3) if candle.close else None
    return {
        "pattern_quality_score": pattern.quality,
        "trend_context_score": trend_score,
        "volume_confirmation_score": confirm["volume_component_score"],
        "delivery_confirmation_score": confirm["delivery_component_score"],
        "volatility_context_score": min(100, round(volatility_pct*10, 1)) if volatility_pct is not None else None,
        "confirmation": confirm,
        "trend": trend,
        "volatility_range_pct": volatility_pct,
        "overall_score": None
    }


def build_output(data: dict[str, list[Candle]], strictness: str) -> dict:
    signals = []
    for symbol, cs in sorted(data.items()):
        for pat in detect_patterns(cs, strictness):
            comp = score_components(pat, cs)
            available = [comp[k] for k in ("pattern_quality_score","trend_context_score",
                         "volume_confirmation_score","delivery_confirmation_score","volatility_context_score")
                         if comp[k] is not None]
            comp["overall_score"] = round(sum(available)/len(available), 1) if available else None
            signals.append({
                "symbol": symbol,
                "pattern": pat.name,
                "direction": pat.direction,
                "pattern_family": pat.family,
                "pattern_candles": pat.candles,
                "signal_candle_index_1_based": len(cs),
                "entry": {"type": "signal_candle_close", "price": cs[-1].close, "date": cs[-1].date},
                "strictness": strictness,
                "rule_variant": pat.rule_variant,
                "rule_parameters": pat.parameters,
                "scores": comp,
                "performance": {
                    "bullish_target_pct": 8.0, "bearish_target_pct": -8.0,
                    "maximum_adverse_pct": -3.0 if pat.direction == "bullish" else 3.0 if pat.direction == "bearish" else None,
                    "evaluation_horizon_sessions": 5,
                    "status": "not_evaluated_future_bars_required"
                }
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
            "pattern_variations": ["base", "long_body_min_50pct", "long_body_min_60pct", "long_body_min_70pct", "long_body_min_80pct"],
            "all_matches_returned": True
        },
        "data_limitations": [
            "The input export contains a lookahead section selected using future outcomes; this engine ignores it completely.",
            "No future bars are present for target/adverse-movement evaluation.",
            "Five candles cannot support reliable 10-session or 20-session context or historical averages.",
            "The delivery quantity estimate is qty multiplied by delivery percentage; confirm units against the source feed.",
            "Candlestick names marked approximate are mechanical approximations and need domain review before research use.",
            "No transaction costs, slippage, circuit limits, or execution constraints are modelled."
        ],
        "signals": signals
    }


def main():
    ap = argparse.ArgumentParser(description="Scan OHLCV candles for mechanical candlestick patterns.")
    ap.add_argument("input", type=Path, help="Input trades_*.yaml export or OHLCV CSV")
    ap.add_argument("-o", "--output", type=Path, default=Path("signals.json"))
    ap.add_argument("--strictness", choices=("strict","moderate","relaxed"), default="moderate")
    args = ap.parse_args()
    data = parse_export(args.input) if args.input.suffix.lower() in (".yaml",".yml") else parse_csv(args.input)
    result = build_output(data, args.strictness)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(f"Scanned {len(data)} symbols; emitted {result['signals_count']} pattern matches.")
    print(f"JSON written to: {args.output}")


if __name__ == "__main__":
    main()
