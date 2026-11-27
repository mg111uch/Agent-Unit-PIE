"""Governor metrics beyond dual-pass (H30, task 7).

Keeps `dual` but adds continuous comparisons against `null_with_friction`:
output multiple ratio, welfare-mean and worst-off deltas, worst dimension and
shock recovery, with intervals across seeds. One attainable setting (10x dual)
is included so the dual metric has signal even when 100x/1000x are saturated.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import packs
from modules.simulators.popula_dyn.ext.governance import baseline, harness
from modules.simulators.popula_dyn.ext.governance import model as gov_model
from modules.simulators.popula_dyn.ext.shocks import stress

SEEDS = (7, 23, 42)
ATTAINABLE_TARGET = 10.0


def _rows(doc: Mapping[str, Any]) -> Dict[str, Dict[str, Any]]:
    return dict(doc.get("governors") or {})


def continuous(governor_docs: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """Per-governor deltas vs the friction null, with cross-seed intervals."""
    per: Dict[str, Dict[str, List[float]]] = {}
    regimes = []
    for doc in governor_docs:
        regimes.append(doc.get("regime"))
        for name, row in _rows(doc).items():
            null = row.get("friction_null_holdout") or {}
            held = row.get("holdout") or {}
            rec = per.setdefault(name, {"multiple_ratio": [],
                                        "welfare_delta": [],
                                        "worst_off_delta": [], "dual": []})
            if null.get("multiple") and held.get("multiple"):
                rec["multiple_ratio"].append(float(held["multiple"])
                                             / float(null["multiple"]))
            for key, out in (("welfare_mean", "welfare_delta"),
                             ("worst_off", "worst_off_delta")):
                if null.get(key) is not None and held.get(key) is not None:
                    rec[out].append(float(held[key]) - float(null[key]))
            if held.get("dual") is not None:
                rec["dual"].append(float(held["dual"]))
    out = {}
    for name, rec in per.items():
        out[name] = {}
        for key, values in rec.items():
            if values:
                out[name][key] = {"median": float(np.median(values)),
                                  "min": float(min(values)),
                                  "max": float(max(values)),
                                  "n": len(values)}
    return {"n_seeds": len(governor_docs), "regimes": regimes,
            "comparison": "holdout vs null_with_friction on the same variants",
            "governors": out}


def attainable(config: Optional[Mapping[str, Any]] = None, *,
               horizon: int = 20, seed: int = 23,
               regime: str = "recession") -> Dict[str, Any]:
    """Run governors at a 10x dual target, where the friction null can score."""
    from modules.simulators.popula_dyn.ext.shocks import library
    cfg = dict(config or packs.build("urban")[0])
    calibration = library.report().get("calibration") or {}
    if regime != "none":
        cfg["shocks"] = {"mode": "draw", "seed": int(seed),
                         "regime": regime,
                         "calibration": dict(calibration[regime])}
    cfg["horizon_years"] = int(horizon)
    cfg["record_every_years"] = 1
    # several variants are needed for the dual to be a fraction, not 0 or 1
    cfg["scenarios"] = 8

    targets = (10.0, 50.0, 100.0, 150.0, 200.0)

    def duals(result: Mapping[str, Any]) -> Dict[float, float]:
        mult = np.asarray(result.get("final_multiple"), float)
        sustain = np.asarray(result.get("sustainable"), bool)
        size = min(len(mult), len(sustain))
        return {t: float(np.mean((mult[:size] >= t) & sustain[:size]))
                for t in targets}

    factories = {"null_with_friction": lambda: baseline.FrictionNullGovernor()}
    factories.update(stress.GOVERNORS)
    raw: Dict[str, Dict[float, float]] = {}
    medians: Dict[str, float] = {}
    for name, factory in factories.items():
        result = gov_model.governed_run(factory(), cfg, horizon=int(horizon),
                                        seed=int(seed))
        raw[name] = duals(result)
        medians[name] = float(np.median(np.asarray(
            result["final_multiple"], float)))
    base = raw["null_with_friction"]
    # a target is informative when the baseline is attainable but not saturated
    informative = [t for t in targets if 0.0 < base[t] < 1.0]
    target = (min(informative, key=lambda t: abs(base[t] - 0.5))
              if informative else ATTAINABLE_TARGET)
    winners = [name for name in raw
               if name != "null_with_friction"
               and raw[name][target] > base[target]]
    return {"target": target, "target_scan": list(targets),
            "dual_by_target": raw, "median_multiples": medians,
            "regime": regime, "seed": seed, "horizon_years": horizon,
            "baseline_dual": base[target], "winners": winners,
            "note": "targets are scenario thresholds, not sourced; the "
                    "informative target is where the friction baseline is "
                    "attainable but not saturated"}


def report(governor_docs: Sequence[Mapping[str, Any]], *,
           config: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    return {"version": "h30-v1", "label": "MECHANISTIC_SCENARIO",
            "continuous": continuous(governor_docs),
            "attainable": attainable(config)}


__all__ = ["ATTAINABLE_TARGET", "attainable", "continuous", "report"]
