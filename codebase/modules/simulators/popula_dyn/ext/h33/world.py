"""H33 task 3: focal city + rest-of-world on `core_v2`.

Reuses the H27 world-share and closed-Earth calculators; only the run bundles
are replaced with `core_v2` runs at the H31 posterior median. The unanchored
base is the core_v2 headline (7.265x), never the old 33.752x pack.
`MECHANISTIC_SCENARIO`.

    doc = world.report()
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext import initialize, start_state
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
from modules.simulators.popula_dyn.ext.core_v2 import model as core
from modules.simulators.popula_dyn.ext.earth import (coupling,
                                                     materials_balance,
                                                     world_share)
from modules.simulators.popula_dyn.ext.h33.attribution import _with_field, _cfg
from modules.simulators.popula_dyn.ext.h33.city import _human

CITIES = ("delhi_ua", "kanpur_ua", "model_city")
YEAR = 2011
HORIZON = 50
ROOT = Path(__file__).resolve().parents[6]


def _posterior() -> Dict[str, float]:
    path = ROOT / "data" / "reports" / "h31_core_v2.json"
    doc = json.loads(path.read_text())
    return {k: float(np.median(v)) for k, v in
            doc["posterior"]["samples"].items()}


def _model_city_config(values: Mapping[str, float]) -> Dict[str, Any]:
    start = world_share.model_city_report(YEAR)["variables"]
    cfg = core.build_config("IND", YEAR, horizon=HORIZON,
                            human=_human(YEAR))
    output = float(start["output"]["value"])
    pop = float(start["population"]["value"])
    capital = float(start["capital"]["value"])
    cfg["meta"]["city"] = "model_city"
    cfg["initial_demand"] = output
    cfg["population"]["population"] = pop
    cfg["constraints"]["capital"]["stock"] = capital
    cfg["core_v2"].update(region="model_city", start_year=YEAR,
                          output=output, population=pop, capital=capital,
                          human=_human(YEAR), energy=start["energy"]["value"],
                          source="world_share.model_city_report (derived)",
                          frontier=None)
    cfg["core_v2_params"] = {**cfg["core_v2_params"], **dict(values)}
    return cfg


def _run(cfg: Mapping[str, Any]) -> Dict[str, Any]:
    """Same dispatch path as the H31 pin: config plus the pack's own params."""
    return AggregateModel(cfg, cfg["params"]).run()


def bundles(values: Optional[Mapping[str, float]] = None
            ) -> Dict[str, Dict[str, Any]]:
    values = dict(values or _posterior())
    out: Dict[str, Dict[str, Any]] = {}
    for city in CITIES:
        if city == "model_city":
            cfg = _model_city_config(values)
            start = world_share.model_city_report(YEAR)
        else:
            cfg = _cfg(city)
            field = start_state.from_vault(city)["variables"][
                "params.labor_participation"]["value"]
            cfg = _with_field(cfg, float(field))
            cfg["core_v2_params"] = {**cfg["core_v2_params"], **values}
            start = initialize.init_from_vault(city, YEAR)
        run = _run(cfg)
        out[city] = {"start": start, "cfg": cfg, "params": values,
                     "run": run}
    return out


def base(values: Optional[Mapping[str, float]] = None) -> Dict[str, Any]:
    values = dict(values or _posterior())
    cfg = core.build_config("IND", 1970, horizon=HORIZON,
                            human=_human(1970))
    cfg["core_v2_params"] = {**cfg["core_v2_params"], **values}
    return {"cfg": cfg, "params": values, "run": _run(cfg)}


def report() -> Dict[str, Any]:
    values = _posterior()
    bundles_doc = bundles(values)
    headline = base(values)
    materials = materials_balance.report()
    ws = world_share.report(cities=CITIES, bundles=bundles_doc, base=headline,
                            materials=materials)
    coupling_doc = coupling.report(bundles=bundles_doc, base=headline,
                                   materials=materials)
    return {"version": "h33-v1", "label": "MECHANISTIC_SCENARIO",
            "core": "core_v2", "anchor_year": YEAR,
            "world_share": ws, "coupling": coupling_doc,
            "headline_multiple": float(headline["run"]["final_multiple"][0]),
            "note": "anchored city runs are distinct; the 2011 material stock "
                    "is missing and never zero-filled"}


__all__ = ["CITIES", "base", "bundles", "report"]
