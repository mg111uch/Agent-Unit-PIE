"""Where the engine's growth comes from (G1 attribution, H26 task A).

G1 fails high: the urban pack reaches 36.1x/44.3x/33.8x at 20/30/50 years
against held-out country bands of 1.22-3.28x, 1.44-5.29x and 2.36-13.77x.
This module attributes that gap to mechanisms, not to a tuning knob:

* counterfactuals zero each H22 mechanism, so the multiple lost is that
  mechanism's contribution at each horizon;
* a factor-potential scan records, every year, `supply / need` for all eight
  constraints and which one binds. A potential that is a constant fraction of
  output cannot constrain growth, and the ratio shows which ones those are;
* the capital elasticity is measured by doubling the initial capital stock and
  re-running: an elasticity near 1 means constant returns to the reproducible
  factor (an AK loop), near 0 means capital does not bind at all.

Nothing here changes a default; it is a report. A behaviour change needs the
design decision recorded in the gap ledger.

    from modules.simulators.popula_dyn.ext.analysis import growth_sources
    doc = growth_sources.attribute()
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import packs
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel

VERSION = "h26-v1"
HORIZONS = (20, 30, 50)
#: held-out country bands from the last G1 run (data/reports/gates.json)
BANDS = {20: (1.221, 3.284), 30: (1.439, 5.290), 50: (2.357, 13.770)}
MECHANISMS = ("learning_by_doing", "catch_up", "human_capital")
SCAN_YEARS = (0, 1, 5, 10, 20, 30, 50)


def _cfg(horizon: int, *, mechanisms: Any = None,
         capital_scale: float = 1.0) -> tuple:
    cfg, params = packs.build("urban")
    cfg = copy.deepcopy(cfg)
    cfg.update(horizon_years=int(horizon), record_every_years=int(horizon),
               scenarios=1)
    if mechanisms is not None:
        cfg["productivity"] = {**dict(cfg.get("productivity") or {}),
                               "mechanisms": list(mechanisms)}
    if capital_scale != 1.0:
        cap = dict(cfg["constraints"]["capital"])
        cap["stock"] = float(cap["stock"]) * float(capital_scale)
        cfg["constraints"]["capital"] = cap
    return cfg, params


def _multiple(horizon: int, **kw: Any) -> Dict[str, Any]:
    cfg, params = _cfg(horizon, **kw)
    out = AggregateModel(cfg, params).run()
    return {"multiple": round(float(out["final_multiple"][0]), 4),
            "tfp": round(float(out["tfp_trajectory"][0][-1]), 4),
            "implausible": bool(out["implausible_growth"][0])}


def _potentials() -> Dict[str, Any]:
    """Per-year `supply / need` and the binding constraint."""
    cfg, params = _cfg(50)
    cfg.update(record_every_years=1)
    model = AggregateModel(cfg, params)
    log: List[np.ndarray] = []
    original = model._binder

    def spy(supply, output):
        log.append(np.nan_to_num(model._potentials(supply)[:, 0]))
        return original(supply, output)

    model._binder = spy
    out = model.run()
    names = model.names
    multiple = out["multiple_trajectory"][0]
    scan = {}
    for year in SCAN_YEARS:
        if year >= len(log):
            continue
        row = {name: round(float(log[year][i]), 1)
               for i, name in enumerate(names)}
        scan[str(year)] = {"potential": row,
                           "output": round(float(194.39 * multiple[year]), 2),
                           "binder": names[int(out["binder_sequence"][0][year])],
                           "potential_over_output": {
                               name: round(float(log[year][i])
                                           / max(194.39 * multiple[year], 1e-9), 3)
                               for i, name in enumerate(names)}}
    counts: Dict[str, int] = {}
    for idx in out["binder_sequence"][0]:
        counts[names[int(idx)]] = counts.get(names[int(idx)], 0) + 1
    total = sum(counts.values()) or 1
    return {"scan": scan,
            "binder_share": {k: round(v / total, 4)
                             for k, v in sorted(counts.items())},
            "note": ("a potential that stays a constant fraction of output "
                     "cannot constrain growth; the binder only says which "
                     "factor is cheapest, not which one limits the level")}


def sigma_sweep(values: Sequence[float] = (0.01, 0.05, 0.1, 0.2, 0.3, 0.5)
                ) -> Dict[str, float]:
    """50-year multiple as substitution moves; a knife-edge is the finding."""
    out: Dict[str, float] = {}
    for sigma in values:
        cfg, params = packs.build("urban")
        cfg = copy.deepcopy(cfg)
        cfg["params"] = {**dict(cfg.get("params") or {}),
                         "substitution_sigma": float(sigma)}
        cfg.update(horizon_years=50, record_every_years=50, scenarios=1)
        run = AggregateModel(cfg, params).run()
        out[str(sigma)] = round(float(run["final_multiple"][0]), 4)
    return out


def attribute() -> Dict[str, Any]:
    baseline = {h: _multiple(h) for h in HORIZONS}
    core = {h: _multiple(h, mechanisms=[]) for h in HORIZONS}
    only = {}
    for name in MECHANISMS:
        rest = [m for m in MECHANISMS if m != name]
        only[f"without_{name}"] = {h: _multiple(h, mechanisms=rest)
                                   for h in HORIZONS}
    doubled = {h: _multiple(h, capital_scale=2.0) for h in HORIZONS}
    elasticity = {}
    for h in HORIZONS:
        a = baseline[h]["multiple"]
        b = doubled[h]["multiple"]
        elasticity[str(h)] = round(float(np.log(b / a) / np.log(2.0)), 4)
    bands = {str(h): {"p10": BANDS[h][0], "p90": BANDS[h][1],
                      "inside": bool(BANDS[h][0] <= baseline[h]["multiple"]
                                     <= BANDS[h][1]),
                      "core_inside": bool(BANDS[h][0]
                                          <= core[h]["multiple"] <= BANDS[h][1])}
             for h in HORIZONS}
    cfg, _ = packs.build("urban")
    return {
        "version": VERSION, "label": "MECHANISTIC_SCENARIO",
        "base": "urban pack, sourced defaults, one scenario",
        "baseline": {str(h): baseline[h] for h in HORIZONS},
        "core_without_tfp_mechanisms": {str(h): core[h] for h in HORIZONS},
        "mechanism_counterfactuals": {
            name: {str(h): row[h] for h in HORIZONS}
            for name, row in only.items()},
        "capital_elasticity": elasticity,
        "capital_elasticity_note": ("dln(multiple)/dln(initial capital); "
                                    "near 1 is constant returns to the "
                                    "reproducible factor, near 0 means capital "
                                    "never binds"),
        "bands": bands,
        "growth_controls": {
            "energy_build_rate": cfg["params"].get("energy_build_rate"),
            "energy_capacity_margin": cfg["params"].get(
                "energy_capacity_margin"),
            "energy_intensity_decline": cfg["params"].get(
                "energy_intensity_decline"),
            "substitution_sigma": cfg["params"].get("substitution_sigma"),
            "capital_reinvest_rate": cfg["params"].get(
                "capital_reinvest_rate"),
            "note": ("the energy demand rule sets demand = output x intensity, "
                     "so energy capacity is a constant fraction of output and "
                     "the capacity build cap, not a factor endowment, sets the "
                     "growth rate"),
        },
        "sigma_sweep": sigma_sweep(),
        "potentials": _potentials(),
    }


__all__ = ["BANDS", "HORIZONS", "MECHANISMS", "SCAN_YEARS", "VERSION",
           "attribute", "sigma_sweep"]
