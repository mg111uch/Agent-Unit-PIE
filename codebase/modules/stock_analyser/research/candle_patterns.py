"""Mechanical candlestick pattern detection (ported from
system_devpt_reports/stock_analyser/candlestick_pattern_detector.py).

Pure: bars in, pattern dicts out. No file I/O, no orders, no recommendations.
The rules and thresholds are the original ones; the per-variant duplicates are
collapsed to one entry per (name, direction), keeping the best quality.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass

FIELDS = ("open", "high", "low", "close", "qty", "turnover", "delivery")

PROFILES = {
    "strict": {"small_body_max": .10, "long_body_min": .65, "shadow_tol": .15,
               "gap_tol_pct": 0.0, "engulf_tol": 0.0},
    "moderate": {"small_body_max": .20, "long_body_min": .55, "shadow_tol": .25,
                 "gap_tol_pct": .10, "engulf_tol": .03},
    "relaxed": {"small_body_max": .30, "long_body_min": .45, "shadow_tol": .40,
                "gap_tol_pct": .25, "engulf_tol": .08},
}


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


def _number(value) -> float | None:
    if value is None or value == "":
        return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def candle_from_bar(bar: dict) -> Candle:
    """bhav-style row -> Candle (turnover/delivery aliases accepted)."""
    return Candle(
        float(bar["open"]), float(bar["high"]), float(bar["low"]), float(bar["close"]),
        _number(bar.get("qty")),
        _number(bar.get("turnover", bar.get("turnover_lacs"))),
        _number(bar.get("delivery", bar.get("deliv_per"))),
        str(bar.get("date") or "")[:10] or None)


def candle_shape(c: Candle, p: dict) -> tuple[bool, bool]:
    """(small_body, long_body) under the profile thresholds."""
    return c.body_ratio <= p["small_body_max"], c.body_ratio >= p["long_body_min"]


def detect_patterns(cs: list[Candle], strictness: str = "moderate",
                    custom: dict | None = None) -> list[dict]:
    """All mechanical matches on the LAST candle of ``cs`` (original rules)."""
    if not cs:
        return []
    p = PROFILES[strictness].copy()
    if custom:
        p.update(custom)
    variants = [("base", p)]
    for threshold in (.50, .60, .70, .80):
        q = p.copy()
        q["long_body_min"] = threshold
        variants.append((f"body_min_{int(threshold * 100)}pct", q))

    results: list[dict] = []
    n = len(cs)

    def add(name, direction, k, family, quality, variant, rules):
        results.append({"name": name, "direction": direction, "candles": k,
                        "family": family, "quality": round(max(0, min(100, quality)), 1),
                        "rule_variant": variant, "parameters": dict(rules)})

    for variant, q in variants:
        last = cs[-1]
        if last.body_ratio <= q["small_body_max"]:
            add("Doji", "both", 1, "indecision", 72, variant, q)
        if last.body_ratio >= q["long_body_min"]:
            add("Marubozu", "bullish" if last.bullish else "bearish", 1, "continuation", 78, variant, q)
        if last.lower >= max(last.body * 2, last.span * .55) and last.upper <= last.span * q["shadow_tol"]:
            add("Hammer", "bullish", 1, "reversal", 76, variant, q)
            add("Hanging Man", "bearish", 1, "reversal", 68, variant, q)
        if last.upper >= max(last.body * 2, last.span * .55) and last.lower <= last.span * q["shadow_tol"]:
            add("Inverted Hammer", "bullish", 1, "reversal", 72, variant, q)
            add("Shooting Star", "bearish", 1, "reversal", 76, variant, q)
        if last.body_ratio <= .35 and last.upper > last.body and last.lower > last.body:
            add("Spinning Top", "both", 1, "indecision", 60, variant, q)
        if last.body_ratio <= .15 and abs(last.upper - last.lower) <= last.span * .15:
            add("Four Price Doji", "both", 1, "indecision", 85, variant, q)

        if n >= 2:
            a, b = cs[-2], cs[-1]
            engulf_bull = (a.bearish and b.bullish and b.open <= a.close * (1 + q["engulf_tol"])
                           and b.close >= a.open * (1 - q["engulf_tol"]))
            engulf_bear = (a.bullish and b.bearish and b.open >= a.close * (1 - q["engulf_tol"])
                           and b.close <= a.open * (1 + q["engulf_tol"]))
            if engulf_bull:
                add("Bullish Engulfing", "bullish", 2, "reversal", 88, variant, q)
            if engulf_bear:
                add("Bearish Engulfing", "bearish", 2, "reversal", 88, variant, q)
            inside = (min(a.open, a.close) <= min(b.open, b.close)
                      and max(b.open, b.close) <= max(a.open, a.close))
            if a.bearish and b.bullish and inside:
                add("Bullish Harami", "bullish", 2, "reversal", 72, variant, q)
            if a.bullish and b.bearish and inside:
                add("Bearish Harami", "bearish", 2, "reversal", 72, variant, q)
            if a.bearish and b.bullish and b.open < a.low and b.close > (a.open + a.close) / 2:
                add("Piercing Line", "bullish", 2, "reversal", 80, variant, q)
            if a.bullish and b.bearish and b.open > a.high and b.close < (a.open + a.close) / 2:
                add("Dark Cloud Cover", "bearish", 2, "reversal", 80, variant, q)
            if a.bearish and b.bullish and abs(b.open - a.close) / max(a.close, 1e-9) <= q["gap_tol_pct"] / 100 and b.close > (a.open + a.close) / 2:
                add("Bullish Counterattack", "bullish", 2, "reversal", 65, variant, q)
            if a.bullish and b.bearish and abs(b.open - a.close) / max(a.close, 1e-9) <= q["gap_tol_pct"] / 100 and b.close < (a.open + a.close) / 2:
                add("Bearish Counterattack", "bearish", 2, "reversal", 65, variant, q)
            if a.bullish and b.bullish and b.open > a.open and b.close > a.close:
                add("Bullish Meeting/Continuation", "bullish", 2, "continuation", 62, variant, q)
            if a.bearish and b.bearish and b.open < a.open and b.close < a.close:
                add("Bearish Meeting/Continuation", "bearish", 2, "continuation", 62, variant, q)
            if a.body_ratio > .5 and b.body_ratio < .3 and b.high < a.high and b.low > a.low:
                add("Inside Bar", "both", 2, "consolidation", 65, variant, q)
            if a.bearish and b.bullish and b.low < a.low and b.close > a.close:
                add("Tweezer Bottom", "bullish", 2, "reversal", 70, variant, q)
            if a.bullish and b.bearish and abs(b.high - a.high) / max(a.high, 1e-9) <= .003:
                add("Tweezer Top", "bearish", 2, "reversal", 70, variant, q)

        if n >= 3:
            a, b, c = cs[-3:]
            small_b, _ = candle_shape(b, q)
            if a.bearish and small_b and c.bullish and c.close > (a.open + a.close) / 2:
                add("Morning Star", "bullish", 3, "reversal", 90, variant, q)
            if a.bullish and small_b and c.bearish and c.close < (a.open + a.close) / 2:
                add("Evening Star", "bearish", 3, "reversal", 90, variant, q)
            if a.bearish and b.bullish and c.bullish and c.close > b.close > a.open:
                add("Three White Soldiers", "bullish", 3, "continuation", 88, variant, q)
            if a.bullish and b.bearish and c.bearish and c.close < b.close < a.open:
                add("Three Black Crows", "bearish", 3, "continuation", 88, variant, q)
            if all(x.bullish for x in (a, b, c)) and a.close < b.close < c.close and a.open < b.open < c.open:
                add("Three Advancing Soldiers", "bullish", 3, "continuation", 82, variant, q)
            if all(x.bearish for x in (a, b, c)) and a.close > b.close > c.close and a.open > b.open > c.open:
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
            a, b, c, d = cs[-4:]
            if a.bearish and b.body_ratio < .3 and c.body_ratio < .3 and d.bullish and d.close > (a.open + a.close) / 2:
                add("Bullish Four-Candle Reversal", "bullish", 4, "reversal", 70, variant, q)
            if a.bullish and b.body_ratio < .3 and c.body_ratio < .3 and d.bearish and d.close < (a.open + a.close) / 2:
                add("Bearish Four-Candle Reversal", "bearish", 4, "reversal", 70, variant, q)
            if all(x.bullish for x in (a, b, c, d)) and a.close < b.close < c.close < d.close:
                add("Four Rising Candles", "bullish", 4, "continuation", 78, variant, q)
            if all(x.bearish for x in (a, b, c, d)) and a.close > b.close > c.close > d.close:
                add("Four Falling Candles", "bearish", 4, "continuation", 78, variant, q)

    unique = {}
    for r in results:
        key = (r["name"], r["direction"])
        if key not in unique or r["quality"] > unique[key]["quality"]:
            unique[key] = r
    return list(unique.values())


def candle_signals(bars: list[dict], strictness: str = "moderate") -> list[dict]:
    """Best match per (name, direction) for the last bar, sorted by quality."""
    candles = [candle_from_bar(b) for b in bars]
    return sorted(detect_patterns(candles, strictness),
                  key=lambda p: -p["quality"])


def bullish_signal(bars: list[dict], strictness: str = "moderate",
                   min_quality: float = 70.0) -> dict | None:
    """Strongest bullish/both pattern on the last bar, or None."""
    for pat in candle_signals(bars, strictness):
        if pat["direction"] in ("bullish", "both") and pat["quality"] >= min_quality:
            return pat
    return None


def bearish_signal(bars: list[dict], strictness: str = "moderate",
                   min_quality: float = 70.0) -> dict | None:
    """Strongest bearish/both pattern on the last bar, or None."""
    for pat in candle_signals(bars, strictness):
        if pat["direction"] in ("bearish", "both") and pat["quality"] >= min_quality:
            return pat
    return None


def select_bullish(bars: list[dict], strictness: str = "moderate",
                   min_quality: float = 80.0, require_volume: bool = True,
                   min_rel_volume: float = 1.2, require_delivery: bool = True,
                   require_context: bool = True) -> dict | None:
    """Strict bullish selection with confirmation and structural context.

    Recommendations from CANDLE_GATE_REPORT: strictly bullish direction (no
    'both'/Doji), quality floor, relative-volume and delivery confirmation, and
    context = close at/above the 20-DMA with a positive 20-session trend.
    Returns {"pattern", "rel_volume", "delivery", "median_delivery", "dma20",
    "change20_pct"} or None.
    """
    if not bars:
        return None
    candles = [candle_from_bar(b) for b in bars]
    best = next((p for p in sorted(detect_patterns(candles, strictness),
                                   key=lambda p: -p["quality"])
                 if p["direction"] == "bullish" and p["quality"] >= min_quality), None)
    if best is None:
        return None
    last, prior = candles[-1], candles[:-1]
    prior_qty = [c.qty for c in prior if c.qty is not None]
    rel_vol = (last.qty / (sum(prior_qty) / len(prior_qty))
               if last.qty is not None and prior_qty else None)
    prior_del = [c.delivery for c in prior if c.delivery is not None]
    median_del = statistics.median(prior_del) if prior_del else None
    close = last.close
    dma20 = statistics.mean([c.close for c in candles[-20:]]) if len(candles) >= 20 else None
    change20 = (close / candles[-21].close - 1) * 100 if len(candles) >= 21 else None
    if require_volume and (rel_vol is None or rel_vol < min_rel_volume):
        return None
    if require_delivery and last.delivery is not None and median_del is not None \
            and last.delivery < median_del:
        return None
    if require_context and not (dma20 is not None and close >= dma20
                                and change20 is not None and change20 > 0):
        return None
    return {"pattern": best,
            "rel_volume": round(rel_vol, 3) if rel_vol is not None else None,
            "delivery": last.delivery,
            "median_delivery": median_del,
            "dma20": round(dma20, 3) if dma20 is not None else None,
            "change20_pct": round(change20, 3) if change20 is not None else None}
