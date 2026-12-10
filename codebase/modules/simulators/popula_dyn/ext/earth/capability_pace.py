"""H53: rolling-window pace, uncertainty band and years-to-target arithmetic.

Windows overlap, so the bootstrap band is an indicative uncertainty band over
window choice, not an independent-sample confidence interval. Every result is
arithmetic on stored observations; nothing is projected.
"""
from __future__ import annotations

import math
import random
from typing import Any, Callable, Dict, List

from modules.simulators.popula_dyn.ext.earth.capability_spec import (
    PACE_BOOTSTRAP, PACE_MIN_YEARS, PACE_SEED)


def _pct(values: List[float], q: float) -> float:
    return values[min(len(values) - 1, int(q * len(values)))]


def rolling_pace(build: Callable[[int, int], Dict[str, Any]], baseline: int,
                 latest: int, min_years: int = PACE_MIN_YEARS,
                 draws: int = PACE_BOOTSTRAP, seed: int = PACE_SEED) -> Dict[str, Any]:
    paces: List[float] = []
    windows = []
    for start in range(int(baseline), int(latest) - min_years + 1):
        for end in range(start + min_years, int(latest) + 1):
            comp = build(start, end)
            if not comp.get("computed") or not comp.get("cci"):
                continue
            pace = comp["cci"] ** (1.0 / (end - start)) - 1.0
            paces.append(pace)
            windows.append({"start": start, "end": end,
                            "cci": comp["cci"], "pace": round(pace, 5)})
    if not paces:
        return {"computed": False, "reason": f"no window of at least {min_years} years",
                "min_years": min_years, "windows": 0}
    ordered = sorted(paces)
    rng = random.Random(seed)
    boot = sorted(
        sum(rng.choice(paces) for _ in range(len(paces))) / len(paces)
        for _ in range(draws))
    return {
        "computed": True, "min_years": min_years, "windows": len(paces),
        "median": round(_pct(ordered, 0.5), 5),
        "min": round(ordered[0], 5), "max": round(ordered[-1], 5),
        "p05": round(_pct(boot, 0.05), 5), "p95": round(_pct(boot, 0.95), 5),
        "draws": draws, "seed": seed,
        "note": "overlapping windows; band reflects window choice, not independent samples",
        "by_window": windows,
    }


def years_to_target(multiple: float, rate: float) -> float | None:
    if rate is None or rate <= 0 or multiple <= 1:
        return None
    return round(math.log(multiple) / math.log(1.0 + rate), 1)


def reality_check(cci, years: int, pace: Dict[str, Any] | None = None,
                  horizons=(25, 50, 100, 200),
                  multiples=(100, 1000)) -> Dict[str, Any]:
    required = {str(h): {str(m): round(m ** (1.0 / h) - 1.0, 4)
                         for m in multiples} for h in horizons}
    observed = None
    if cci and cci > 0 and years > 0:
        observed = round(cci ** (1.0 / years) - 1.0, 4)
    rates = {"min": pace.get("min"), "median": pace.get("median"),
             "max": pace.get("max")} if pace and pace.get("computed") else {}
    ytt = {str(m): {k: years_to_target(m, r) for k, r in rates.items()}
           for m in multiples}
    return {"required_cagr": required, "observed_composite_cagr": observed,
            "observed_years": years, "cci_latest": cci,
            "observed_pace": rates or None, "years_to_target_at_observed": ytt or None,
            "note": "arithmetic only, not a forecast"}


__all__ = ["rolling_pace", "years_to_target", "reality_check"]
