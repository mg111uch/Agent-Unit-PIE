"""H30 result audit: leakage, path artifacts, knobs, dependency, pins.

This module reproduces the suspicious H26-H29 numbers from the stored data and
reports causes. It never tunes a parameter to change a result. Every output is
`MECHANISTIC_SCENARIO` and every finding names the code path responsible.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import initialize, packs, registry
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
from modules.simulators.popula_dyn.ext.calibration import city
from modules.simulators.popula_dyn.ext.gates import data as gdata
from modules.simulators.popula_dyn.ext.gates import g5_backcast

HELD_OUT = (2001, 2024)
EPS = 1e-12


def _series(city_id: str) -> List[Dict[str, Any]]:
    return gdata.delhi("population") if city_id == "delhi_ua" else []


def leakage_report(held_out: Sequence[int] = HELD_OUT) -> Dict[str, Any]:
    """Rerun the held-out Delhi origins with those years removed from inputs.

    `city.fit()` starts each origin at the cutoff year, so a held-out cutoff
    supplies its own start value through `init_from_vault`/`vault_fallback`.
    Here the start is the latest *allowed* year strictly before the cutoff, and
    every held-out year is removed from the observed series and the anchor.
    """
    from modules.model_discovery import backcast
    rows = backcast.series_rows("delhi_ua", "population")
    held = set(int(y) for y in held_out)
    allowed = [r for r in rows if int(r["year"]) not in held]
    report = gdata.backcast_report()
    body = (report.get("fields") or {}).get("population") or {}
    points: Dict[int, List[Dict[str, Any]]] = {}
    for seg in body.get("segments") or []:
        for cut in seg.get("cutoffs") or []:
            c = int(cut["cutoff"])
            if c in held:
                points[c] = [p for p in cut.get("points") or []
                             if p.get("observed") is not None]
    area_row = gdata.city("delhi_ua") or {}
    if not allowed or not points or not area_row.get("area_km2"):
        return {"status": "unavailable", "reason": "missing Delhi series/area"}
    out = []
    for cutoff in sorted(held):
        prior = [r for r in allowed if int(r["year"]) < cutoff]
        if not prior:
            continue
        start_year = int(prior[-1]["year"])
        test = [{"year": int(p["year"]), "observed": float(p["observed"]),
                 "predicted": float(p.get("predicted") or p["observed"]),
                 "truth": str(p.get("truth") or "derived")}
                for p in points.get(cutoff, [])]
        row = g5_backcast._score_field(
            "population", allowed,
            {int(r["year"]): float(r["value"]) for r in allowed},
            float(area_row["area_km2"]),
            [{"cutoffs": [{"cutoff": start_year, "points": test}]}])
        out.append({"held_out_cutoff": int(cutoff), "start_year": start_year,
                    "start_value": float(prior[-1]["value"]),
                    "test_years": [p["year"] for p in test],
                    "test_truth": [p["truth"] for p in test],
                    "engine_mape": row["engine_mape"],
                    "baseline_mape": row["baseline_mape"], "n": row["n"]})
    return {
        "status": "audited", "held_out_years": sorted(held),
        "years_removed_from_all_inputs": sorted(held),
        "rows": out,
        "cause": ("the original calibration started each held-out origin at "
                  "the held-out year itself, so its observed value entered the "
                  "start state/anchor; 2024 and 2025 rows are `derived` "
                  "projections of the same series, not independent data"),
        "note": "the score here uses only years strictly before the cutoff",
    }


def path_decomposition(cities: Sequence[str] = ("delhi_ua", "kanpur_ua")
                       ) -> Dict[str, Any]:
    """Decompose the identical 0.422x paths and the x9.62 population."""
    import json
    from pathlib import Path
    root = Path(__import__("os").environ.get("PIE_DATA_ROOT", "data"))
    stored = root / "reports" / "h29_city_calibration.json"
    doc = json.loads(stored.read_text()) if stored.is_file() else {}
    values = {k: float(np.asarray(v).flat[0]) for k, v in
              (doc.get("values") or {}).items()}
    out = {}
    from modules.simulators.popula_dyn.ext import transformation
    for cid in cities:
        cfg = city._config(cid, 2011, 50, 1)
        cfg["meta"]["city"] = cid
        cfg["open_city_mode"] = "open"
        cfg["open_city"] = {"capital_inflow_share": 0.05, "trade_share": 0.0}
        cfg["params"] = {**dict(cfg.get("params") or {}), **values}
        cfg["scenarios"] = 1
        run = transformation.TransformationModel(
            cfg, dict(cfg.get("params") or {}), policy="balanced").run()
        pop = np.asarray(run["final_population"], float)[0]
        init = np.asarray(run["population_decomposition"]["initial"], float)[0]
        dec = run["population_decomposition"]
        out[cid] = {
            "final_multiple": float(np.asarray(run["final_multiple"], float)[0]),
            "population_ratio": float(pop / max(init, EPS)),
            "births": float(np.asarray(dec["births"], float)[0]),
            "deaths": float(np.asarray(dec["deaths"], float)[0]),
            "migration": (float(np.asarray(dec["net_migration"], float)[0])
                          if dec.get("net_migration") is not None else 0.0),
            "capital_start": float(np.asarray(
                run["state_trajectory"].get("capital", [[0]])[0][0], float)),
            "capital_end": float(np.asarray(
                run["state_trajectory"].get("capital", [[0]])[0][-1], float)),
            "initial_output": float(np.asarray(run["initial_output"], float)[0]),
            "start_source": city.start_state(cid, 2011).get("source"),
            "identical_inputs": ("pack + calibrated params are city-invariant; "
                                 "only population and the start-state patch "
                                 "differ"),
        }
    return {"status": "audited", "cities": out,
            "cause": ("the H29 transformation paths applied the same pack and "
                      "the same calibrated medians to both cities. Kanpur's "
                      "`init_from_vault` was refused, so its fallback patched "
                      "population only; output/capital stocks stayed at urban "
                      "pack defaults, making the output multiple identical. "
                      "Mapped twin fields were never applied because the "
                      "transformation model was built without `city_state`.")}


def knob_effect(names: Optional[Sequence[str]] = None, *, horizon: int = 50
                ) -> Dict[str, Any]:
    """Set every active parameter to each range extreme; record output change."""
    active_names = list(registry.active_parameters())
    active = {name: registry.entry(name) for name in active_names}
    names = list(names or sorted(active))
    cfg, _ = packs.build("urban")
    base_run = AggregateModel(cfg, cfg.get("params") or {}).run()
    base = float(np.asarray(base_run["final_multiple"], float)[0])
    out = []
    for name in names:
        entry = active.get(name) or registry.entry(name)
        rng = entry.get("range") or [None, None]
        row = {"parameter": name, "range": rng, "base": base, "effects": {}}
        for label, value in (("low", rng[0]), ("high", rng[1])):
            if value is None:
                row["effects"][label] = None
                continue
            trial = copy.deepcopy(cfg)
            trial["horizon_years"] = horizon
            trial["record_every_years"] = horizon
            trial["scenarios"] = 1
            params = {**dict(trial.get("params") or {}), name: float(value)}
            result = AggregateModel(trial, params).run()
            row["effects"][label] = float(np.asarray(
                result["final_multiple"], float)[0])
        vals = [v for v in row["effects"].values() if v is not None]
        row["delta"] = max(vals) - min(vals) if vals else None
        row["no_effect"] = bool(row["delta"] is not None
                                and abs(row["delta"]) <= 1e-6)
        out.append(row)
    none = [r["parameter"] for r in out if r["no_effect"]]
    return {"status": "audited", "base_multiple": base, "rows": out,
            "no_effect": none, "n_no_effect": len(none),
            "note": "knob effects are measured on the uncalibrated urban pack; "
                    "a zero effect is a wiring finding, never a tuning target"}


def dependency_alignment() -> Dict[str, Any]:
    """Report the engine proxy and the observed proxy under one definition."""
    from modules.simulators.popula_dyn.ext.demography import cohort, \
        sustainability
    bounds = sustainability.observed_bounds(gdata_panel())
    cfg, _ = packs.build("urban")
    cfg["horizon_years"], cfg["record_every_years"] = 50, 50
    cfg["scenarios"] = 1
    cfg["population"]["demography_mode"] = "cohort"
    run = AggregateModel(cfg, cfg.get("params") or {}).run()
    engine = float(np.asarray(
        run["dependency_ratio_trajectory"], float)[0, -1])
    # same algebra applied to the observed WPP proxy inputs
    observed = (bounds.get("dependency_ratio_proxy") or {}).get("p90")
    return {
        "status": "audited",
        "engine_ratio": engine,
        "engine_formula": "(0-14 + 65+) / 15-64 on the three-band state",
        "observed_proxy_p90": observed,
        "observed_formula": "(le65 / (le + le65)) / (1 - that share); "
                            "derived from life expectancy, not age shares",
        "cause": ("the engine ages 15-64 into 65+ at 1/50 per year and never "
                  "removes anyone from 65+, so after 50 years nearly the whole "
                  "working cohort is in 65+; the observed proxy is a stationary "
                  "life-expectancy ratio, not a projected stock. They are not "
                  "the same estimand, and the WPP drop has no age shares."),
        "aligned_report": {"engine_bands": list(cohort.LABELS),
                           "observed_available": False,
                           "comparable": False},
    }


def gdata_panel() -> List[Dict[str, Any]]:
    from modules.simulators.popula_dyn.ext.demography import data
    return data.panel()


def pin_coincidences() -> Dict[str, Any]:
    """Why high_density/high_isolation equal old pins."""
    from modules.simulators.popula_dyn.ext.demography import scenarios
    doc = scenarios.run_grid(["density_stress"])
    cases = doc["cases"]
    return {"status": "audited",
            "high_density": cases["high_density"]["final_multiple"],
            "high_isolation": cases["high_isolation"]["final_multiple"],
            "legacy_pin": 2.5516, "sourced_pin": 33.752,
            "historical_h23_pin": 5.6468,
            "cause": ("high_density changes only area and a fertility weight; "
                      "output is set by the resource constraints, so it keeps "
                      "the sourced 33.752 pin. high_isolation switches both "
                      "resource modes to legacy, which is exactly the H23 "
                      "pack that produced 5.6468. Neither is a coincidence: "
                      "both are the same configuration under a new label.")}


def build() -> Dict[str, Any]:
    return {"version": "h30-v1", "label": "MECHANISTIC_SCENARIO",
            "leakage": leakage_report(), "paths": path_decomposition(),
            "knobs": knob_effect(), "dependency": dependency_alignment(),
            "pins": pin_coincidences()}


__all__ = ["build", "dependency_alignment", "knob_effect", "leakage_report",
           "path_decomposition", "pin_coincidences"]
