"""H53 guardrails: three emissions variants, inequality noise, explicit rule.

A guardrail breach is effective unless the change is statistically
indistinguishable from noise. The noise rule is deliberately simple and stated:
fewer than five annual observations, or a 95% OLS interval on the change that
includes zero. Thresholds remain `UNSOURCED`; no external SLA is invented.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

from modules.simulators.popula_dyn.ext.earth.capability_spec import (
    EMISSION_VARIANTS, GUARDRAILS, NOISE_MAX_CHANGE_PCT, NOISE_MIN_OBS, NOISE_Z)

Pair = Tuple[int, float]


def _value(conn, code: str, indicator: str, year: int, cache):
    from modules.simulators.popula_dyn.ext.earth import capability_index as ci
    return ci._value(conn, code, indicator, year, cache)


def _annual(conn, code: str, indicator: str, baseline: int, latest: int,
            cache) -> List[Pair]:
    out = []
    for year in range(int(baseline), int(latest) + 1):
        v = _value(conn, code, indicator, year, cache)
        if v is not None:
            out.append((year, float(v)))
    return out


def _derived_annual(conn, code: str, variant: str, baseline: int, latest: int,
                    cache) -> List[Pair]:
    out = []
    for year in range(int(baseline), int(latest) + 1):
        pc = _value(conn, code, "co2_per_capita", year, cache)
        pop = _value(conn, code, "population", year, cache)
        gdp = _value(conn, code, "real_gdp_pwt", year, cache)
        if pc is None or pop is None:
            continue
        total = pc * pop
        if variant == "per_capita":
            out.append((year, pc))
        elif variant == "absolute":
            out.append((year, total))
        elif variant == "intensity" and gdp:
            out.append((year, total / gdp))
    return out


def _ols(pairs: List[Pair]) -> Dict[str, Any]:
    n = len(pairs)
    if n < 2:
        return {"n": n, "slope": None, "se": None, "change": None,
                "within_noise": True, "reason": "fewer than 2 observations"}
    xs = [p[0] for p in pairs]
    ys = [p[1] for p in pairs]
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if not sxx:
        return {"n": n, "slope": None, "se": None, "change": None,
                "within_noise": True, "reason": "no year variation"}
    slope = sum((x - mx) * (y - my) for x, y in pairs) / sxx
    intercept = my - slope * mx
    resid = [y - (intercept + slope * x) for x, y in pairs]
    if n > 2:
        se = math.sqrt(sum(r * r for r in resid) / (n - 2) / sxx)
    else:
        se = None
    span = xs[-1] - xs[0]
    change = slope * span
    pct = ((ys[-1] / ys[0] - 1.0) * 100.0) if ys[0] else None
    if n < NOISE_MIN_OBS:
        within = pct is None or abs(round(pct, 6)) <= NOISE_MAX_CHANGE_PCT
        return {"n": n, "slope": slope, "se": se, "change": change,
                "change_pct": pct, "within_noise": within,
                "reason": (f"n={n} < {NOISE_MIN_OBS}" if within else
                           f"n={n} < {NOISE_MIN_OBS} but change {pct:+.1f}% exceeds "
                           f"{NOISE_MAX_CHANGE_PCT:.0f}%")}
    if se is None:
        return {"n": n, "slope": slope, "se": None, "change": change,
                "within_noise": True, "reason": "standard error unavailable"}
    band = NOISE_Z * se * span
    return {"n": n, "slope": slope, "se": se, "change": change,
            "noise_band": band, "within_noise": abs(change) <= band,
            "reason": "95% OLS band includes zero" if abs(change) <= band else "change exceeds noise"}


def _first_last(pairs: List[Pair]) -> Tuple[Optional[int], Optional[float],
                                            Optional[int], Optional[float]]:
    if not pairs:
        return None, None, None, None
    return pairs[0][0], pairs[0][1], pairs[-1][0], pairs[-1][1]


def _change(v0: Optional[float], v1: Optional[float]) -> Optional[float]:
    return round((v1 / v0 - 1.0) * 100.0, 2) if v0 and v1 is not None else None


def _variant(conn, code: str, variant: Dict[str, Any], baseline: int,
             latest: int, cache) -> Dict[str, Any]:
    pairs = _derived_annual(conn, code, variant["id"], baseline, latest, cache)
    b_year, v0, l_year, v1 = _first_last(pairs)
    stats = _ols(pairs)
    passed = None
    if v0 is not None and v1 is not None:
        passed = v1 <= v0
    return {**variant, "baseline_year": b_year, "latest_year": l_year,
            "baseline": v0, "latest": v1, "change_pct": _change(v0, v1),
            "observations": len(pairs), "noise": stats,
            "status": ("UNAVAILABLE" if passed is None else
                       ("PASS" if passed else
                        ("BREACHED_WITHIN_NOISE" if stats["within_noise"] else "BREACHED"))),
            "effective_breach": bool(passed is False and not stats["within_noise"])}


def _simple(conn, code: str, indicator: str, baseline: int, latest: int,
            cache) -> Dict[str, Any]:
    pairs = _annual(conn, code, indicator, baseline, latest, cache)
    b_year, v0, l_year, v1 = _first_last(pairs)
    stats = _ols(pairs)
    passed = None
    if v0 is not None and v1 is not None:
        passed = v1 <= v0
    return {"indicator": indicator, "baseline_year": b_year, "latest_year": l_year,
            "baseline": v0, "latest": v1, "change_pct": _change(v0, v1),
            "observations": len(pairs), "noise": stats,
            "status": ("UNAVAILABLE" if passed is None else
                       ("PASS" if passed else
                        ("BREACHED_WITHIN_NOISE" if stats["within_noise"] else "BREACHED"))),
            "effective_breach": bool(passed is False and not stats["within_noise"])}


def evaluate(conn, code: str, baseline: int, latest: int,
             cache) -> Dict[str, Any]:
    mortality = _simple(conn, code, "death_rate", baseline, latest, cache)
    inequality = _simple(conn, code, "gini", baseline, latest, cache)
    emissions = [_variant(conn, code, v, baseline, latest, cache)
                 for v in EMISSION_VARIANTS]
    assessed = sum(1 for g in (mortality, inequality) if g["status"] != "UNAVAILABLE")
    if any(e["status"] != "UNAVAILABLE" for e in emissions):
        assessed += 1
    breaches = [g for g in (mortality, inequality) if g["status"].startswith("BREACHED")]
    breaches += [e for e in emissions if e["status"].startswith("BREACHED")]
    effective = [g for g in breaches if g["effective_breach"]]
    state = "BREACHED" if breaches else ("PASS" if assessed == len(GUARDRAILS) else
                                         ("PARTIAL" if assessed else "UNAVAILABLE"))
    admissible = False if effective else (True if assessed else None)
    return {
        "status": state, "admissible": admissible, "assessed": assessed,
        "effective_breaches": len(effective), "noise_breaches": len(breaches) - len(effective),
        "mortality": mortality, "inequality": inequality, "emissions": emissions,
        "policy": {
            "non_compensatory": True, "tolerance": 0.0,
            "threshold_status": "UNSOURCED",
            "on_breach": "any effective breach → composite NOT ADMISSIBLE",
            "noise_rule": f"n<{NOISE_MIN_OBS} or 95% OLS interval includes zero",
            "emissions_rule": "a breach on any variant counts; intensity improvement never offsets absolute or per-capita growth",
        },
        "guardrails": [
            {**g, "id": "mortality", "indicator": g["indicator"]} for g in (mortality,)
        ] + [{**g, "id": "inequality", "indicator": g["indicator"]} for g in (inequality,)]
          + [{**e, "id": "emissions", "variant": e["id"], "indicator": "co2_per_capita"}
             for e in emissions],
    }


__all__ = ["evaluate", "EMISSION_VARIANTS"]
