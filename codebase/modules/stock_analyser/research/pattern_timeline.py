"""Pattern timeline: per-symbol episode scan emitting forming/triggered events.

Reuses threshold constants from ``research.manual_screen`` (P1 base/volume,
P2 flag, P3 low tolerance, P4 support, P5 gap). Where the screener detectors
are asof-shaped, episodes are re-scanned locally with IDENTICAL thresholds:
no deviations are intended. Reused logic rather than imported functions:
- weekly structure: same ISO-week last-close + 20-week SMA as
  ``manual_screen.weekly_pass``, precomputed per symbol for no-lookahead
  lookup at an event date.
- quality score: ``manual_screen.quality_score`` called on a <=250-bar slice
  ending at the event date (no lookahead).

Output events: {symbol, pattern, state, date, from_date, to_date, close,
invalidation, target, target_pct, rs_pct20, weekly_pass, quality_score}.
Read-only on bhav_copy.db.
"""

from __future__ import annotations

import argparse
import json
import math
import sqlite3
from pathlib import Path

import pandas as pd
import numpy as np

from data.nse_bhav import load_bhav
from research.filter_v1 import evaluate_filter

INDEX_SCHEMA_VERSION = "2"
from research.manual_screen import (
    BASE_SESSIONS, GAP_HOLD_FRACTION, GAP_MIN_PCT, MAX_BASE_RANGE, P2_FLAG_FLOOR,
    P2_FLAG_MAX_BARS, P2_FLAG_MIN_BARS, P2_FLAG_RANGE, P2_IMPULSE_PCT, P3_LOW_TOL,
    P4_BASE_RANGE, P4_SUPPORT_TOL, VOL_LOOKBACK, VOL_MULTIPLE, quality_score,
)

PROJECT_ROOT = Path(__file__).resolve().parents[4]
PATTERNS = ("P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9", "P10", "P11", "P12", "P13")


def _d(value) -> str:
    return str(value)[:10]


def _emit(symbol, pattern, state, i, dates, close, invalidation, target, from_i, to_i, level=None):
    return {
        "symbol": symbol, "pattern": pattern, "state": state, "date": _d(dates[i]),
        "from_date": _d(dates[from_i]), "to_date": _d(dates[to_i]),
        "close": round(float(close[i]), 4),
        "invalidation": round(float(invalidation), 4),
        "target": round(float(target), 4),
        "level": round(float(level), 4) if level is not None else None,
    }


def _scan_p1(symbol, dates, o, h, l, c, q):
    """P1: triggers and forming episodes are decoupled so an early episode
    cannot consume a later valid base (INFY 2020-06-26 regression)."""
    n = len(c)
    events = []
    if n < BASE_SESSIONS + 2:
        return events
    cprev = pd.Series(c).shift(1)
    bh = pd.Series(h).rolling(BASE_SESSIONS).max().shift(1)
    bl = pd.Series(l).rolling(BASE_SESSIONS).min().shift(1)
    qavg = pd.Series(q).rolling(VOL_LOOKBACK).mean().shift(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        base_ok = (cprev > 0) & np.isfinite(bh) & ((bh - bl) / cprev <= MAX_BASE_RANGE)
    trigger_mask = base_ok & (c > bh) & (qavg > 0) & (q >= VOL_MULTIPLE * qavg)

    # Trigger pass: one triggered per episode (suppress inside the 15-session horizon).
    last_trigger = -10**9
    for t in np.flatnonzero(trigger_mask):
        if t - last_trigger <= 15:
            continue
        events.append(_emit(symbol, "P1", "triggered", t, dates, c,
                            bh[t], c[t] + (bh[t] - bl[t]), t, min(t + 2, n - 1),
                            level=float(bh[t])))
        last_trigger = t

    # Forming pass: one forming per overlapping episode chain.
    i = 0
    last_end = -1
    while i < n:
        if i < BASE_SESSIONS or not base_ok[i] or i <= last_end:
            i += 1
            continue
        base_high, base_low = float(bh[i]), float(bl[i])
        if not (c[i] < base_high and base_high <= c[i] * 1.02):
            i += 1
            continue
        events.append(_emit(symbol, "P1", "forming", i, dates, c,
                            base_high, c[i] + (base_high - base_low), i, i))
        end = i
        for j in range(i + 1, min(n, i + 16)):
            end = j
            if c[j] > base_high and qavg[j] > 0 and q[j] >= VOL_MULTIPLE * qavg[j]:
                break
            if c[j] < base_high * 0.94:
                break
        events[-1]["to_date"] = _d(dates[end])
        last_end = end
        i = end + 1
    events.sort(key=lambda e: (e["date"], 0 if e["state"] == "forming" else 1))
    return events


def _scan_p2(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    t0 = 10
    while t0 < n:
        if c[t0] < c[t0 - 10] * (1 + P2_IMPULSE_PCT):
            t0 += 1
            continue
        impulse_high = float(c[t0])
        impulse_low = float(l[max(0, t0 - 9):t0 + 1].min())
        forming = None
        triggered = False
        end = t0
        for j in range(t0 + 1, min(n, t0 + P2_FLAG_MAX_BARS + 1)):
            end = j
            flag_c = c[t0 + 1:j + 1]
            flag_low = float(l[t0 + 1:j + 1].min())
            flag_high = float(h[t0 + 1:j].max()) if j > t0 + 1 else float(h[t0 + 1])
            if flag_c.min() < impulse_high * P2_FLAG_FLOOR:
                break
            if (flag_c.max() - flag_c.min()) / impulse_high > P2_FLAG_RANGE:
                break
            if j - t0 == P2_FLAG_MIN_BARS and forming is None:
                forming = _emit(symbol, "P2", "forming", j, dates, c, flag_low,
                                c[j] + (impulse_high - impulse_low), j, j)
                events.append(forming)
            if c[j] > flag_high:
                events.append(_emit(symbol, "P2", "triggered", j, dates, c, flag_low,
                                    c[j] + (impulse_high - impulse_low), j, min(j + 2, n - 1),
                                    level=flag_high))
                if forming is not None:
                    forming["to_date"] = _d(dates[j])
                triggered = True
                end = j
                break
        if forming is not None and not triggered:
            forming["to_date"] = _d(dates[end])
        t0 = end + 1  # consume the episode: no overlapping forming duplicates
    return events


def _scan_p3(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    l1 = None
    i = 0
    while i < n:
        if l1 is None or l[i] < l[l1]:
            l1 = i
        if l1 is not None and i >= l1 + 10 and l[l1] * (1 - P3_LOW_TOL) <= l[i] <= l[l1] * (1 + P3_LOW_TOL):
            l2 = i
            low1, low2 = float(l[l1]), float(l[l2])
            neckline = float(c[l1:l2 + 1].max())
            floor = min(low1, low2)
            forming = _emit(symbol, "P3", "forming", l2, dates, c, floor * 0.99,
                            neckline + (neckline - floor), l2, l2)
            events.append(forming)
            ended = min(n, l2 + 60)
            for j in range(l2 + 1, ended):
                if c[j] > neckline:
                    events.append(_emit(symbol, "P3", "triggered", j, dates, c, floor * 0.99,
                                        neckline + (neckline - floor), j, min(j + 2, n - 1),
                                        level=neckline))
                    forming["to_date"] = _d(dates[j])
                    i = j
                    break
                if c[j] < floor * 0.99:
                    forming["to_date"] = _d(dates[j])
                    i = j
                    break
            else:
                forming["to_date"] = _d(dates[ended - 1])
                i = ended
            l1 = None
            i += 1
            continue
        i += 1
    return events


def _scan_p4(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    if n < 51:
        return events
    t = 50
    cooldown_until = -1
    while t < n:
        if t <= cooldown_until:  # one episode per support visit
            t += 1
            continue
        close_t = float(c[t])
        swing = float(l[t - 50:t - 9].min())
        sma = float(c[t - 49:t + 1].mean())
        near = [v for v in (swing, sma) if v > 0 and 0 <= close_t / v - 1 <= P4_SUPPORT_TOL]
        base = h[t - 20:t]
        base_range = (float(base.max()) - float(l[t - 20:t].min())) / close_t if close_t else 1
        if not near or base_range > P4_BASE_RANGE:
            t += 1
            continue
        support = min(near, key=lambda v: abs(v - close_t))
        forming = _emit(symbol, "P4", "forming", t, dates, c, support * 0.99,
                        float(h[t - 50:t + 1].max()), t, t)
        events.append(forming)
        episode_end = min(n - 1, t + 9)
        for j in range(t, min(n, t + 10)):
            o_j, c_j, h_j, l_j = float(o[j]), float(c[j]), float(h[j]), float(l[j])
            engulf = c_j > o_j and c_j > float(o[j - 1]) and o_j < float(c[j - 1])
            body = abs(c_j - o_j)
            hammer = (min(o_j, c_j) - l_j >= 2 * body
                      and c_j >= l_j + 0.75 * (h_j - l_j))
            if engulf or hammer:
                events.append(_emit(symbol, "P4", "triggered", j, dates, c, support * 0.99,
                                    float(h[t - 50:t + 1].max()), j, min(j + 2, n - 1)))
                forming["to_date"] = _d(dates[j])
                episode_end = j
                break
            if c_j < support * 0.99:
                forming["to_date"] = _d(dates[j])
                episode_end = j
                break
        else:
            forming["to_date"] = _d(dates[episode_end])
        cooldown_until = episode_end + 10
        t = episode_end + 1
    return events


def _scan_p5(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    t = 1
    while t < n - 1:
        ref = float(c[t - 1])
        if ref > 0 and o[t] >= ref * (1 + GAP_MIN_PCT) and c[t] >= o[t] - GAP_HOLD_FRACTION * (o[t] - ref):
            forming = _emit(symbol, "P5", "forming", t, dates, c, ref,
                            float(h[t]) + (float(o[t]) - ref), t, t)
            events.append(forming)
            end = min(n - 1, t + 2)
            if end >= t + 2 and float(l[t:t + 3].min()) > ref:
                events.append(_emit(symbol, "P5", "triggered", t + 2, dates, c, ref,
                                    float(h[t]) + (float(o[t]) - ref), t + 2, min(t + 4, n - 1)))
                forming["to_date"] = _d(dates[t + 2])
                t += 3
                continue
            forming["to_date"] = _d(dates[end])
            t = end + 1
            continue
        t += 1
    return events


def _scan_p6(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    for i in range(250, n):
        prior = float(h[i - 250:i].max())
        base_q = float(q[i - 20:i].mean())
        if c[i] > prior and base_q > 0 and q[i] >= 1.5 * base_q:
            low20 = float(l[i - 19:i + 1].min())
            events.append(_emit(symbol, "P6", "triggered", i, dates, c,
                                float(l[i - 9:i + 1].min()), c[i] + (c[i] - low20),
                                i - 1, min(i + 2, n - 1), level=prior))
    return events


def _scan_p7(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    for i in range(50, n):
        dma20 = float(c[i - 19:i + 1].mean())
        dma50 = float(c[i - 49:i + 1].mean())
        if dma20 > dma50 and abs(c[i] / dma20 - 1) <= 0.01 and c[i] > o[i]:
            target = max(float(h[i - 19:i + 1].max()), c[i] * 1.08)
            events.append(_emit(symbol, "P7", "triggered", i, dates, c,
                                min(float(l[i - 2:i + 1].min()), dma20 * 0.98),
                                target, i, min(i + 2, n - 1), level=dma20))
    return events


def _scan_p8(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    rng = h - l
    for i in range(8, n):
        prev = i - 1
        squeeze = rng[prev] <= rng[prev - 6:prev + 1].min()
        inside = h[prev] <= h[prev - 1] and l[prev] >= l[prev - 1]
        if (squeeze or inside) and c[i] > h[prev]:
            events.append(_emit(symbol, "P8", "triggered", i, dates, c, float(l[prev]),
                                c[i] + 2 * (h[prev] - l[prev]), i - 1,
                                min(i + 2, n - 1), level=float(h[prev])))
    return events


def _scan_p9(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    for i in range(30, n):
        s = max(0, i - 119)
        if i - s < 30:
            continue
        left = s + int(h[s:i - 19].argmax())
        if left + 5 >= i - 5:
            continue
        trough = left + 5 + int(l[left + 5:i - 5].argmin())
        right = trough + 3 + int(h[trough + 3:i].argmax())
        if not (l[trough] <= h[left] * 0.92 and h[right] >= h[left] * 0.97):
            continue
        handle = i - right
        if not (3 <= handle <= 12):
            continue
        hh = float(h[right + 1:i + 1].max())
        hl = float(l[right + 1:i + 1].min())
        if hh > h[right] * 1.02 or hl < l[trough] + 0.5 * (h[right] - l[trough]):
            continue
        if c[i] <= h[right]:
            continue
        events.append(_emit(symbol, "P9", "triggered", i, dates, c, hl,
                            c[i] + (h[right] - l[trough]), right,
                            min(i + 2, n - 1), level=float(h[right])))
    return events


def _scan_p10(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    for i in range(3, n):
        b1 = i - 2
        rng2 = h[i - 1] - l[i - 1]
        if not (c[b1] < o[b1] and (abs(c[i - 1] - o[i - 1]) <= 0.35 * rng2 if rng2 > 0
                                  else c[i - 1] == o[i - 1])):
            continue
        mid = (o[b1] + c[b1]) / 2
        if c[i] > o[i] and c[i] > mid:
            target = max(float(h[max(0, i - 19):i + 1].max()), c[i] * 1.08)
            events.append(_emit(symbol, "P10", "triggered", i, dates, c,
                                float(l[b1:i + 1].min()), target, b1,
                                min(i + 2, n - 1), level=mid))
    return events


def _scan_p11(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    for i in range(2, n):
        ok = True
        for j in (i - 2, i - 1, i):
            rng = h[j] - l[j]
            if not (c[j] > o[j] and c[j] >= h[j] - 0.25 * rng):
                ok = False
                break
        if ok and c[i] > c[i - 1] > c[i - 2] and o[i - 1] >= o[i - 2] and o[i] >= o[i - 1]:
            inv = float(l[i - 2:i + 1].min())
            events.append(_emit(symbol, "P11", "triggered", i, dates, c, inv,
                                c[i] + 2 * (c[i] - inv), i - 2, min(i + 2, n - 1)))
    return events


def _scan_p12(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    for i in range(1, n):
        engulf = (c[i] < o[i] and c[i - 1] > o[i - 1]
                  and o[i] >= c[i - 1] and c[i] <= o[i - 1])
        rng = h[i] - l[i]
        body = abs(c[i] - o[i])
        upper = h[i] - max(o[i], c[i])
        lower = min(o[i], c[i]) - l[i]
        star = (rng > 0 and upper >= 2 * max(body, 1e-9) and lower <= 0.3 * rng
                and c[i] < o[i])
        if engulf or star:
            events.append(_emit(symbol, "P12", "triggered", i, dates, c,
                                float(l[i]), float(l[i]), i - 1, min(i + 2, n - 1),
                                level=float(h[i])))
    return events


def _scan_p13(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    for i in range(4, n):
        f = i - 4
        if not (c[f] > o[f] and c[i] > o[i]):
            continue
        if not all(c[j] < o[j] for j in (f + 1, f + 2, f + 3)):
            continue
        if float(l[f + 1:i].min()) < l[f] - c[f] * 0.02:
            continue
        if c[i] <= c[f]:
            continue
        inv = float(l[f:i].min())
        events.append(_emit(symbol, "P13", "triggered", i, dates, c, inv,
                            c[i] + 2 * (c[i] - inv), f, min(i + 2, n - 1),
                            level=float(h[f:i].max())))
    return events


SCANNERS = {"P1": _scan_p1, "P2": _scan_p2, "P3": _scan_p3, "P4": _scan_p4, "P5": _scan_p5,
            "P6": _scan_p6, "P7": _scan_p7, "P8": _scan_p8, "P9": _scan_p9,
            "P10": _scan_p10, "P11": _scan_p11, "P12": _scan_p12, "P13": _scan_p13}


def _dedup_episodes(events: list[dict]) -> list[dict]:
    """Safety net: one forming per overlapping episode chain; unique trigger dates."""
    out = []
    for pattern in PATTERNS:
        pevs = sorted((e for e in events if e["pattern"] == pattern),
                      key=lambda e: (e["date"], e["state"]))
        last_end = None
        seen_triggers = set()
        for ev in pevs:
            if ev["state"] == "forming":
                if last_end is not None and ev["date"] <= last_end:
                    continue
                out.append(ev)
                last_end = ev["to_date"]
            else:
                if ev["date"] in seen_triggers:
                    continue
                seen_triggers.add(ev["date"])
                out.append(ev)
    return out


def scan_symbol(df: pd.DataFrame) -> list[dict]:
    """Raw events (no RS/weekly/quality) for one symbol frame sorted by date."""
    d = df.sort_values("date")
    symbol = str(d["symbol"].iloc[0]) if "symbol" in d.columns and len(d) else ""
    dates = d["date"].dt.strftime("%Y-%m-%d").to_numpy()
    o, h, l, c, q = (d[k].astype(float).to_numpy() for k in ("open", "high", "low", "close", "qty"))
    out = []
    for name in PATTERNS:
        out.extend(SCANNERS[name](symbol, dates, o, h, l, c, q))
    return _dedup_episodes(out)


# --- enrichment -------------------------------------------------------
def _weekly_lookup(df: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    d = df.sort_values("date")
    iso = d["date"].dt.isocalendar()
    grouped = d.groupby([iso["year"], iso["week"]]).agg(date=("date", "last"), close=("close", "last"))
    weekly = pd.Series(grouped["close"].to_numpy(),
                       index=pd.to_datetime(grouped["date"]).dt.strftime("%Y-%m-%d"))
    sma = weekly.rolling(20).mean()
    return weekly, sma


def _weekly_at(weekly: pd.Series, sma: pd.Series, day: str):
    upto = weekly[weekly.index <= day]
    if len(upto) < 20:
        return False, None
    key = upto.index[-1]
    value = sma.loc[key]
    if pd.isna(value):
        return False, None
    return bool(upto.iloc[-1] > value), round(float(value), 4)


def _load_symbols(path: str) -> list[str]:
    """Accept one-per-line lists AND CSV with a Symbol header column."""
    lines = Path(path).read_text().splitlines()
    first = next((ln for ln in lines
                  if ln.strip() and not ln.strip().startswith(("#", ";"))), "")
    if "symbol" in first.lower():
        import csv
        import io
        out = []
        for row in csv.DictReader(io.StringIO("\n".join(lines))):
            col = next((k for k in (row or {}) if str(k).strip().lower() == "symbol"), None)
            if col and str(row[col] or "").strip():
                out.append(str(row[col]).strip().upper())
        return out
    out = []
    for line in lines:
        line = line.split("#", 1)[0].split(";", 1)[0].strip()
        if line:
            out.append(line.split()[0].upper())
    return out


def _actual_filter(group: pd.DataFrame, event: dict, trig_idx: int):
    """Actual next-open entry verdict for one triggered event (compact form).

    Uses the complete sorted symbol frame; evaluate_filter re-filters at the
    trigger date. Returns None when there is no next bar or its open is invalid.
    """
    if trig_idx < 0 or trig_idx + 1 >= len(group):
        return None
    nxt = group.iloc[trig_idx + 1]
    try:
        next_open = float(nxt["open"])
    except (TypeError, ValueError):
        return None
    if not math.isfinite(next_open) or next_open <= 0:
        return None
    trigger_date = str(event.get("date") or "")[:10]
    candidate = dict(event)  # never mutate the input event
    fv = evaluate_filter(group, candidate, asof=trigger_date, entry_price=next_open)
    return {"verdict": fv["verdict"], "reasons": fv["reasons"],
            "entry_date": pd.Timestamp(nxt["date"]).strftime("%Y-%m-%d"),
            "entry_price": next_open}


def build_timeline(db: str, symbols_file: str) -> list[dict]:
    panel = load_bhav(db)
    panel["date"] = pd.to_datetime(panel["date"])
    if symbols_file != "ALL":  # "ALL" = every symbol in the DB (guard before _load_symbols)
        wanted = set(_load_symbols(symbols_file))
        panel = panel[panel["symbol"].isin(wanted)]
    if panel.empty:
        return []
    pivot = panel.pivot_table(index="date", columns="symbol", values="close", aggfunc="last")
    ret20 = pivot / pivot.shift(20) - 1
    rs_cache: dict[str, dict] = {}

    def rs_at(day: str):
        if day not in rs_cache:
            ts = pd.to_datetime(day)
            row = ret20.loc[:ts].iloc[-1].dropna() if (ret20.index <= ts).any() else pd.Series(dtype=float)
            rs_cache[day] = (row.rank(pct=True) * 100).round(4).to_dict()
        return rs_cache[day]

    events = []
    for symbol, group in panel.groupby("symbol", sort=True):
        group = group.sort_values("date").reset_index(drop=True)
        weekly, weekly_sma = _weekly_lookup(group)
        day_index = {_d(v): i for i, v in enumerate(group["date"])}
        for raw in scan_symbol(group):
            day = raw["date"]
            idx = day_index.get(day)
            if idx is None:
                continue
            window = group.iloc[max(0, idx - 249):idx + 1]
            rs = rs_at(day).get(symbol)
            wp, _ = _weekly_at(weekly, weekly_sma, day)
            cand = dict(raw)
            cand["weekly_pass"] = wp
            quality = quality_score(cand, window, rs) if len(window) else None
            close = raw["close"]
            raw.update({
                "target_pct": round((raw["target"] - close) / close * 100, 4) if close else None,
                "rs_pct20": rs, "weekly_pass": wp, "quality_score": quality,
            })
            if raw["state"] == "triggered":
                fv = evaluate_filter(group, raw, asof=day)
                raw.update({
                    "filter_verdict": fv["verdict"],
                    "filter_reasons": fv["reasons"],
                    "filter_metrics": {k: fv["metrics"].get(k) for k in (
                        "locks_in_10", "gain10_pct", "gain20_pct", "up_streak",
                        "vol_ratio", "median_turnover_lacs", "net_rr", "fraction_along",
                        "breakout_clearance_pct", "delivery_trigger_pct", "close_location")},
                })
                raw["filter_actual"] = _actual_filter(group, raw, idx)
            events.append(raw)
    events.sort(key=lambda e: (e["date"], e["symbol"], e["pattern"], e["state"]))
    return events


def _actual_of(event: dict):
    fa = event.get("filter_actual")
    return fa.get("verdict") if isinstance(fa, dict) else None


def _actual_reasons_of(event: dict) -> str:
    fa = event.get("filter_actual")
    return json.dumps(fa.get("reasons") or []) if isinstance(fa, dict) else "[]"


def write_timeline_index(events: list[dict], out_db) -> dict:
    """Write the SQLite sidecar (meta + events + indexes) atomically.

    Built from an existing events list (e.g. the JSON timeline) so the
    expensive detector pass is never repeated just to make the index.
    Schema v2 adds actual_verdict/actual_reasons_json (precomputed
    actual-entry Filter v2 verdicts; NULL on legacy events).
    """
    out = Path(out_db)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".db.tmp")
    tmp.unlink(missing_ok=True)
    con = sqlite3.connect(tmp)
    try:
        con.execute("CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT)")
        con.execute("CREATE TABLE events(id INTEGER PRIMARY KEY, symbol TEXT, pattern TEXT, "
                    "state TEXT, date TEXT, from_date TEXT, to_date TEXT, verdict TEXT, "
                    "reasons_json TEXT, payload_json TEXT, actual_verdict TEXT, "
                    "actual_reasons_json TEXT)")
        rows = [(e.get("symbol"), e.get("pattern"), e.get("state"), e.get("date"),
                 e.get("from_date"), e.get("to_date"), e.get("filter_verdict"),
                 json.dumps(e.get("filter_reasons") or []),
                 json.dumps(e, separators=(",", ":")),
                 _actual_of(e), _actual_reasons_of(e)) for e in events]
        con.executemany(
            "INSERT INTO events(symbol,pattern,state,date,from_date,to_date,verdict,"
            "reasons_json,payload_json,actual_verdict,actual_reasons_json) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?)", rows)
        max_to = max((e.get("to_date") or "" for e in events), default="")
        con.executemany("INSERT INTO meta VALUES(?,?)",
                        [("max_to", max_to), ("rows", str(len(events))),
                         ("schema_version", INDEX_SCHEMA_VERSION)])
        for ddl in ("CREATE INDEX ix_from ON events(from_date)",
                    "CREATE INDEX ix_to ON events(to_date)",
                    "CREATE INDEX ix_state_pattern ON events(state, pattern)",
                    "CREATE INDEX ix_verdict ON events(verdict)",
                    "CREATE INDEX ix_actual ON events(actual_verdict)"):
            con.execute(ddl)
        con.commit()
    finally:
        con.close()
    tmp.replace(out)
    return {"rows": len(events), "max_to": max_to, "bytes": out.stat().st_size}


def annotate_actual(events: list[dict], bars_by_symbol: dict) -> list[dict]:
    """Fill ``filter_actual`` on triggered events from preloaded bhav bars.

    ``bars_by_symbol`` maps symbol -> DataFrame with date/open/high/low/
    close/qty/turnover_lacs/deliv_per sorted by date. Pure: inputs are
    never mutated; returns new event dicts in the original order.
    Triggered events whose symbol has no frame (or no next bar) get
    ``filter_actual=None``; forming events pass through unchanged.
    """
    import copy as _copy

    prepared: dict[str, tuple[pd.DataFrame, dict[str, int]]] = {}
    for symbol, frame in (bars_by_symbol or {}).items():
        if frame is None or not len(frame):
            continue
        g = frame.copy()
        g["date"] = pd.to_datetime(g["date"])
        g = g.sort_values("date").reset_index(drop=True)
        prepared[str(symbol)] = (g, {_d(v): i for i, v in enumerate(g["date"])})
    out = []
    for event in events:
        ev = _copy.deepcopy(event)
        if ev.get("state") == "triggered":
            entry = prepared.get(str(ev.get("symbol") or ""))
            idx = entry[1].get(str(ev.get("date") or "")[:10]) if entry else None
            ev["filter_actual"] = _actual_filter(entry[0], ev, idx) if entry and idx is not None else None
        out.append(ev)
    return out


def query_timeline_index(out_db, date: str):
    """(events visible at date, max_to) or None when the index is missing/meta-less."""
    path = Path(out_db)
    if not path.exists():
        return None
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            row = con.execute("SELECT value FROM meta WHERE key='max_to'").fetchone()
            if row is None:
                return None
            events = [json.loads(r[0]) for r in con.execute(
                "SELECT payload_json FROM events WHERE from_date<=? AND to_date>=? "
                "ORDER BY date,symbol,pattern,state", (date, date))]
            return events, row[0]
        finally:
            con.close()
    except (sqlite3.Error, OSError, ValueError):
        return None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Generate the forming/triggered pattern timeline (read-only DB).")
    parser.add_argument("--db", default="data/bhav_copy.db")
    parser.add_argument("--out", default="data/pattern_timeline.json")
    parser.add_argument("--symbols-file", default="ALL",
                        help="one-per-line/CSV symbol list, or ALL = every symbol in the DB")
    parser.add_argument("--index-out", default=None,
                        help="SQLite sidecar path (default: alongside --out with .db suffix)")
    parser.add_argument("--no-index", action="store_true", help="skip the SQLite sidecar")
    args = parser.parse_args(argv)
    events = build_timeline(args.db, args.symbols_file)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(events))
    counts: dict[str, int] = {}
    for event in events:
        key = f"{event['pattern']}:{event['state']}"
        counts[key] = counts.get(key, 0) + 1
    span = [events[0]["date"], events[-1]["date"]] if events else []
    summary = {"events": len(events), "by_pattern_state": dict(sorted(counts.items())),
               "date_span": span, "file_bytes": out.stat().st_size}
    if not args.no_index:
        index_path = Path(args.index_out) if args.index_out else out.with_suffix(".db")
        summary["index"] = write_timeline_index(events, index_path)
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
