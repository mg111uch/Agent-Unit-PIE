"""Delhi vs Kanpur start-variable attribution (H14 task 8, H17 task 8).

The transformation model now consumes a mapped start state: population, capital
composition multipliers and a small parameter overlay (see
`params/start_state_map.json`). This module verifies the mapping by
counterfactuals:

- a population + config-patch swap must reproduce the other city's run;
- a config-patch-only swap must move the run (field_swap_maxdiff > 0) for mapped
  fields;
- each mapped start variable is swapped separately to give its contribution.

Rows the vault marks `imputed`, `placeholder` or `missing` are listed, never
used. All results stay `MECHANISTIC_SCENARIO`.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import packs, start_state, transformation
from modules.simulators.popula_dyn.ext.analysis import transformation_report

CITIES = ("delhi", "kanpur")
FIELDS = ("population", "industrial_units", "road_km",
          "municipal_budget_cr")
MODEL_KEYS = ("population", "scale", "config_patch")


def _state_run(config: Mapping[str, Any], state: Mapping[str, Any],
               horizon: int) -> Dict[str, np.ndarray]:
    cfg = dict(config)
    cfg["horizon_years"] = int(horizon)
    cfg["record_every_years"] = 1
    model = transformation.TransformationModel(cfg, policy="balanced",
                                               city_state=state)
    result = model.run()
    multiple = np.asarray(result["multiple_trajectory"], dtype=float)[0]
    population = np.asarray(result["population_trajectory"], dtype=float)[0]
    adoption = np.asarray(result["adoption_trajectory"], dtype=float)[0]
    unemployment = np.asarray(result["unemployment_rate_trajectory"],
                              dtype=float)[0]
    stranded = np.asarray(result["stranded_assets_trajectory"], dtype=float)[0]
    area = float((cfg.get("population") or {}).get("area_km2", 1.0))
    dims = transformation_report.welfare_dimensions(
        multiple, unemployment, adoption, population / max(area, 1e-12),
        stranded)
    out = {"multiple": multiple, "population": population,
           "adoption": adoption, "unemployment_rate": unemployment,
           "stranded_assets": stranded}
    out.update({f"welfare.{k}": np.asarray(v, dtype=float)
                for k, v in dims.items()})
    return out


def _report_run(city: str, config: Mapping[str, Any],
                horizon: int) -> Dict[str, np.ndarray]:
    return _state_run(config, transformation.city_start_state(city, config),
                      horizon)


def _maxdiff(a: Mapping[str, Any], b: Mapping[str, Any],
             keys: Sequence[str] = ()) -> float:
    chosen = list(keys) or [k for k in a if k not in ("population",
                                                      "stranded_assets")]
    return round(float(max(np.max(np.abs(np.asarray(a[k], dtype=float)
                                         - np.asarray(b[k], dtype=float)))
                           for k in chosen)), 6)


def _with_patch(state: Mapping[str, Any], path: str,
                variable: Mapping[str, Any]) -> Dict[str, Any]:
    out = dict(state)
    out["config_patch"] = start_state.merge_config(
        state.get("config_patch") or {},
        start_state.patch_config({}, {path: variable}))
    return out


def _field_truth(city: str, root: Optional[str]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    city_id = city if city.startswith("city_") else f"city_{city}"
    try:
        from modules.data_vault import api
    except Exception:
        return {name: {"value": None, "truth": "missing",
                       "used_by_model": False} for name in FIELDS}
    for name in FIELDS:
        try:
            row = api.get(city_id, name, root=root) or {}
        except Exception:
            row = {}
        prov = row.get("provenance") or {}
        out[name] = {"value": row.get("value"),
                     "truth": prov.get("truth", "missing"),
                     "source": prov.get("source"),
                     "used_by_model": False}
    return out


def analyse(*, cities: Sequence[str] = CITIES, horizon: int = 50,
            config: Optional[Mapping[str, Any]] = None,
            root: Optional[str] = None) -> Dict[str, Any]:
    cfg = dict(config) if config is not None else packs.build("urban")[0]
    states = {c: transformation.city_start_state(c, cfg, root=root)
              for c in cities}
    runs = {c: _report_run(c, cfg, horizon) for c in cities}
    left, right = cities[0], cities[1]

    differing = sorted(k for k in MODEL_KEYS
                       if states[left].get(k) != states[right].get(k))
    only_population = set(differing) <= {"population", "scale"}

    swapped = dict(states[right])
    swapped.update({k: states[left][k] for k in MODEL_KEYS})
    population_swap = _maxdiff(_state_run(cfg, swapped, horizon), runs[left])

    inert = dict(states[right])
    inert["config_patch"] = states[left].get("config_patch") or {}
    field_swap = _maxdiff(_state_run(cfg, inert, horizon), runs[right])

    attribution: Dict[str, float] = {}
    left_mapped = states[left].get("mapped") or {}
    for path in sorted(left_mapped):
        if path == "population":
            continue
        trial = _with_patch(states[right], path, left_mapped[path])
        attribution[path] = _maxdiff(_state_run(cfg, trial, horizon),
                                     runs[right])

    fields = {c: _field_truth(c, root) for c in cities}
    for city in cities:
        outcome = states[city].get("outcome") or {}
        for name, row in fields[city].items():
            row["used_by_model"] = outcome.get(name) == "applied"
    ratio = float(states[left]["population"]) / max(
        float(states[right]["population"]), 1e-12)
    return {
        "cities": list(cities), "horizon_years": int(horizon),
        "start_states": {c: {"population": states[c].get("population"),
                             "population_truth": states[c].get("population_truth"),
                             "population_source": states[c].get("population_source"),
                             "scale": states[c].get("scale"),
                             "mapped_variables":
                                 sorted(states[c].get("mapped") or {}),
                             "config_patch": states[c].get("config_patch")}
                         for c in cities},
        "differing_start_inputs": differing,
        "fields_equal": states[left].get("fields") == states[right].get("fields"),
        "difference": {
            "population_ratio": round(ratio, 4),
            "scale_ratio": round(float(states[left]["scale"])
                                 / max(float(states[right]["scale"]), 1e-12), 4),
            "final_multiple_ratio": round(
                float(runs[left]["multiple"][-1])
                / max(float(runs[right]["multiple"][-1]), 1e-12), 4),
            "trajectory_maxdiff": _maxdiff(runs[left], runs[right]),
        },
        "population_only_scale": only_population,
        "counterfactual": {
            "population_swap_maxdiff": population_swap,
            "field_swap_maxdiff": field_swap,
        },
        "start_variable_attribution": {
            "maxdiff": dict(sorted(attribution.items(),
                                   key=lambda kv: -kv[1])),
            "causes": [k for k, v in attribution.items() if v > 1e-6],
        },
        "fields": fields,
        "observed_fields": {c: [k for k, v in fields[c].items()
                                if v["truth"] == "observed"] for c in cities},
        "missing_fields": {c: [k for k, v in fields[c].items()
                               if v["truth"] in (None, "missing")]
                           for c in cities},
        "attribution": {
            "population_and_scale": 1.0 if only_population else 0.0,
            "vault_start_structure": 1.0 if field_swap > 1e-9 else 0.0,
            "note": ("mapped vault start variables change the run; the table "
                     "lists each variable's contribution") if field_swap > 1e-9
                    else ("no mapped start variable changed the run; inspect "
                          "rejected rows and the start-state map"),
        },
        "label": transformation_report.claim_adapter.MECHANISTIC_SCENARIO,
    }


def render(report: Mapping[str, Any]) -> str:
    d = report["difference"]
    cf = report["counterfactual"]
    lines = [f"START ATTRIBUTION — {', '.join(report['cities'])}",
             f"differing start inputs: {report['differing_start_inputs']}",
             f"population_only_scale: {report['population_only_scale']}",
             f"population ratio {d['population_ratio']:.2f}, scale ratio "
             f"{d['scale_ratio']:.2f}, final-multiple ratio "
             f"{d['final_multiple_ratio']:.2f}, trajectory maxdiff "
             f"{d['trajectory_maxdiff']:.2f}",
             f"counterfactual: population swap maxdiff "
             f"{cf['population_swap_maxdiff']:.6f}; field swap maxdiff "
             f"{cf['field_swap_maxdiff']:.6f}",
             "attribution by start variable:"]
    for path, value in (report["start_variable_attribution"]["maxdiff"] or
                        {}).items():
        lines.append(f"  {path:<44}{value:.6f}")
    for city in report["cities"]:
        lines.append(f"{city}: observed fields {report['observed_fields'][city]}; "
                     f"missing {report['missing_fields'][city] or 'none'}")
    lines += ["", report["attribution"]["note"]]
    return "\n".join(lines)


__all__ = ["CITIES", "FIELDS", "MODEL_KEYS", "analyse", "render"]
