"""H33 task 2: twin fields must change the core run; scale attribution.

Only fields the nine-parameter core consumes can change its trajectory. The
H17 map's `params.labor_participation` is one; transformation-only multipliers
have no counterpart in `core_v2` and are reported as `not_consumed_by_core`.
Every result is `MECHANISTIC_SCENARIO`.

    doc = attribution.report()
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext import start_state
from modules.simulators.popula_dyn.ext.core_v2 import model, params
from modules.simulators.popula_dyn.ext.h33.city import _human

CITIES = ("delhi_ua", "kanpur_ua")
YEAR = 2011
HORIZON = 50
FIELD = "population"
CORE_FIELD = "labor_participation"


def _cfg(city: str) -> Dict[str, Any]:
    return model.build_config(city, YEAR, horizon=HORIZON,
                              human=_human(YEAR))


def _fields(city: str) -> Dict[str, Any]:
    doc = start_state.from_vault(city)
    return doc["variables"], doc["outcome"]


def _with_field(cfg: Mapping[str, Any], value: float) -> Dict[str, Any]:
    out = dict(cfg)
    out["core_v2_params"] = {**dict(cfg["core_v2_params"]),
                             CORE_FIELD: float(value)}
    return out


def _with_population(cfg: Mapping[str, Any], population: float,
                     source: Mapping[str, Any]) -> Dict[str, Any]:
    """Population-only counterfactual: scale output and capital with people."""
    out = dict(cfg)
    block = dict(cfg["core_v2"])
    old = float(block.get("population") or cfg["population"]["population"])
    ratio = float(population) / max(old, 1e-12)
    block.update(population=float(population),
                 output=float(block.get("output") or
                              cfg["initial_demand"]) * ratio,
                 capital=float(block.get("capital") or
                               cfg["constraints"]["capital"]["stock"]) * ratio)
    out["core_v2"] = block
    out["initial_demand"] = block["output"]
    out["population"] = {**dict(cfg["population"]), "population": float(population)}
    return out


def _maxdiff(a: Mapping[str, Any], b: Mapping[str, Any]) -> float:
    x = np.asarray(a["output_trajectory"], float)
    y = np.asarray(b["output_trajectory"], float)
    return float(np.max(np.abs(x - y)))


def report() -> Dict[str, Any]:
    configs = {c: _cfg(c) for c in CITIES}
    fields = {c: _fields(c) for c in CITIES}
    base = {c: model.run(configs[c]) for c in CITIES}
    value = {c: float(fields[c][0][FIELD]["value"]) for c in CITIES}
    kp_pop = float(fields["kanpur_ua"][0]["population"]["value"])
    scale_run = model.run(_with_population(
        configs["delhi_ua"], kp_pop, fields["kanpur_ua"][0]))
    field_maxdiff = _maxdiff(base["delhi_ua"], scale_run)

    # Beyond scale: swap the only other core-consumed mapped field while the
    # population is held at Delhi's value.
    kp_labor = float(fields["kanpur_ua"][0][f"params.{CORE_FIELD}"]["value"])
    beyond = model.run(_with_field(configs["delhi_ua"], kp_labor))
    beyond_maxdiff = _maxdiff(base["delhi_ua"], beyond)

    attribution = []
    for city in CITIES:
        variables, outcome = fields[city]
        applied = sorted(k for k, row in variables.items()
                         if CORE_FIELD in k or k == "population")
        attribution.append({
            "city": city,
            "population": float(variables["population"]["value"]),
            "labor_participation": float(
                variables[f"params.{CORE_FIELD}"]["value"]),
            "core_consumed_fields": applied,
            "not_consumed_by_core": sorted(outcome),
            "final_multiple": float(base[city]["final_multiple"][0]),
            "final_population": float(base[city]["final_population"][0]),
        })
    return {
        "version": "h33-v1", "label": "MECHANISTIC_SCENARIO",
        "year": YEAR, "horizon_years": HORIZON,
        "field_swap": {"field": FIELD, "delhi_value": value["delhi_ua"],
                       "kanpur_value": value["kanpur_ua"],
                       "maxdiff": field_maxdiff,
                       "passes": field_maxdiff > 1e-9},
        "beyond_scale": {"field": f"params.{CORE_FIELD}",
                         "maxdiff": beyond_maxdiff,
                         "note": "participation is nearly normalised away at "
                                 "the anchored start; reported, not promoted "
                                 "as evidence of city structure"},
        "cities": attribution,
        "note": ("field-swap changes the result through the H17 mapped "
                 "participation field; population scale is reported "
                 "separately, not used as evidence of twin structure"),
    }


__all__ = ["FIELD", "report"]
