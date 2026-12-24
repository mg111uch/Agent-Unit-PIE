"""Filter v1: negation/affirmation gates for manual-pattern candidates.

CANDIDATES ONLY, and the filter is an UNVALIDATED hypothesis derived from one
trap (CGPOWER session-125/126: seven locked sessions, +51% in 10 sessions,
auto-buy filled 71% along inv->target at 0.42R gross). It gates auto-buy; the
screener still shows REJECTs flagged. No promotion claim until the forward
journal reaches >=30 closed trades (MANUAL_STRATEGY.md §4 rule).

Thresholds are shared verbatim with the JS mirror
(paper_replace.js:evaluateFilterV1). Metrics ending _pct are percent values.

v2 breakout-quality gates N5/N6/A5 added 2026-12-21 (AMBUJACEM P1 fake
breakout); FILTER_VERSION stays "v1" in code because v2 is a gate extension
(the kernel node is registered as v2 by M).
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

FILTER_VERSION = "v1"
TARIFF_PCT = 0.0046
LOCK_MAX_10 = 2
GAIN10_FAIL = 0.35
STREAK_FAIL_NEG = 6
ENTRY_ABOVE_TRIGGER = 0.05
FRACTION_ALONG = 0.40
REMAINING_MIN = 0.08
NET_RR_MIN = 2.0
GAIN20_MAX = 0.30
STREAK_MAX_AFF = 4
SMA20_DIST_MAX = 0.15
VOL_RATIO_MIN, VOL_RATIO_MAX = 1.3, 3.0
MEDIAN_TURNOVER_MIN_LACS = 500.0
CLEARANCE_MIN = 0.03
DELIV_TRIGGER_MIN = 30.0
CLOSE_LOC_MIN = 0.70
GAP_ATR_PCT_MAX = 0.04
GAP_WORST_60_MAX = -0.05
TOL = 1e-9
REASON_ORDER = ["N1_LOCK", "N2_STRETCH", "N3_CHASE", "N4_ECONOMICS",
                "N5_MARGINAL", "N6_CHURN", "N7_GAP_RISK",
                "A1_BASE", "A2_FRESHNESS", "A3_MODERATION", "A4_VOLUME_LIQUIDITY",
                "A5_CLEARANCE"]
METRIC_KEYS = ["age_sessions", "locks_in_10", "gain10_pct", "gain20_pct", "up_streak",
               "sma20_dist_pct", "vol_ratio", "median_turnover_lacs",
               "entry_above_trigger_pct", "fraction_along", "remaining_upside_pct", "net_rr",
               "breakout_clearance_pct", "delivery_trigger_pct", "close_location",
               "atr14_pct", "worst_gap_60_pct"]
PATTERN_PROFILES = {
    "P1": {},
    "P2": {},
    "P3": {},
    "P4": {"VOL_RATIO_MIN": 1.0, "VOL_RATIO_MAX": 4.0, "A1_skip": True},
    "P5": {"VOL_RATIO_MIN": 1.0, "VOL_RATIO_MAX": 4.0, "A1_skip": True, "CLEARANCE_MIN": None},
}


def pattern_of(candidate: dict) -> str:
    """'P4_support_bounce' / 'P4' / 'P10_morning_star' -> 'P4' / 'P10' ('' when absent)."""
    token = str(candidate.get("pattern") or "").split("_")[0].strip().upper()
    return token if token.startswith("P") and token[1:].isdigit() else ""


def _f(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _mean(values):
    vals = [v for v in (_f(x) for x in values) if v is not None]
    return sum(vals) / len(vals) if vals else None


def _median(values):
    vals = sorted(v for v in (_f(x) for x in values) if v is not None)
    if not vals:
        return None
    mid = len(vals) // 2
    return vals[mid] if len(vals) % 2 else (vals[mid - 1] + vals[mid]) / 2


def _r4(value):
    return None if value is None else round(float(value), 4)


def _locked(row) -> bool:
    vals = [_f(row.get(k)) for k in ("open", "high", "low", "close")]
    if any(v is None for v in vals):
        return False
    return max(vals) - min(vals) <= TOL


def _up_streak(close: list, idx: int) -> int:
    streak = 0
    for i in range(idx, 0, -1):
        if close[i] > close[i - 1]:
            streak += 1
        else:
            break
    return streak


def _result(verdict, reasons, entry_basis, metrics, profile="default"):
    return {"filter_version": FILTER_VERSION, "verdict": verdict,
            "reasons": [r for r in REASON_ORDER if r in reasons],
            "entry_basis": entry_basis, "profile": profile,
            "metrics": {k: _r4(metrics.get(k)) for k in METRIC_KEYS}}


def evaluate_filter(bars: pd.DataFrame, candidate: dict, asof=None, entry_price=None,
                    profile=None, gates="v2") -> dict:
    """Evaluate the gates on one candidate. Never raises on short/bad data.

    ``profile`` overrides thresholds per pattern (PATTERN_PROFILES by default);
    an explicit ``profile={}`` reproduces the pre-profile behaviour.
    ``gates="v1"`` skips only the v2 additions (N5_MARGINAL, N6_CHURN,
    A5_CLEARANCE); ``gates="v3"`` adds N7_GAP_RISK on top of v2. The default
    "v2" is current production behaviour (locked trial baseline).
    """
    if gates not in ("v1", "v2", "v3", "neg", "none"):
        raise ValueError(f"unknown gates value: {gates!r} (expected 'v1', 'v2', 'v3', 'neg' or 'none')")
    gate_mode = "v2" if gates in ("neg", "none") else gates  # 'neg' = negations only, 'none' = no gates
    pat = pattern_of(candidate)
    prof = (PATTERN_PROFILES.get(pat, {}) if profile is None else profile) or {}
    profile_name = pat if pat in PATTERN_PROFILES else "default"
    vol_min = prof.get("VOL_RATIO_MIN", VOL_RATIO_MIN)
    vol_max = prof.get("VOL_RATIO_MAX", VOL_RATIO_MAX)
    med_min = prof.get("MEDIAN_TURNOVER_MIN_LACS", MEDIAN_TURNOVER_MIN_LACS)
    clearance_min = prof.get("CLEARANCE_MIN", CLEARANCE_MIN)
    a1_skip = bool(prof.get("A1_skip", False))
    d = bars.copy()
    if "date" in d.columns:
        d["date"] = pd.to_datetime(d["date"])
        if asof is not None:
            d = d[d["date"] <= pd.to_datetime(asof)]
        d = d.sort_values("date").reset_index(drop=True)
    if d.empty or "close" not in d.columns:
        return _result("REJECT", ["A1_BASE", "A2_FRESHNESS", "A3_MODERATION", "A4_VOLUME_LIQUIDITY"],
                       "trigger_close", {}, profile_name)
    asof_idx = len(d) - 1
    trigger = str(candidate.get("trigger_date") or candidate.get("date") or "")[:10]
    if not trigger:
        trig_idx = asof_idx
    else:
        # Dates are sorted: last bar on/before trigger (binary search, was O(n)
        # strftime scan per call — this matters at timeline scale).
        day_index = np.searchsorted(d["date"].to_numpy(), np.datetime64(trigger), side="right") - 1
        trig_idx = int(day_index) if 0 <= day_index <= asof_idx else asof_idx
    age = asof_idx - trig_idx

    o = d["open"].to_numpy(float) if "open" in d else [None] * len(d)
    h = d["high"].to_numpy(float) if "high" in d else [None] * len(d)
    l = d["low"].to_numpy(float) if "low" in d else [None] * len(d)
    c = d["close"].to_numpy(float)
    q = d["qty"].to_numpy(float) if "qty" in d else [None] * len(d)
    to = d["turnover_lacs"].to_numpy(float) if "turnover_lacs" in d else None
    dv = d["deliv_per"].to_numpy(float) if "deliv_per" in d else [None] * len(d)
    inv = _f(candidate.get("invalidation"))
    target = _f(candidate.get("target"))
    level = _f(candidate.get("level"))
    entry = _f(entry_price) if entry_price is not None else _f(c[trig_idx])
    entry_basis = "actual" if entry_price is not None else "trigger_close"

    metrics: dict = {"age_sessions": age}
    reasons = []

    # N1_LOCK: two-plus locked sessions in the last 10, or any in the last 3.
    locks_10 = sum(1 for i in range(max(0, trig_idx - 9), trig_idx + 1)
                   if _locked({"open": o[i], "high": h[i], "low": l[i], "close": c[i]}))
    metrics["locks_in_10"] = locks_10
    last3_locked = any(_locked({"open": o[i], "high": h[i], "low": l[i], "close": c[i]})
                       for i in range(max(0, trig_idx - 2), trig_idx + 1))
    if locks_10 >= LOCK_MAX_10 or last3_locked:
        reasons.append("N1_LOCK")

    # N2_STRETCH: too far in 10 sessions or a long up-streak.
    base10 = c[max(0, trig_idx - 10)]
    gain10 = (c[trig_idx] / base10 - 1) if base10 else None
    streak = _up_streak(c, trig_idx)
    metrics["gain10_pct"] = gain10 * 100 if gain10 is not None else None
    metrics["up_streak"] = streak
    if (gain10 is not None and gain10 >= GAIN10_FAIL) or streak >= STREAK_FAIL_NEG:
        reasons.append("N2_STRETCH")

    # N3_CHASE: entry already extended along the invalidation->target span.
    if entry is not None and inv is not None and target is not None:
        fraction = (entry - inv) / (target - inv) if target > inv else None
        remaining = target / entry - 1 if entry > 0 else None
        metrics["entry_above_trigger_pct"] = (entry / c[trig_idx] - 1) * 100 if c[trig_idx] else None
        metrics["fraction_along"] = fraction
        metrics["remaining_upside_pct"] = remaining * 100 if remaining is not None else None
        chase = (entry > c[trig_idx] * (1 + ENTRY_ABOVE_TRIGGER)
                 or fraction is None or fraction > FRACTION_ALONG
                 or remaining is None or remaining < REMAINING_MIN
                 or entry >= target or entry <= inv)
        if chase:
            reasons.append("N3_CHASE")

    # N4_ECONOMICS: net reward:risk after tariff.
    if entry is not None and inv is not None and target is not None and entry > 0:
        reward_pct = target / entry - 1
        risk_pct = 1 - inv / entry
        risk = entry - inv
        net_rr = ((reward_pct - TARIFF_PCT) / (risk_pct + TARIFF_PCT)
                  if risk_pct + TARIFF_PCT > 0 else None)
        metrics["net_rr"] = net_rr
        if risk <= 0 or net_rr is None or net_rr < NET_RR_MIN:
            reasons.append("N4_ECONOMICS")

    # N5_MARGINAL: breakout must clear the reference level by >=3%.
    clearance = None
    if level is not None and level > 0:
        clearance = c[trig_idx] / level - 1
    metrics["breakout_clearance_pct"] = clearance * 100 if clearance is not None else None
    if clearance is not None and clearance_min is not None and clearance < clearance_min \
            and gate_mode in ("v2", "v3"):
        reasons.append("N5_MARGINAL")

    # N6_CHURN: weak delivery at the trigger (skipped when not recorded).
    deliv_trig = _f(dv[trig_idx]) if len(dv) else None
    metrics["delivery_trigger_pct"] = deliv_trig
    if deliv_trig is not None and deliv_trig < DELIV_TRIGGER_MIN and gate_mode in ("v2", "v3"):
        reasons.append("N6_CHURN")

    # A1_BASE: enough non-locked bars and contracting volume into the trigger.
    if not a1_skip:
        if trig_idx < 9:
            reasons.append("A1_BASE")
        else:
            non_locked = sum(1 for i in range(trig_idx - 9, trig_idx)
                             if not _locked({"open": o[i], "high": h[i], "low": l[i], "close": c[i]}))
            recent = _mean(q[trig_idx - 3:trig_idx])
            earlier = _mean(q[trig_idx - 9:trig_idx - 3])
            if non_locked < 3 or recent is None or earlier is None or not recent < earlier:
                reasons.append("A1_BASE")

    # A2_FRESHNESS: trigger is at most one session old.
    if age > 1:
        reasons.append("A2_FRESHNESS")

    # A3_MODERATION: not overextended over 20 sessions.
    base20 = c[max(0, trig_idx - 20)]
    gain20 = (c[trig_idx] / base20 - 1) if base20 else None
    mean20 = _mean(c[max(0, trig_idx - 19):trig_idx + 1])
    metrics["gain20_pct"] = gain20 * 100 if gain20 is not None else None
    metrics["sma20_dist_pct"] = ((c[trig_idx] / mean20 - 1) * 100) if mean20 else None
    if (gain20 is not None and gain20 > GAIN20_MAX) or streak > STREAK_MAX_AFF \
            or (mean20 is not None and c[trig_idx] > (1 + SMA20_DIST_MAX) * mean20):
        reasons.append("A3_MODERATION")

    # A4_VOLUME_LIQUIDITY: moderate volume expansion and a liquid name.
    prior_qty = _mean(q[max(0, trig_idx - 20):trig_idx])
    vol_ratio = (q[trig_idx] / prior_qty) if prior_qty else None
    median_turn = _median(to[max(0, trig_idx - 19):trig_idx + 1]) if to is not None else None
    metrics["vol_ratio"] = vol_ratio
    metrics["median_turnover_lacs"] = median_turn
    if (vol_ratio is None or not (vol_min <= vol_ratio <= vol_max)
            or median_turn is None or median_turn < med_min):
        reasons.append("A4_VOLUME_LIQUIDITY")

    # N7_GAP_RISK (v3 only): overnight gap propensity vs stop distance.
    # ATR14% on bars ending at the trigger; worst overnight gap in the
    # prior 60 bars. Either breach negates — a tight stop in a gappy name
    # is false safety (SKFINDIA 2020-07-14: -11% gap through a 3.5% stop).
    if gate_mode == "v3":
        atr_vals = []
        for gi in range(max(1, trig_idx - 13), trig_idx + 1):
            prev_c = _f(c[gi - 1]) if gi - 1 >= 0 else None
            hi_v, lo_v = _f(h[gi]), _f(l[gi])
            if prev_c is None or hi_v is None or lo_v is None:
                continue
            atr_vals.append(max(hi_v - lo_v, abs(hi_v - prev_c), abs(lo_v - prev_c)))
        atr_pct = (sum(atr_vals) / len(atr_vals) / c[trig_idx]
                   if atr_vals and c[trig_idx] else None)
        gaps = []
        for gi in range(max(1, trig_idx - 59), trig_idx + 1):
            prev_c = _f(c[gi - 1])
            open_g = _f(o[gi])
            if prev_c and open_g is not None and prev_c > 0:
                gaps.append(open_g / prev_c - 1)
        worst_gap = min(gaps) if gaps else None
        metrics["atr14_pct"] = atr_pct * 100 if atr_pct is not None else None
        metrics["worst_gap_60_pct"] = worst_gap * 100 if worst_gap is not None else None
        if (atr_pct is not None and atr_pct > GAP_ATR_PCT_MAX) or \
                (worst_gap is not None and worst_gap < GAP_WORST_60_MAX):
            reasons.append("N7_GAP_RISK")

    # A5_CLEARANCE: decisive breakout bar (only when a level is supplied).
    if level is not None and level > 0:
        high_t, low_t = _f(h[trig_idx]), _f(l[trig_idx])
        location = ((c[trig_idx] - low_t) / (high_t - low_t)
                    if high_t is not None and low_t is not None and high_t > low_t else None)
        metrics["close_location"] = location
        if clearance_min is not None and gate_mode in ("v2", "v3") and (
                clearance is None or clearance < clearance_min
                or location is None or location < CLOSE_LOC_MIN):
            reasons.append("A5_CLEARANCE")

    out = _result("PASS" if not reasons else "REJECT", reasons, entry_basis, metrics, profile_name)
    if gates == "neg":   # negations only: skip the v1 base gates
        out["reasons"] = [r for r in out["reasons"] if r.startswith("N")]
        out["verdict"] = "PASS" if not out["reasons"] else "REJECT"
    elif gates == "none":  # skip every filter gate
        out["reasons"] = []
        out["verdict"] = "PASS"
    return out
