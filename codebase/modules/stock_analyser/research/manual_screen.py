"""Manual-strategy candidate screener: P1-P5 mechanical patterns.

CANDIDATES ONLY. The screener proposes names by exact mechanical rules; a
human confirms or rejects each one on the chart. Nothing here auto-trades,
writes a journal row, or touches the DB: ``bhav_copy.db`` is read via
``nse_bhav.load_bhav`` and never written.

Definitions (daily bars, from MANUAL_STRATEGY.md §2):
- P1 base breakout: >=30-session base ending before the breakout session,
  base range (max high - min low)/close_base_end <= 12%, breakout close above
  the base high, breakout volume >= 1.5x the prior 20-session average.
- P2 bull flag: >=15% impulse over 10 sessions, then a 3-15 bar flag holding
  >=94% of the impulse high, flag close range <=6%, contracting volume.
- P3 double bottom: two lows within 3% (>=10 sessions apart, within the last
  120 sessions), neckline break in the last 3 sessions.
- P4 support bounce: price within 1% of the 50-DMA or a prior swing low,
  bullish engulfing/hammer candle, after a <=15% 20-session base.
- P5 gap continuation: gap-up day t (open[t] >= 1.02 * close[t-1]) within the
  last 5 sessions, gap holds day 1 (close[t] >= open[t] - 0.25*(open[t] -
  close[t-1])), and no fill through asof (min low[t..asof] > close[t-1]).

Prev close for gaps is computed from the close series (``shift(1)``), never
from the ``prev_close`` column: it is not rebased on ex-dates.

Trade guardrails (risk <=1%, R:R >=2:1 net of tariff, >=8% minimum target,
time stop) live in MANUAL_STRATEGY.md and are operator decisions. Each output
carries ``target_pct`` so the operator can apply the >=8% filter manually.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import pandas as pd

from data.nse_bhav import load_bhav
from research import filter_v1

PROJECT_ROOT = Path(__file__).resolve().parents[4]
N500_PATH = PROJECT_ROOT / "data" / "ind_nifty500list.csv"
# O2 (2026-12-22): detector semantics version. v2 = P2 emits breakout_confirmed
# and freezes a confirmed breakout's target at the trigger. Bump on any detector
# change; it is written into every candidate and into the screen cache key.
DETECTOR_VERSION = "v2"
BASE_SESSIONS = 30
MAX_BASE_RANGE = 0.12
VOL_MULTIPLE = 1.5
VOL_LOOKBACK = 20
GAP_MIN_PCT = 0.02
GAP_HOLD_FRACTION = 0.25
GAP_WINDOW = 5
P2_IMPULSE_PCT = 0.15
P2_IMPULSE_LOOKBACK = 10
P2_FLAG_MAX_BARS = 15
P2_FLAG_MIN_BARS = 3
P2_FLAG_RANGE = 0.06
P2_FLAG_FLOOR = 0.94
P3_LOOKBACK = 120
P3_LOW_TOL = 0.03
P4_SUPPORT_TOL = 0.01
P4_BASE_RANGE = 0.15
P6_LOOKBACK = 250
P7_DMA_FAST = 20
P7_DMA_SLOW = 50
P8_SQUEEZE_BARS = 7
P9_CUP_MAX = 120
P13_MIDDLE_BARS = 3
P13_LOOSE_TOL = 0.02
RESULT_FIELDS = [
    "symbol", "pattern", "trigger_date", "close", "invalidation", "target", "target_pct",
    "base_high", "base_range_pct", "vol_ratio", "gap_ref", "gap_pct",
    "rs_pct20", "weekly_pass", "weekly_sma20", "quality_score",
    "filter_verdict", "filter_reasons", "level",
    "breakout_confirmed", "detector_version",
]


def _r4(value) -> float:
    return round(float(value), 4)


def _prep(df: pd.DataFrame, asof) -> pd.DataFrame:
    d = df.copy()
    d["date"] = pd.to_datetime(d["date"])
    d = d[d["date"] <= pd.to_datetime(asof)].sort_values("date")
    return d.reset_index(drop=True)


def _symbol(df: pd.DataFrame) -> str:
    return str(df["symbol"].iloc[0]) if "symbol" in df.columns and len(df) else ""


def detect_p1(df: pd.DataFrame, asof) -> dict | None:
    """P1 base breakout at asof (breakout session within the last 3 sessions)."""
    d = _prep(df, asof)
    if len(d) < BASE_SESSIONS + 1:
        return None
    for i in range(len(d) - 1, len(d) - 4, -1):
        if i < BASE_SESSIONS:
            continue
        base = d.iloc[i - BASE_SESSIONS:i]
        close_base_end = float(d.iloc[i - 1]["close"])
        if not math.isfinite(close_base_end) or close_base_end <= 0:
            continue
        base_high = float(base["high"].max())
        base_low = float(base["low"].min())
        if not (math.isfinite(base_high) and math.isfinite(base_low)):
            continue
        base_range_pct = (base_high - base_low) / close_base_end
        if base_range_pct > MAX_BASE_RANGE:
            continue
        close_i = float(d.iloc[i]["close"])
        if not close_i > base_high:
            continue
        prior_qty = d.iloc[max(0, i - VOL_LOOKBACK):i]["qty"]
        avg_qty = float(prior_qty.mean()) if len(prior_qty) else float("nan")
        if not math.isfinite(avg_qty) or avg_qty <= 0:
            continue
        vol_ratio = float(d.iloc[i]["qty"]) / avg_qty
        if vol_ratio < VOL_MULTIPLE:
            continue
        return {
            "symbol": _symbol(d),
            "pattern": "P1_base_breakout",
            "trigger_date": d.iloc[i]["date"].strftime("%Y-%m-%d"),
            "close": _r4(close_i),
            "base_high": _r4(base_high),
            "base_range_pct": _r4(base_range_pct),
            "vol_ratio": _r4(vol_ratio),
            "invalidation": _r4(base_high),
            "level": _r4(base_high),
            "target": _r4(close_i + (base_high - base_low)),
        }
    return None


def detect_p5(df: pd.DataFrame, asof) -> dict | None:
    """P5 gap-up continuation with no fill through asof."""
    d = _prep(df, asof)
    if len(d) < 3:
        return None
    for t in range(len(d) - 1, max(len(d) - 1 - GAP_WINDOW, 0), -1):
        if t < 1:
            continue
        gap_ref = float(d.iloc[t - 1]["close"])
        open_t = float(d.iloc[t]["open"])
        close_t = float(d.iloc[t]["close"])
        high_t = float(d.iloc[t]["high"])
        if not all(math.isfinite(x) for x in (gap_ref, open_t, close_t, high_t)) or gap_ref <= 0:
            continue
        if open_t < gap_ref * (1 + GAP_MIN_PCT):
            continue
        if close_t < open_t - GAP_HOLD_FRACTION * (open_t - gap_ref):
            continue
        if float(d.iloc[t:]["low"].min()) <= gap_ref:  # gap filled
            continue
        return {
            "symbol": _symbol(d),
            "pattern": "P5_gap_continuation",
            "trigger_date": d.iloc[t]["date"].strftime("%Y-%m-%d"),
            "close": _r4(d.iloc[-1]["close"]),
            "gap_ref": _r4(gap_ref),
            "gap_pct": _r4((open_t - gap_ref) / gap_ref),
            "invalidation": _r4(gap_ref),
            "level": None,
            "target": _r4(high_t + (open_t - gap_ref)),
        }
    return None


def detect_p2(df: pd.DataFrame, asof) -> dict | None:
    """P2 bull flag: >=15% impulse in 10 sessions, then a tight contracting flag."""
    d = _prep(df, asof)
    n = len(d)
    if n < P2_IMPULSE_LOOKBACK + P2_FLAG_MIN_BARS + 1:
        return None
    closes = d["close"].to_numpy(float)
    highs = d["high"].to_numpy(float)
    lows = d["low"].to_numpy(float)
    qtys = d["qty"].to_numpy(float)
    first = max(P2_IMPULSE_LOOKBACK, n - 1 - (P2_FLAG_MAX_BARS + 3))
    for t0 in range(first, n - 1 - P2_FLAG_MIN_BARS + 1):
        anchor = closes[t0 - P2_IMPULSE_LOOKBACK]
        if not math.isfinite(anchor) or anchor <= 0:
            continue
        if closes[t0] < anchor * (1 + P2_IMPULSE_PCT):
            continue
        impulse_high = float(closes[t0])
        impulse_low = float(lows[max(0, t0 - 9):t0 + 1].min())
        impulse_qty = float(qtys[max(0, t0 - 9):t0 + 1].mean())
        flag_end = min(n - 1, t0 + P2_FLAG_MAX_BARS)
        if flag_end - t0 < P2_FLAG_MIN_BARS:
            continue
        flag = d.iloc[t0 + 1:flag_end + 1]
        flag_closes = flag["close"].to_numpy(float)
        if float(flag_closes.min()) < impulse_high * P2_FLAG_FLOOR:
            continue
        if (float(flag_closes.max()) - float(flag_closes.min())) / impulse_high > P2_FLAG_RANGE:
            continue
        flag_qty = float(flag["qty"].mean())
        if not (math.isfinite(flag_qty) and flag_qty < impulse_qty):
            continue
        flag_high = float(flag["high"].max())
        flag_low = float(flag["low"].min())
        breakout = None
        for k in range(n - 1, max(n - 4, flag_end), -1):
            if closes[k] > flag_high:
                breakout = k
                break
        if n - 1 > flag_end and breakout is None:
            continue
        # O2 (2026-12-22): an unbroken flag (flag_end == n-1) used to emit a
        # trigger with no breakout. Mark it; only a CONFIRMED breakout gets a
        # target frozen at the trigger, the unconfirmed one stays provisional
        # (close-as-of) so locked-trial behaviour is unchanged.
        confirmed = breakout is not None
        trigger = breakout if confirmed else n - 1
        close_asof = float(closes[n - 1])
        target = (float(closes[trigger]) if confirmed else close_asof) + (impulse_high - impulse_low)
        return {
            "symbol": _symbol(d),
            "pattern": "P2_bull_flag",
            "trigger_date": d.iloc[trigger]["date"].strftime("%Y-%m-%d"),
            "close": _r4(close_asof),
            "base_high": None,
            "gap_ref": None,
            "invalidation": _r4(flag_low),
            "level": _r4(flag_high),
            "target": _r4(target),
            "breakout_confirmed": confirmed,
        }
    return None


def detect_p3(df: pd.DataFrame, asof) -> dict | None:
    """P3 double bottom: two lows within 3%, neckline break in the last 3 sessions."""
    d = _prep(df, asof)
    n = len(d)
    if n < 40:
        return None
    start = max(0, n - P3_LOOKBACK)
    first_end = n - 30
    if first_end <= start:
        return None
    l1 = int(d["low"].iloc[start:first_end + 1].idxmin())
    l2_start = l1 + 10
    if l2_start > n - 3:
        return None
    l2 = int(d["low"].iloc[l2_start:n - 2].idxmin())
    low1 = float(d.iloc[l1]["low"])
    low2 = float(d.iloc[l2]["low"])
    if low1 <= 0 or abs(low2 / low1 - 1) > P3_LOW_TOL:
        return None
    neckline = float(d["close"].iloc[l1:l2 + 1].max())
    trigger = None
    for k in range(n - 3, n):
        if k >= 0 and float(d.iloc[k]["close"]) > neckline:
            trigger = k
            break
    if trigger is None:
        return None
    floor = min(low1, low2)
    return {
        "symbol": _symbol(d),
        "pattern": "P3_double_bottom",
        "trigger_date": d.iloc[trigger]["date"].strftime("%Y-%m-%d"),
        "close": _r4(float(d.iloc[n - 1]["close"])),
        "base_high": None,
        "gap_ref": None,
        "invalidation": _r4(floor * 0.99),
        "level": _r4(neckline),
        "target": _r4(neckline + (neckline - floor)),
    }


def detect_p4(df: pd.DataFrame, asof) -> dict | None:
    """P4 support bounce: 50-DMA/swing support + engulfing or hammer after a base."""
    d = _prep(df, asof)
    n = len(d)
    if n < 51:
        return None
    for t in range(n - 1, max(n - 4, 49), -1):
        close_t = float(d.iloc[t]["close"])
        open_t = float(d.iloc[t]["open"])
        high_t = float(d.iloc[t]["high"])
        low_t = float(d.iloc[t]["low"])
        if not math.isfinite(close_t) or close_t <= 0:
            continue
        swing_low = float(d["low"].iloc[t - 50:t - 9].min())
        sma50 = float(d["close"].iloc[t - 49:t + 1].mean())
        support_candidates = [v for v in (swing_low, sma50)
                              if math.isfinite(v) and abs(v / close_t - 1) <= P4_SUPPORT_TOL]
        if not support_candidates:
            continue
        support = min(support_candidates, key=lambda v: abs(v - close_t))
        prev_open = float(d.iloc[t - 1]["open"])
        prev_close = float(d.iloc[t - 1]["close"])
        engulfing = close_t > open_t and close_t > prev_open and open_t < prev_close
        body = abs(close_t - open_t)
        lower_shadow = min(open_t, close_t) - low_t
        hammer = lower_shadow >= 2 * body and close_t >= low_t + 0.75 * (high_t - low_t)
        if not (engulfing or hammer):
            continue
        base = d.iloc[t - 20:t]
        if (float(base["high"].max()) - float(base["low"].min())) / close_t > P4_BASE_RANGE:
            continue
        return {
            "symbol": _symbol(d),
            "pattern": "P4_support_bounce",
            "trigger_date": d.iloc[t]["date"].strftime("%Y-%m-%d"),
            "close": _r4(close_t),
            "base_high": _r4(support),
            "gap_ref": None,
            "invalidation": _r4(support * 0.99),
            "level": None,
            "target": _r4(float(d["high"].iloc[t - 50:t + 1].max())),
        }
    return None


def _n500_symbols() -> set[str]:
    path = N500_PATH if N500_PATH.exists() else Path("data/ind_nifty500list.csv")
    frame = pd.read_csv(path)
    col = next(c for c in frame.columns if c.strip().lower() == "symbol")
    return {str(s).strip() for s in frame[col].dropna()}


def benchmark_series(panel: pd.DataFrame) -> pd.Series:
    """Equal-weight daily benchmark: mean pct change across symbols present, cumulative.

    The panel it receives defines the universe; callers bound compute by passing
    the screen universe's rows (same symbols used for the RS percentile).
    """
    if panel.empty:
        return pd.Series(dtype=float)
    p = panel.dropna(subset=["symbol", "date", "close"]).sort_values(["symbol", "date"])
    pct = p.groupby("symbol")["close"].pct_change()
    daily = pct.groupby(p["date"]).mean().fillna(0.0)
    return (1.0 + daily).cumprod()


def rs_percentile(returns: dict) -> dict:
    """Percentile rank 0-100 of each symbol's return among the universe."""
    clean = {}
    for key, value in returns.items():
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        if math.isfinite(number):
            clean[key] = number
    if not clean:
        return {}
    ranks = pd.Series(clean).rank(pct=True) * 100
    return {key: round(float(value), 4) for key, value in ranks.items()}


def weekly_pass(df: pd.DataFrame) -> tuple[bool, float | None]:
    """Weekly close above its 20-week SMA (ISO weeks, last close per week)."""
    d = df.copy()
    d["date"] = pd.to_datetime(d["date"])
    d = d.sort_values("date")
    iso = d["date"].dt.isocalendar()
    weekly = d.groupby([iso["year"], iso["week"]])["close"].last()
    if len(weekly) < 20:
        return False, None
    sma = float(weekly.rolling(20).mean().iloc[-1])
    return bool(float(weekly.iloc[-1]) > sma), round(sma, 4)


def detect_p6(df: pd.DataFrame, asof) -> dict | None:
    """P6 52-week high breakout: close clears the prior 250-session high on volume."""
    d = _prep(df, asof)
    n = len(d)
    if n < P6_LOOKBACK + 2:
        return None
    closes = d["close"].to_numpy(float)
    highs = d["high"].to_numpy(float)
    lows = d["low"].to_numpy(float)
    qtys = d["qty"].to_numpy(float)
    prior_high = float(highs[-P6_LOOKBACK - 1:-1].max())
    close = float(closes[-1])
    base_qty = float(qtys[-21:-1].mean())
    vol_ratio = float(qtys[-1] / base_qty) if base_qty else 0.0
    if not (close > prior_high and vol_ratio >= VOL_MULTIPLE):
        return None
    return {"symbol": _symbol(d), "pattern": "P6_52w_breakout",
            "trigger_date": d.iloc[-1]["date"].strftime("%Y-%m-%d"),
            "close": _r4(close), "base_high": _r4(prior_high), "gap_ref": None,
            "invalidation": _r4(float(lows[-10:].min())), "level": _r4(prior_high),
            "target": _r4(close + (close - float(lows[-20:].min()))),
            "vol_ratio": _r4(vol_ratio)}


def detect_p7(df: pd.DataFrame, asof) -> dict | None:
    """P7 pullback to the 20-DMA in an uptrend, with a bullish reversal bar."""
    d = _prep(df, asof)
    n = len(d)
    if n < P7_DMA_SLOW + 2:
        return None
    closes = d["close"].to_numpy(float)
    highs = d["high"].to_numpy(float)
    lows = d["low"].to_numpy(float)
    close = float(closes[-1])
    dma20 = float(closes[-P7_DMA_FAST:].mean())
    dma50 = float(closes[-P7_DMA_SLOW:].mean())
    bullish = close > float(d["open"].to_numpy(float)[-1])
    if not (dma20 > dma50 and abs(close / dma20 - 1) <= P4_SUPPORT_TOL and bullish):
        return None
    target = max(float(highs[-20:].max()), close * 1.08)
    return {"symbol": _symbol(d), "pattern": "P7_pullback_20dma",
            "trigger_date": d.iloc[-1]["date"].strftime("%Y-%m-%d"),
            "close": _r4(close), "base_high": None, "gap_ref": None,
            "invalidation": _r4(min(float(lows[-3:].min()), dma20 * 0.98)),
            "level": _r4(dma20), "target": _r4(target)}


def detect_p8(df: pd.DataFrame, asof) -> dict | None:
    """P8 squeeze breakout: prior bar was the narrowest of 7 (or an inside day),
    today closes above its high."""
    d = _prep(df, asof)
    n = len(d)
    if n < P8_SQUEEZE_BARS + 2:
        return None
    highs = d["high"].to_numpy(float)
    lows = d["low"].to_numpy(float)
    closes = d["close"].to_numpy(float)
    prev = n - 2
    rng = highs - lows
    squeeze = rng[prev] <= rng[prev - P8_SQUEEZE_BARS + 1:prev + 1].min()
    inside = highs[prev] <= highs[prev - 1] and lows[prev] >= lows[prev - 1]
    if not ((squeeze or inside) and closes[-1] > highs[prev]):
        return None
    return {"symbol": _symbol(d), "pattern": "P8_nr7_breakout",
            "trigger_date": d.iloc[-1]["date"].strftime("%Y-%m-%d"),
            "close": _r4(float(closes[-1])), "base_high": None, "gap_ref": None,
            "invalidation": _r4(float(lows[prev])), "level": _r4(float(highs[prev])),
            "target": _r4(float(closes[-1]) + 2 * (highs[prev] - lows[prev]))}


def detect_p9(df: pd.DataFrame, asof) -> dict | None:
    """P9 cup-with-handle (coarse proxy): rounded base, short handle, breakout close."""
    d = _prep(df, asof)
    n = len(d)
    if n < 30:
        return None
    w = d.iloc[max(0, n - P9_CUP_MAX):].reset_index(drop=True)
    m = len(w)
    highs = w["high"].to_numpy(float)
    lows = w["low"].to_numpy(float)
    closes = w["close"].to_numpy(float)
    left_i = int(highs[:m - 20].argmax())
    trough_i = int(lows[left_i + 5:m - 5].argmin()) + left_i + 5
    right_i = int(highs[trough_i + 3:m - 2].argmax()) + trough_i + 3
    left, trough, right = highs[left_i], lows[trough_i], highs[right_i]
    if not (trough <= left * 0.92 and right >= left * 0.97):
        return None
    handle = w.iloc[right_i + 1:]
    if not (3 <= len(handle) <= 12):
        return None
    if handle["high"].max() > right * 1.02 \
            or handle["low"].min() < trough + 0.5 * (right - trough):
        return None
    close = float(closes[-1])
    if close <= right:
        return None
    return {"symbol": _symbol(w), "pattern": "P9_cup_handle",
            "trigger_date": w.iloc[-1]["date"].strftime("%Y-%m-%d"),
            "close": _r4(close), "base_high": _r4(left), "gap_ref": None,
            "invalidation": _r4(float(handle["low"].min())), "level": _r4(right),
            "target": _r4(close + (right - trough))}


def detect_p10(df: pd.DataFrame, asof) -> dict | None:
    """P10 morning star: 3-bar bullish reversal (down, indecision, strong up)."""
    d = _prep(df, asof)
    n = len(d)
    if n < 5:
        return None
    o = d["open"].to_numpy(float)
    h = d["high"].to_numpy(float)
    l = d["low"].to_numpy(float)
    c = d["close"].to_numpy(float)
    b1 = n - 3
    body1 = abs(c[b1] - o[b1])
    rng2 = h[b1 + 1] - l[b1 + 1]
    body2 = abs(c[b1 + 1] - o[b1 + 1])
    if not (c[b1] < o[b1] and body1 > 0):
        return None
    if not (body2 <= 0.35 * rng2 if rng2 > 0 else body2 == 0):
        return None
    midpoint = (o[b1] + c[b1]) / 2
    if not (c[b1 + 2] > o[b1 + 2] and c[b1 + 2] > midpoint):
        return None
    target = max(float(h[max(0, n - 20):].max()), float(c[-1]) * 1.08)
    return {"symbol": _symbol(d), "pattern": "P10_morning_star",
            "trigger_date": d.iloc[-1]["date"].strftime("%Y-%m-%d"),
            "close": _r4(float(c[-1])), "base_high": None, "gap_ref": None,
            "invalidation": _r4(float(l[b1:].min())), "level": _r4(midpoint),
            "target": _r4(target)}


def detect_p11(df: pd.DataFrame, asof) -> dict | None:
    """P11 three white soldiers: three strong consecutive bullish closes."""
    d = _prep(df, asof)
    n = len(d)
    if n < 3:
        return None
    o = d["open"].to_numpy(float)
    h = d["high"].to_numpy(float)
    l = d["low"].to_numpy(float)
    c = d["close"].to_numpy(float)
    for i in range(n - 3, n):
        rng = h[i] - l[i]
        if not (c[i] > o[i] and c[i] >= h[i] - 0.25 * rng):
            return None
        if i > n - 3 and not (c[i] > c[i - 1] and o[i - 1] <= o[i] <= c[i - 1]):
            return None
    invalidation = float(l[n - 3:].min())
    return {"symbol": _symbol(d), "pattern": "P11_three_soldiers",
            "trigger_date": d.iloc[-1]["date"].strftime("%Y-%m-%d"),
            "close": _r4(float(c[-1])), "base_high": None, "gap_ref": None,
            "invalidation": _r4(invalidation), "level": _r4(float(h[-3:].max())),
            "target": _r4(float(c[-1]) + 2 * (float(c[-1]) - invalidation))}


def detect_p12(df: pd.DataFrame, asof) -> dict | None:
    """P12 bearish reversal flag (REVIEW ONLY): bearish engulfing or shooting star."""
    d = _prep(df, asof)
    n = len(d)
    if n < 3:
        return None
    o = d["open"].to_numpy(float)
    h = d["high"].to_numpy(float)
    l = d["low"].to_numpy(float)
    c = d["close"].to_numpy(float)
    prev_bull = c[n - 2] > o[n - 2]
    engulf = (c[-1] < o[-1] and prev_bull and o[-1] >= c[n - 2] and c[-1] <= o[n - 2])
    rng = h[-1] - l[-1]
    body = abs(c[-1] - o[-1])
    upper = h[-1] - max(o[-1], c[-1])
    lower = min(o[-1], c[-1]) - l[-1]
    star = (rng > 0 and upper >= 2 * max(body, 1e-9) and lower <= 0.3 * rng
            and c[-1] < o[-1])
    if not (engulf or star):
        return None
    return {"symbol": _symbol(d), "pattern": "P12_bearish_reversal", "review_only": True,
            "trigger_date": d.iloc[-1]["date"].strftime("%Y-%m-%d"),
            "close": _r4(float(c[-1])), "base_high": None, "gap_ref": None,
            "invalidation": _r4(float(l[-1])), "level": _r4(float(h[-1])),
            "target": _r4(float(l[-1]))}


def detect_p13(df: pd.DataFrame, asof) -> dict | None:
    """P13 rising three methods (LOOSE): green, three falling candles, green
    closing above the first green's close. The middle candles may pierce the
    first candle's range by up to P13_LOOSE_TOL of its close."""
    d = _prep(df, asof)
    n = len(d)
    if n < P13_MIDDLE_BARS + 2:
        return None
    o = d["open"].to_numpy(float)
    h = d["high"].to_numpy(float)
    l = d["low"].to_numpy(float)
    c = d["close"].to_numpy(float)
    first, last = n - P13_MIDDLE_BARS - 2, n - 1
    if not (c[first] > o[first] and c[last] > o[last]):
        return None
    if not all(c[i] < o[i] for i in range(first + 1, last)):
        return None
    if float(l[first + 1:last].min()) < l[first] - c[first] * P13_LOOSE_TOL:
        return None
    if c[last] <= c[first]:
        return None
    invalidation = float(l[first:last].min())
    return {"symbol": _symbol(d), "pattern": "P13_rising_three",
            "trigger_date": d.iloc[-1]["date"].strftime("%Y-%m-%d"),
            "close": _r4(float(c[last])), "base_high": _r4(float(h[first])),
            "gap_ref": None, "invalidation": _r4(invalidation),
            "level": _r4(float(h[first:last].max())),
            "target": _r4(float(c[last]) + 2 * (float(c[last]) - invalidation))}


def quality_score(candidate: dict, df: pd.DataFrame, rs_pct: float | None = None) -> float:
    """Deterministic 0-100 review-queue score (PAPER plan §2 item 4).

    P1 = tightness 40*(1-range/0.12) + duration 20*(base 30 sessions) +
    volume 20*min(1,(vol_ratio-1)/1.5) + proximity 20*(1-dist_to_52w_high/0.10).
    P5 = gap 30*(1 if 2%<=gap<=5% else 0.3) + hold 30*(day-1 close>=open) + RS 40*rs/100.
    """
    d = df.copy()
    d["date"] = pd.to_datetime(d["date"])
    high52 = float(d["high"].tail(250).max()) if len(d) else float("nan")
    close = float(candidate.get("close") or 0)
    if candidate.get("pattern") == "P1_base_breakout":
        tight = 40 * max(0.0, 1 - float(candidate.get("base_range_pct") or 0) / 0.12)
        duration = 20.0  # base is always 30 sessions -> the cap term is constant
        volume = 20 * min(1.0, max(0.0, (float(candidate.get("vol_ratio") or 0) - 1) / 1.5))
        dist = (high52 - close) / close if close else 1.0
        proximity = 20 * max(0.0, 1 - dist / 0.10)
        score = tight + duration + volume + proximity
    elif candidate.get("pattern") == "P5_gap_continuation":
        gap = float(candidate.get("gap_pct") or 0)
        gap_quality = 30 * (1.0 if 0.02 <= gap <= 0.05 else 0.3)
        trigger = str(candidate.get("trigger_date") or "")
        row = d[d["date"].dt.strftime("%Y-%m-%d") == trigger]
        hold = 30.0 if len(row) and float(row.iloc[0]["close"]) >= float(row.iloc[0]["open"]) else 0.0
        rs = 40 * (float(rs_pct) if rs_pct is not None else 0) / 100
        score = gap_quality + hold + rs
    else:
        # P2/P3/P4 have no frozen numeric formula. Documented simple mix:
        # 50% RS percentile + 25 if weekly structure passes + 25 scaled by
        # reward:risk to target (capped at 2R) using the candidate's own levels.
        rs = float(rs_pct) if rs_pct is not None else 0.0
        weekly = 25 if candidate.get("weekly_pass") else 0
        risk = close - float(candidate.get("invalidation") or 0)
        reward = float(candidate.get("target") or 0) - close
        rr = 25 * min(1.0, max(0.0, reward / risk / 2)) if risk > 0 and reward > 0 else 0.0
        score = 0.5 * rs + weekly + rr
    return round(max(0.0, min(100.0, score)), 1)


def _screen_frame(df: pd.DataFrame, asof_ts, universe: str, min_avg_turnover_lacs: float) -> tuple[list[dict], int]:
    df = df[df["date"] <= asof_ts]
    frame_max = df["date"].max() if len(df) else None
    symbols = set(df["symbol"].dropna().unique())
    if universe == "n500":
        symbols &= _n500_symbols()
    series = {}
    for symbol in sorted(symbols):
        sdf = df[df["symbol"] == symbol].sort_values("date")
        if len(sdf) < VOL_LOOKBACK:
            continue
        # O3 (2026-12-22): a suspended/delisted name must not look fresh. The
        # frame max date is <= asof, so this also handles non-session asof
        # dates. Dropped symbols are not counted as scanned (the caller's
        # second value is "scanned", not "skipped").
        if frame_max is not None and sdf["date"].iloc[-1] < frame_max:
            continue
        adv = float(sdf["turnover_lacs"].tail(VOL_LOOKBACK).mean())
        if not math.isfinite(adv) or adv < min_avg_turnover_lacs:
            continue
        series[symbol] = sdf
    returns = {}
    for symbol, sdf in series.items():
        closes = sdf["close"].astype(float)
        returns[symbol] = (closes.iloc[-1] / closes.iloc[-21] - 1) if len(closes) >= 21 and closes.iloc[-21] else None
    rs = rs_percentile(returns)
    out: list[dict] = []
    for symbol in sorted(series):
        sdf = series[symbol]
        wp, wsma = weekly_pass(sdf)
        for detect in (detect_p1, detect_p5, detect_p2, detect_p3, detect_p4,
                       detect_p6, detect_p7, detect_p8, detect_p9,
                       detect_p10, detect_p11, detect_p12, detect_p13):
            candidate = detect(sdf, asof_ts)
            if candidate:
                candidate["detector_version"] = DETECTOR_VERSION
                close = candidate["close"]
                candidate["target_pct"] = _r4((candidate["target"] - close) / close * 100) if close else None
                candidate["rs_pct20"] = round(rs[symbol], 1) if symbol in rs else None
                candidate["weekly_pass"] = wp
                candidate["weekly_sma20"] = wsma
                candidate["quality_score"] = quality_score(candidate, sdf, rs.get(symbol))
                candidate["level"] = candidate.get("level")
                candidate["filter_v1"] = filter_v1.evaluate_filter(sdf, candidate, asof=asof_ts)
                candidate["filter_verdict"] = candidate["filter_v1"]["verdict"]
                candidate["filter_reasons"] = ";".join(candidate["filter_v1"]["reasons"])
                out.append(candidate)
    return out, len(series)


def _source_digest(paths) -> str:
    """sha256[:16] over source bytes (missing paths are skipped).

    O4 (2026-12-22): FILTER_VERSION stays "v1" across gate changes, so the
    screen cache key must also cover the detector/filter source (and the
    N500 list when present).
    """
    digest = hashlib.sha256()
    for path in paths:
        p = Path(path)
        if p.is_file():
            digest.update(p.read_bytes())
    return digest.hexdigest()[:16]


def _screen_cached(db: str, asof=None, universe: str = "n500",
                   min_avg_turnover_lacs: float = 500, cache_dir=None):
    """(candidates, scanned, asof_str); opt-in cache keyed by DB mtime/size + args."""
    asof_key = str(asof) if asof else "latest"
    cache_path = None
    if cache_dir:
        try:
            stat = Path(db).stat()
            src_digest = _source_digest(
                [Path(__file__), Path(filter_v1.__file__), N500_PATH])
            key = hashlib.sha256(
                f"{stat.st_mtime:.0f}:{stat.st_size}:{asof_key}:{universe}:{min_avg_turnover_lacs}:"
                f"{filter_v1.FILTER_VERSION}:{DETECTOR_VERSION}:{src_digest}".encode()
            ).hexdigest()
            cache_path = Path(cache_dir) / f"{key}.json"
            if cache_path.exists():
                cached = json.loads(cache_path.read_text())
                if cached.get("asof_key") == asof_key and "candidates" in cached:
                    return cached["candidates"], int(cached.get("scanned", 0)), cached.get("asof", asof_key)
        except (OSError, ValueError):
            cache_path = None
    df = load_bhav(db)
    df["date"] = pd.to_datetime(df["date"])
    asof_ts = pd.to_datetime(asof) if asof else df["date"].max()
    out, scanned = _screen_frame(df, asof_ts, universe, min_avg_turnover_lacs)
    asof_str = asof_ts.strftime("%Y-%m-%d")
    if cache_path is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps({
            "asof_key": asof_key, "asof": asof_str,
            "universe": universe, "min_avg_turnover_lacs": min_avg_turnover_lacs,
            "scanned": scanned, "candidates": out,
        }))
    return out, scanned, asof_str


def screen(db: str, asof=None, universe: str = "n500", min_avg_turnover_lacs: float = 500,
           cache_dir=None) -> list[dict]:
    """Run P1-P5 over the universe; return candidates sorted by symbol."""
    return _screen_cached(db, asof, universe, min_avg_turnover_lacs, cache_dir)[0]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="P1-P5 manual-strategy candidate screener (read-only).")
    parser.add_argument("--db", default="data/bhav_copy.db")
    parser.add_argument("--asof", help="YYYY-MM-DD (default: max date in db)")
    parser.add_argument("--universe", choices=("n500", "all"), default="n500")
    parser.add_argument("--min-avg-turnover-lacs", type=float, default=500)
    parser.add_argument("--out", help="CSV output path")
    parser.add_argument("--json-out", dest="json_out", help="JSON output path (same rows as CSV)")
    parser.add_argument("--cache-dir", dest="cache_dir", help="opt-in query cache directory")
    args = parser.parse_args(argv)

    candidates, scanned, asof = _screen_cached(
        args.db, args.asof, args.universe, args.min_avg_turnover_lacs, args.cache_dir)
    summary = {
        "asof": asof,
        "universe": args.universe,
        "scanned": scanned,
        "candidates": {
            "P1": sum(1 for c in candidates if c["pattern"] == "P1_base_breakout"),
            "P2": sum(1 for c in candidates if c["pattern"] == "P2_bull_flag"),
            "P3": sum(1 for c in candidates if c["pattern"] == "P3_double_bottom"),
            "P4": sum(1 for c in candidates if c["pattern"] == "P4_support_bounce"),
            "P5": sum(1 for c in candidates if c["pattern"] == "P5_gap_continuation"),
        },
        "filter_passed": sum(1 for c in candidates if c.get("filter_verdict") == "PASS"),
        "json_out": args.json_out,
    }
    print(json.dumps(summary))
    if candidates:
        table = pd.DataFrame(candidates)
        print(table[["symbol", "pattern", "trigger_date", "close", "target", "target_pct", "invalidation"]].to_string(index=False))
    else:
        print("no candidates")
    if args.out:
        frame = pd.DataFrame(candidates)
        for col in RESULT_FIELDS:
            if col not in frame:
                frame[col] = None
        frame[RESULT_FIELDS].to_csv(args.out, index=False)
    if args.json_out:
        path = Path(args.json_out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(candidates, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
