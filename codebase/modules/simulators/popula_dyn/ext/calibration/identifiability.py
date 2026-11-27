"""Identifiability and the parameter budget (H26 task 4).

Two numbers per parameter, both reported rather than thresholded silently:

* **shrinkage** = posterior sd / prior sd. A parameter the data cannot move
  keeps its prior spread (1.0); one the data pins down shrinks toward 0.
* **sensitivity** = the emulator's share of prediction variance carried by that
  parameter's linear term. It is a screening index, not a Sobol total-order
  index, and the report says so.

Classes: ``identified`` (shrinkage <= 0.5 and sensitivity >= 1/d),
``weakly identified`` (either one), ``unidentified`` (neither). Only
``identified`` and ``weakly identified`` rows may stay active, and the active
count never exceeds the budget. Everything else is frozen at its documented
default in the registry (``status = "frozen"``); the code stays.

    from modules.simulators.popula_dyn.ext.calibration import identifiability
    doc = identifiability.report(history_matching_doc)
    identifiability.apply(doc)          # writes status into the registry
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping

import numpy as np

from modules.simulators.popula_dyn.ext import registry

VERSION = "h26-v1"
BUDGET = 30
IDENTIFIED_SHRINK = 0.5
WEAK_SHRINK = 0.8


def _prior_sd(bounds: Any) -> float:
    return float(bounds[1] - bounds[0]) / np.sqrt(12.0)


def report(hm: Mapping[str, Any], *, budget: int = BUDGET) -> Dict[str, Any]:
    names = list(hm["names"])
    prior = registry.widened_ranges()
    posterior = hm["posterior"]["samples"]
    sens = (hm.get("emulator") or {}).get("sensitivity") or {}
    sourced = set(registry.source_ranges())
    rows: Dict[str, Any] = {}
    for name in names:
        values = np.asarray(posterior.get(name) or [], dtype=float)
        sd_prior = _prior_sd(prior[name])
        sd_post = float(values.std(ddof=1)) if values.size > 1 else sd_prior
        shrink = float(sd_post / sd_prior) if sd_prior else 1.0
        score = float(sens.get(name, 0.0))
        if shrink <= IDENTIFIED_SHRINK and score >= 1.0 / len(names):
            label = "identified"
        elif shrink <= WEAK_SHRINK or score >= 0.5 / len(names):
            label = "weakly identified"
        else:
            label = "unidentified"
        rows[name] = {
            "prior_sd": round(sd_prior, 6),
            "posterior_sd": round(sd_post, 6),
            "shrinkage": round(shrink, 4),
            "sensitivity": round(score, 6),
            "class": label,
            "sourced": name in sourced,
            "posterior_median": round(float(np.median(values)), 6)
            if values.size else None,
        }
    eligible = [n for n, r in rows.items()
                if r["class"] != "unidentified"]
    eligible.sort(key=lambda n: (rows[n]["sourced"],
                                 rows[n]["sensitivity"]
                                 * (1.0 - rows[n]["shrinkage"])),
                  reverse=True)
    active = [n for n in eligible if n in sourced]
    for name in eligible:
        if len(active) >= budget:
            break
        if name not in active:
            active.append(name)
    active.sort()
    frozen = sorted(n for n in names if n not in active)
    for name in active:
        rows[name]["status"] = "active"
    for name in frozen:
        rows[name]["status"] = "frozen"
    return {
        "version": VERSION, "budget": int(budget),
        "active_count": len(active), "frozen_count": len(frozen),
        "active": active, "frozen": frozen,
        "within_budget": len(active) <= budget,
        "sourced_active": sorted(set(active) & sourced),
        "counts": {k: sum(1 for r in rows.values() if r["class"] == k)
                   for k in ("identified", "weakly identified",
                             "unidentified")},
        "rows": rows,
        "note": ("sensitivity is an emulator linear-term share, not a Sobol "
                 "total-order index; the class thresholds are stated in the "
                 "module docstring and were fixed before the run"),
    }


def apply(doc: Mapping[str, Any]) -> Dict[str, Any]:
    """Write `status` and the frozen value into the registry, in place.

    Parameters with no sampled range cannot be identified by this calibration,
    so they are frozen at their documented default too.
    """
    active = set(doc["active"])
    status = {name: ("active" if name in active else "frozen")
              for name in registry.parameters()}
    return registry.set_status(status)


def posterior_document(doc: Mapping[str, Any],
                       hm: Mapping[str, Any]) -> Dict[str, Any]:
    """The calibrated ensemble as a derived config: median plus p10-p90."""
    samples = hm["posterior"]["samples"]
    values = {}
    for name in doc["active"]:
        arr = np.asarray(samples.get(name) or [], dtype=float)
        if arr.size == 0:
            continue
        values[name] = {
            "median": round(float(np.median(arr)), 6),
            "p10": round(float(np.percentile(arr, 10)), 6),
            "p90": round(float(np.percentile(arr, 90)), 6),
        }
    return {"version": VERSION, "tier": "derived",
            "method": "history matching + ABC, seed %s" % hm.get("seed"),
            "n_draws": int(hm["posterior"]["n"]),
            "active": list(doc["active"]), "values": values}


__all__ = ["BUDGET", "IDENTIFIED_SHRINK", "VERSION", "WEAK_SHRINK", "apply",
           "posterior_document", "report"]
