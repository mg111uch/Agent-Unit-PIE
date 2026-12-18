"""Civilizational Capability Index v0 (H44) — computation only.

    conda run -n myenv python scripts/sim/earth/h44_capability_index.py

Reads `data/country_accounts.db` (H19; PWT 11 + WDI) and the vault fetch log.
Nothing is fetched, imputed or typed from memory: an indicator with no stored
value is `UNAVAILABLE`, never zero. The composite is coverage-gated, weights are
an explicit equal-weight prior, guardrails are non-compensatory, and every
output is labelled a measurement (not a forecast).

    CCI_t = Π_p (Pillar_p,t / Pillar_p,0) ** w_p
    Pillar_p,t = geometric mean of indicator ratios vs the baseline year

This module lives in `popula_dyn/ext/` (the non-frozen extension); the frozen
engine is untouched.
"""
from __future__ import annotations

import math
import random
import sqlite3
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

from modules.simulators.popula_dyn.ext.earth import accounts
from modules.simulators.popula_dyn.ext.earth import capability_contrib as contrib
from modules.simulators.popula_dyn.ext.earth import capability_guardrails as guards_mod
from modules.simulators.popula_dyn.ext.earth import capability_pace as pace_mod
from modules.simulators.popula_dyn.ext.earth import capability_robustness as rob
from modules.simulators.popula_dyn.ext.earth import capability_versions as versions
from modules.simulators.popula_dyn.ext.earth.capability_registry import (
    build_registry, class_rows, validate_registry)
from modules.simulators.popula_dyn.ext.earth.capability_spec import (
    ACCESS, CLAIM_TIERS, COMPOSITE_RAW, DEFAULT_BASELINE, DRAWS, GUARDRAILS,
    GUARDRAIL_TOLERANCE, INDICATORS, MIN_INDICATORS_PER_PILLAR,
    MIN_PILLARS, PACE_MIN_YEARS, PILLARS, QUALITY, RATIO_AGG, REVIEW_INDICATORS, SCALE,
    SEED, VERSION, WEIGHTED_MEAN, WORLD_HELPERS, access_indicators, class_spec,
    lineage_audit, quality_indicators, scale_indicators)

DIRECT_ADDITIVE = ("real_gdp_pwt", "capital_stock", "employment", "population",
                   "electricity_production", "manufacturing_va_const",
                   "patent_applications", "trademark_applications",
                   "space_objects_launched")
DERIVED_ADDITIVE = ("energy_use_total", "energy_production")


def db_path(root: Optional[str | Path] = None) -> Path:
    return accounts.db_path(root)


def connect(path: Optional[str | Path] = None) -> sqlite3.Connection:
    con = sqlite3.connect(str(path or db_path()))
    con.row_factory = sqlite3.Row
    return con


def _series(conn: sqlite3.Connection, code: str, indicator: str) -> Dict[int, float]:
    rows = conn.execute(
        "SELECT year, value FROM country_year WHERE code=? AND indicator=? "
        "AND value IS NOT NULL", (code, indicator)).fetchall()
    return {int(r["year"]): float(r["value"]) for r in rows}


def _indicator_value(conn: sqlite3.Connection, indicator: str, code: str, year: int,
                     cache: Dict[str, Dict[int, float]]) -> Optional[float]:
    """Latest stored value for one year, or a documented derivation. Never imputed."""
    key = (indicator, code)
    if key not in cache:
        cache[key] = _series(conn, code, indicator)
    direct = cache[key].get(year)
    if direct is not None:
        return direct
    inputs = INDICATORS.get(indicator, {}).get("inputs") or []
    if not inputs:
        return None
    vals = [_indicator_value(conn, i, code, year, cache) for i in inputs]
    if any(v is None for v in vals):
        return None
    a = vals
    if indicator in ("gdp_per_worker", "capital_per_worker", "energy_production_pc",
                     "electricity_production_pc"):
        return a[0] / a[1] if a[1] else None
    if indicator == "energy_self_sufficiency":
        return 100.0 - a[0]
    if indicator == "energy_use_total":
        return a[0] * a[1]
    if indicator == "energy_production":
        return a[0] * (1.0 - a[1] / 100.0)
    if indicator == "internet_users_total":  # H64 derived: share x population
        return a[0] / 100.0 * a[1] if a[1] else None
    return None


def _codes(conn: sqlite3.Connection) -> List[str]:
    return [r[0] for r in conn.execute("SELECT code FROM country ORDER BY code")]


def _sum_countries(conn: sqlite3.Connection, indicator: str, year: int,
                   cache: Dict[str, Dict[int, float]],
                   codes: Optional[List[str]] = None) -> Optional[float]:
    total, n = 0.0, 0
    for code in (codes if codes is not None else _codes(conn)):
        v = _indicator_value(conn, indicator, code, year, cache)
        if v is not None:
            total += v
            n += 1
    return total if n else None


def _weighted_mean(conn: sqlite3.Connection, weight: str, value: str, year: int,
                   cache: Dict[str, Dict[int, float]],
                   codes: Optional[List[str]] = None) -> Optional[float]:
    num = den = 0.0
    for code in (codes if codes is not None else _codes(conn)):
        w = _indicator_value(conn, weight, code, year, cache)
        v = _indicator_value(conn, value, code, year, cache)
        if w is None or v is None or w <= 0:
            continue
        num += w * v
        den += w
    return num / den if den else None


def world_value(conn: sqlite3.Connection, indicator: str, year: int,
                cache: Optional[Dict[str, Dict[int, float]]] = None,
                balanced: bool = False,
                win: Optional[tuple] = None) -> Optional[float]:
    """Reporting-world aggregate. Sums and documented ratios; no imputation.
    H67 balanced=True: fixed reporter set present every year of `win`
    (same codes for numerator/denominator/weights within the indicator)."""
    cache = cache if cache is not None else {}
    if balanced and win is not None:
        codes = rob.balanced_codes(conn, indicator, win[0], win[1], cache)
        if not codes:
            return None
        if indicator in WORLD_HELPERS:
            share_id, pop_id, kind = WORLD_HELPERS[indicator]
            pop = _sum_countries(conn, pop_id, year, cache, codes)
            mean = _weighted_mean(conn, pop_id, share_id, year, cache, codes)
            if mean is None or pop is None:
                return None
            return mean / 100.0 * pop if kind == "share_of" else mean * pop
        if indicator in RATIO_AGG:
            num, den = RATIO_AGG[indicator]
            nv = _sum_countries(conn, num, year, cache, codes)
            dv = _sum_countries(conn, den, year, cache, codes)
            return nv / dv if nv is not None and dv else None
        if indicator in WEIGHTED_MEAN:
            weight, value = WEIGHTED_MEAN[indicator]
            return _weighted_mean(conn, weight, value, year, cache, codes)
        if indicator == "energy_self_sufficiency":
            imp = _weighted_mean(conn, "energy_use_total",
                                 "energy_imports_share", year, cache, codes)
            return 100.0 - imp if imp is not None else None
        return _sum_countries(conn, indicator, year, cache, codes)
    if indicator in WORLD_HELPERS:
        share_id, pop_id, kind = WORLD_HELPERS[indicator]
        pop = world_value(conn, pop_id, year, cache)
        mean = _weighted_mean(conn, pop_id, share_id, year, cache)
        if mean is None or pop is None:
            return None
        return mean / 100.0 * pop if kind == "share_of" else mean * pop
    if indicator in DIRECT_ADDITIVE:
        row = conn.execute(
            "SELECT SUM(value) s, COUNT(*) n FROM country_year WHERE indicator=? "
            "AND year=? AND value IS NOT NULL", (indicator, year)).fetchone()
        return float(row["s"]) if row and row["s"] is not None and row["n"] else None
    if indicator in DERIVED_ADDITIVE:
        return _sum_countries(conn, indicator, year, cache)
    if indicator in RATIO_AGG:
        num, den = RATIO_AGG[indicator]
        nv, dv = world_value(conn, num, year, cache), world_value(conn, den, year, cache)
        return nv / dv if nv is not None and dv else None
    if indicator in WEIGHTED_MEAN:
        weight, value = WEIGHTED_MEAN[indicator]
        return _weighted_mean(conn, weight, value, year, cache)
    if indicator == "energy_self_sufficiency":
        imp = world_value(conn, "energy_imports_share", year, cache)
        return 100.0 - imp if imp is not None else None
    return None


def _value(conn, code: str, indicator: str, year: int, cache,
           balanced: bool = False, win: Optional[tuple] = None) -> Optional[float]:
    if code == "WLD":
        return world_value(conn, indicator, year, cache,
                           balanced=balanced, win=win)
    return _indicator_value(conn, indicator, code, year, cache)


def _first_observation(conn, code: str, indicator: str, lo: int, hi: int, cache,
                       balanced: bool = False, win: Optional[tuple] = None):
    """Earliest stored year in [lo, hi] (never interpolated)."""
    for year in range(int(lo), int(hi) + 1):
        v = _value(conn, code, indicator, year, cache, balanced=balanced, win=win)
        if v is not None:
            return year, v
    return None, None


def _last_observation(conn, code: str, indicator: str, lo: int, hi: int, cache,
                      balanced: bool = False, win: Optional[tuple] = None):
    """Latest stored year in [lo, hi] (never extrapolated)."""
    for year in range(int(hi), int(lo) - 1, -1):
        v = _value(conn, code, indicator, year, cache, balanced=balanced, win=win)
        if v is not None:
            return year, v
    return None, None


#: H64 low-base rule: count indicators need a minimum smoothed baseline
#: level or they are reported-but-excluded (tiny bases make ratios explode).
COUNT_MIN_BASELINE = {"patent_applications": 100.0, "space_objects_launched": 10.0,
                      "scientific_articles": 1000.0, "trademark_applications": 1000.0}


def smoothed_baseline(series: Dict[int, float], b_year: int) -> Optional[float]:
    vals = [series[y] for y in range(b_year - 2, b_year + 3) if y in series]
    return sum(vals) / len(vals) if vals else None


def passes_low_base(iid: str, value: Optional[float]) -> bool:
    return iid not in COUNT_MIN_BASELINE or (
        value is not None and value >= COUNT_MIN_BASELINE[iid])


def _bounded_ancestor(iid: str) -> Optional[str]:
    from modules.simulators.popula_dyn.ext.earth.capability_spec import _ancestors
    bounded = sorted(a for a in _ancestors(iid)
                     if class_spec(a).get("ceiling") is not None)
    return bounded[0] if bounded else None


def _ratios_with_exclusions(conn, code: str, indicator_ids: Sequence[str],
                            baseline: int, latest: int, cache,
                            balanced: bool = False):
    win = (baseline, latest) if balanced else None
    out, excluded, verdicts = {}, [], []
    for iid in indicator_ids:
        b_year, v0 = _first_observation(conn, code, iid, baseline, latest, cache,
                                        balanced=balanced, win=win)
        l_year, v1 = _last_observation(conn, code, iid, baseline, latest, cache,
                                       balanced=balanced, win=win)
        # H67 low-base verdicts on the correct quantity (see §4.4): counts
        # test the smoothed count; share-derived series report the smoothed
        # underlying share; everything else reports its baseline level.
        verdict = {"indicator": iid, "basis": "baseline level",
                   "baseline_value": v0, "threshold": None,
                   "verdict": "pass (no minimum defined)"}
        if b_year is None:
            verdict["verdict"] = "no observation in window"
        elif iid in COUNT_MIN_BASELINE:
            vals = [v for v in (_value(conn, code, iid, y, cache,
                                        balanced=balanced, win=win)
                                for y in range(b_year - 2, b_year + 3)) if v is not None]
            sm = sum(vals) / len(vals) if vals else None
            verdict.update({"basis": "smoothed count baseline",
                            "baseline_value": round(sm, 2) if sm is not None else None,
                            "threshold": COUNT_MIN_BASELINE[iid],
                            "verdict": "pass" if passes_low_base(iid, sm)
                                       else "excluded (low-base)"})
        else:
            anc = _bounded_ancestor(iid)
            if anc is not None and b_year is not None:
                svals = [v for v in (_value(conn, code, anc, y, cache,
                                             balanced=balanced, win=win)
                                     for y in range(b_year - 2, b_year + 3))
                         if v is not None]
                sm = sum(svals) / len(svals) if svals else None
                is_scale = class_spec(iid).get("class") == SCALE
                verdict.update({
                    "basis": f"underlying bounded input ({anc}) smoothed baseline",
                    "baseline_value": round(sm, 3) if sm is not None else None,
                    "verdict": ("pass (bounded_exempt documented)" if is_scale
                                else "access floor — not target-bearing")})
        verdicts.append(verdict)
        if v0 is None or v1 is None or v0 == 0 or l_year <= b_year:
            continue
        if iid in COUNT_MIN_BASELINE:
            if not passes_low_base(iid, verdict["baseline_value"]):
                excluded.append({"indicator": iid,
                                 "reason": f"low-base: smoothed baseline {verdict['baseline_value']} "
                                           f"< minimum {COUNT_MIN_BASELINE[iid]}"})
                continue
            v0 = verdict["baseline_value"]
        ratio = v1 / v0
        if INDICATORS.get(iid, {}).get("inverse"):
            if v1 == 0:
                continue
            ratio = v0 / v1
        if ratio > 0:
            out[iid] = ratio
    return out, excluded, verdicts


def _ratios(conn, code: str, indicator_ids: Sequence[str], baseline: int,
            latest: int, cache) -> Dict[str, float]:
    return _ratios_with_exclusions(conn, code, indicator_ids, baseline, latest, cache)[0]


def _geo(values: Iterable[float]) -> Optional[float]:
    vals = [v for v in values if v is not None and v > 0]
    return math.exp(sum(math.log(v) for v in vals) / len(vals)) if vals else None


def pillar_ratios(conn, code: str, baseline: int, latest: int, cache,
                  balanced: bool = False) -> Dict[str, Any]:
    out = {}
    years = latest - baseline
    for pid, pillar in PILLARS.items():
        ids = pillar["indicators"]
        ratios, excluded, verdicts = _ratios_with_exclusions(
            conn, code, ids, baseline, latest, cache, balanced=balanced)
        enough = len(ratios) >= MIN_INDICATORS_PER_PILLAR
        ratio = _geo(ratios.values()) if enough else None
        out[pid] = {"ratio": ratio,
                    "cagr": round(ratio ** (1.0 / years) - 1.0, 4)
                    if ratio and years > 0 else None,
                    "n_indicators": len(ratios), "computed": bool(enough),
                    "excluded_low_base": excluded, "low_base_verdicts": verdicts,
                    "indicators": {k: round(v, 4) for k, v in ratios.items()}}
    return out


def scale_pillar_ratios(pillars: Dict[str, Any], years: int) -> Dict[str, Any]:
    """H53+H67: keep only `scale` indicators, excluding REVIEW series."""
    scale = set(scale_indicators())
    out = {}
    for pid, d in pillars.items():
        ratios = {k: v for k, v in (d.get("indicators") or {}).items()
                  if k in scale and k not in REVIEW_INDICATORS}
        excluded_review = [{"indicator": k, "reason": REVIEW_INDICATORS[k]}
                           for k in (d.get("indicators") or {})
                           if k in REVIEW_INDICATORS]
        enough = len(ratios) >= MIN_INDICATORS_PER_PILLAR
        ratio = _geo(ratios.values()) if enough else None
        out[pid] = {"ratio": ratio,
                    "cagr": round(ratio ** (1.0 / years) - 1.0, 4)
                    if ratio and years > 0 else None,
                    "n_indicators": len(ratios), "computed": bool(enough),
                    "excluded_low_base": d.get("excluded_low_base") or [],
                    "excluded_review": excluded_review,
                    "low_base_verdicts": d.get("low_base_verdicts") or [],
                    "indicators": {k: round(v, 4) for k, v in ratios.items()}}
    return out


def _bounded_metrics(conn, code: str, baseline: int, latest: int, cache,
                     ids) -> List[Dict[str, Any]]:
    out = []
    for iid in ids:
        spec = INDICATORS[iid]
        b_year, v0 = _first_observation(conn, code, iid, baseline, latest, cache)
        l_year, v1 = _last_observation(conn, code, iid, baseline, latest, cache)
        meta = class_spec(iid)
        ceiling = meta.get("ceiling")
        direction = meta.get("direction", "ambiguous")
        headroom = None
        if v1 is not None and ceiling is not None and direction == "higher_better":
            headroom = round(ceiling - v1, 2)
        elif v1 is not None and meta.get("floor") is not None and direction == "lower_better":
            headroom = round(v1 - meta["floor"], 2)
        out.append({"indicator": iid, "pillar": spec["pillar"],
                    "class": meta["class"], "unit": spec["unit"],
                    "baseline_year": b_year, "latest_year": l_year,
                    "baseline": v0, "latest": v1,
                    "change_pct": round((v1 / v0 - 1.0) * 100.0, 2)
                    if v0 and v1 is not None else None,
                    "ceiling": ceiling, "floor": meta.get("floor"),
                    "direction": direction, "headroom": headroom,
                    "milestone": (None if ceiling is None or v1 is None else
                                  ("reached" if v1 >= 0.9 * ceiling else "gap")),
                    "note": meta.get("note")})
    return out


def compute_composite(pillars: Dict[str, Any], weights: Optional[Dict[str, float]] = None,
                      min_pillars: int = MIN_PILLARS) -> Dict[str, Any]:
    usable = {p: d for p, d in pillars.items() if d["computed"] and d["ratio"]}
    n = len(usable)
    total = len(PILLARS)
    coverage = round(n / total, 3) if total else 0.0
    if n < min_pillars:
        return {"computed": False, "coverage_fraction": coverage, "pillars_used": n,
                "reason": f"coverage rule not met: {n} < {min_pillars} pillars"}
    w = weights or {p: 1.0 / n for p in usable}
    log_cci = sum(w[p] * math.log(usable[p]["ratio"]) for p in usable)
    return {"computed": True, "coverage_fraction": coverage, "pillars_used": n,
            "weights": {p: round(v, 4) for p, v in w.items()},
            "cci": round(math.exp(log_cci), 3)}


def guardrail_status(conn, code: str, baseline: int, latest: int,
                     cache) -> Dict[str, Any]:
    """Backward-compatible entry point; H53 logic lives in capability_guardrails."""
    return guards_mod.evaluate(conn, code, baseline, latest, cache)


def weight_sensitivity(pillars: Dict[str, Any], draws: int = DRAWS,
                       seed: int = SEED) -> Dict[str, Any]:
    usable = {p: d["ratio"] for p, d in pillars.items() if d["computed"] and d["ratio"]}
    if len(usable) < MIN_PILLARS:
        return {"computed": False, "reason": "composite not computed"}
    rng, names = random.Random(seed), sorted(usable)
    samples, tops = [], {p: 0 for p in names}
    for _ in range(draws):
        raw = [rng.gammavariate(1.0, 1.0) for _ in names]
        total = sum(raw) or 1.0
        w = [x / total for x in raw]
        log_cci = sum(wi * math.log(usable[p]) for wi, p in zip(w, names))
        samples.append(math.exp(log_cci))
        tops[max(zip(w, names))[1]] += 1
    samples.sort()
    equal_top = max((math.log(usable[p]), p) for p in names)[1]
    dominant = max(tops, key=lambda p: (tops[p], p))
    return {"computed": True, "draws": draws, "alpha": 1.0, "seed": seed,
            "cci_p05": round(samples[int(0.05 * draws)], 3),
            "cci_p50": round(samples[int(0.50 * draws)], 3),
            "cci_p95": round(samples[int(0.95 * draws)], 3),
            "equal_weight_top_pillar": equal_top,
            "dominant_pillar": dominant,
            "top_pillar_frequency": {p: round(c / draws, 3) for p, c in tops.items()},
            "rank_stability": round(tops[equal_top] / draws, 3)}


def baseline_sensitivity(conn, code: str, baselines: Sequence[int], latest: int,
                         cache, scale_only: bool = True) -> List[Dict[str, Any]]:
    out = []
    for b in baselines:
        if b >= latest:
            continue
        pr = pillar_ratios(conn, code, b, latest, cache)
        if scale_only:
            pr = scale_pillar_ratios(pr, latest - b)
        c = compute_composite(pr)
        out.append({"baseline_year": b, "computed": c["computed"],
                    "coverage_fraction": c["coverage_fraction"],
                    "cci": c.get("cci")})
    return out


def reality_check(cci: Optional[float], years: int,
                  pace: Optional[Dict[str, Any]] = None,
                  horizons=(25, 50, 100, 200),
                  multiples=(100, 1000)) -> Dict[str, Any]:
    return pace_mod.reality_check(cci, years, pace, horizons, multiples)


def coverage_sensitivity(ind: Dict[str, Any]) -> Dict[str, Any]:
    loo = ind.get("leave_one_out") or {}
    by = loo.get("by_pillar") or {}
    vals = [d["cci_without"] for d in by.values() if d.get("cci_without")]
    base = loo.get("base_cci")
    return {"method": "leave-one-covered-pillar-out (Scale Index)",
            "base_cci": base, "min_cci": min(vals) if vals else None,
            "max_cci": max(vals) if vals else None,
            "n_subsets": len(vals),
            "gate": "drop-one diagnostic uses min_pillars=2; the index gate is 3",
            "v1_reference_coverage": ind.get("v1_composite", {}).get("coverage_fraction"),
            "scale_coverage": ind["composite"]["coverage_fraction"],
            "note": "coverage subset sensitivity; v1 reference is reported separately and is not the target-bearing index"}


def _summary(conn, code: str, baseline: int, latest: int,
             cache) -> Dict[str, Any]:
    all_pillars = pillar_ratios(conn, code, baseline, latest, cache)
    scale_pillars = scale_pillar_ratios(all_pillars, latest - baseline)
    composite = compute_composite(scale_pillars)
    # H67: headline WLD composite uses the balanced (fixed-reporter) panel;
    # the available-country composite is retained alongside, never hidden.
    balanced_fallback = False
    if code == "WLD":
        bal_raw = pillar_ratios(conn, code, baseline, latest, cache, balanced=True)
        scale_bal = scale_pillar_ratios(bal_raw, latest - baseline)
        comp_bal = compute_composite(scale_bal)
        if not comp_bal["computed"] and composite["computed"]:
            # Sparse panels can have no fixed reporters: fall back to the
            # available-country composite, flagged, never silently.
            balanced_fallback = True
    else:
        scale_bal, comp_bal = scale_pillars, composite
    if code == "WLD" and comp_bal["computed"]:
        head_pillars, head_composite = scale_bal, comp_bal
    else:
        head_pillars, head_composite = scale_pillars, composite
    v1_composite = compute_composite(all_pillars)
    guards = guards_mod.evaluate(conn, code, baseline, latest, cache)
    indicators = {}
    for pid, pillar in PILLARS.items():
        for iid in pillar["indicators"]:
            b_year, v0 = _first_observation(conn, code, iid, baseline, latest, cache)
            l_year, v1 = _last_observation(conn, code, iid, baseline, latest, cache)
            span = (l_year - b_year) if (b_year and l_year and l_year > b_year) else None
            indicators[iid] = {
                "baseline_year": b_year, "latest_year": l_year,
                "baseline": v0, "latest": v1,
                "cagr": round((v1 / v0) ** (1.0 / span) - 1.0, 4)
                if v0 and v1 and v0 > 0 and v1 > 0 and span else None,
                "status": "OBSERVED" if INDICATORS[iid]["status"] == "AVAILABLE" else "DERIVED",
            }
    floors = _bounded_metrics(conn, code, baseline, latest, cache,
                              [i for i in access_indicators()
                               if i in indicators])
    quality = _bounded_metrics(conn, code, baseline, latest, cache,
                               [i for i in quality_indicators()
                                if i in indicators])
    return {"code": code, "baseline_year": baseline, "latest_year": latest,
            "indicators": indicators, "pillars": all_pillars,
            "scale_pillars": head_pillars, "composite": head_composite,
            "scale_pillars_unbalanced": scale_pillars,
            "scale_pillars_balanced": scale_bal,
            "composite_unbalanced": composite, "composite_balanced": comp_bal,
            "balanced_fallback": balanced_fallback,
            "tech_diagnosis": (rob.tech_diagnosis(conn, baseline, latest, cache)
                               if code == "WLD" else None),
            "v1_composite": v1_composite, "floors": floors, "quality": quality,
            "contributions_v1": {
                "pillars": contrib.pillar_contributions(v1_composite, all_pillars),
                "indicators": contrib.indicator_contributions(all_pillars, v1_composite)},
            "contributions_scale": {
                "pillars": contrib.pillar_contributions(head_composite, head_pillars),
                "indicators": contrib.indicator_contributions(head_pillars, head_composite)},
            "guardrails": guards,
            "admissible": guards["admissible"] if head_composite["computed"] else None}


def _year_span(conn, code: str) -> Dict[str, Optional[int]]:
    years = []
    for iid in COMPOSITE_RAW:
        vals = _series(conn, code, iid) if code != "WLD" else {}
        if vals:
            years.append((min(vals), max(vals)))
    if not years:
        return {"first": None, "latest": None}
    return {"first": max(y[0] for y in years), "latest": min(y[1] for y in years)}


def build(conn: Optional[sqlite3.Connection] = None, *,
          baseline: Optional[int] = None, latest: Optional[int] = None) -> Dict[str, Any]:
    own = conn is None
    conn = conn or connect()
    try:
        span = _year_span(conn, "IND")
        latest = latest or span["latest"]
        baseline = baseline or (DEFAULT_BASELINE if span["first"] is None
                                else max(DEFAULT_BASELINE, span["first"]))
        if latest is None or latest <= baseline:
            raise ValueError(f"no usable window: baseline={baseline} latest={latest}")
        cache: Dict[str, Dict[int, float]] = {}
        registry = build_registry(conn)
        ind = _summary(conn, "IND", baseline, latest, cache)
        wld = _summary(conn, "WLD", baseline, latest, cache)

        def _pace(code: str):
            # H67: WLD pace uses the balanced panel (headline composite basis).
            return pace_mod.rolling_pace(
                lambda s, e: compute_composite(
                    scale_pillar_ratios(
                        pillar_ratios(conn, code, s, e, cache,
                                      balanced=(code == "WLD")), e - s)),
                baseline, latest, PACE_MIN_YEARS)

        for side, code in ((ind, "IND"), (wld, "WLD")):
            side["pace"] = _pace(code)
            side["weight_sensitivity"] = weight_sensitivity(side["scale_pillars"])
            side["baseline_sensitivity"] = baseline_sensitivity(
                conn, code, (1990, 2000, 2010), latest, cache, scale_only=True)
            side["leave_one_out"] = rob.leave_one_out(
                conn, code, baseline, latest, cache, 2, scale_only=True)
            side["coverage_sensitivity"] = coverage_sensitivity(side)
            side["reality_check"] = reality_check(
                side["composite"].get("cci"), latest - baseline, side["pace"])
        retrieved_at = max((r["retrieved_at"] for r in registry
                            if r.get("retrieved_at")), default=None)
        cover = {p: {"n_indicators": d["n_indicators"], "computed": d["computed"]}
                 for p, d in ind["pillars"].items()}
        scale_cover = {p: {"n_indicators": d["n_indicators"],
                           "computed": d["computed"]}
                       for p, d in ind["scale_pillars"].items()}
        report = {
            "version": VERSION, "label": "civilizational capability index v1.3 (Scale Index + floors)",
            "claim_tier": {"baseline_values": CLAIM_TIERS[0], "composite": CLAIM_TIERS[1]},
            "as_of": {"baseline_year": baseline, "latest_year": latest,
                      "retrieved_at": retrieved_at,
                      "note": "each indicator uses its latest stored year in the window; vintages listed"},
            "methodology": {
                "classes": ["scale", "access_adoption", "rate_quality", "inverse_risk"],
                "scale_index": "geometric mean over covered pillars, scale indicators only; equal pillar weights (D4)",
                "access_rule": "bounded access/adoption is a non-compensatory floor/milestone, never a multiplicative target",
                "quality_rule": "bounded rate/quality is reported with a stated direction; excluded from the Scale Index",
                "guardrail_rule": "any effective breach → NOT ADMISSIBLE; within-noise breaches are reported but not effective",
                "pace_rule": "rolling windows of at least 15 years; median/range + window-choice bootstrap band",
                "hold": "no new indicators without a class, ceiling/floor and density; H53 hold recorded in docs",
                "class_propagation_rule": "H67: an indicator derived from any bounded input (ceiling) inherits the bounded class unless a documented bounded_exempt argument removes the bound; validator fails CI on violations",
                "balanced_rule": "H67: WLD headline composite and pace use the balanced (fixed-reporter) panel; available-country aggregates reported alongside; if the balanced panel cannot compute, headline falls back to available-country with balanced_fallback=true",
                "review_rule": "H67: REVIEW_INDICATORS are excluded from the Scale Index geometric mean until their stored series is explained/repaired; listed per pillar",
                "low_base_rule": "H67: minimum-baseline test on smoothed counts for count indicators, on the smoothed underlying bounded input for share-derived series; verdicts per indicator",
            },
            "weighting": {"assumption": "equal weights across covered pillars",
                          "status": "CONFIRMED (D4, 2026-12-06)",
                          "treatment": "neutral prior; sensitivity is reported, not treated as belief"},
            "coverage_rule": {"min_pillars": MIN_PILLARS,
                              "min_indicators_per_pillar": MIN_INDICATORS_PER_PILLAR,
                              "scale_indicators": [i for i in scale_indicators()
                                                   if any(i in p["indicators"]
                                                          for p in PILLARS.values())],
                              "review_excluded": sorted(REVIEW_INDICATORS),
                              "coverage_fraction_ind": ind["composite"]["coverage_fraction"],
                              "coverage_fraction_wld": wld["composite"]["coverage_fraction"],
                              "v1_reference_fraction_ind": ind["v1_composite"]["coverage_fraction"],
                              "v1_reference_fraction_wld": wld["v1_composite"]["coverage_fraction"],
                              "pillars": cover, "scale_pillars": scale_cover},
            "guardrail_policy": ind["guardrails"]["policy"],
            "registry_validation": validate_registry(registry),
            "lineage_audit": lineage_audit(),
            "classes": class_rows(conn, registry),
            "vintages": rob.vintage_rows(conn),
            "gaps": rob.gap_ranking(conn),
            "registry": registry, "ind": ind, "wld": wld,
            "claim_bridge": {
                "engine_output_label": "economic-output multiple (one pillar proxy)",
                "index_label": "civilizational capability index v1.3 (Scale Index)",
                "conversion": "UNCONVERTED: engine output is a year-50 GDP ratio; the index is a multi-pillar scale ratio",
                "claim_tiers": list(CLAIM_TIERS), "forecast": False},
        }
        report["versions"] = versions.build(report)
        return report
    finally:
        if own:
            conn.close()
