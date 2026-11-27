"""Ensemble gates, the regenerated headline and required-vs-observed (H26 5-7).

Gates are scored **once** on the posterior ensemble. Two numbers are reported:

* the stamp of the ensemble-median draw, and
* the share of draws that pass each gate.

Nothing is iterated to make a gate pass. When the engine cannot reach a target
within tolerance the row stays `fail` and the target appears in
`structural_misfit`.

The headline compares three configurations side by side, each with its baseline
id and the gate stamp: widened prior, hybrid sourced, calibrated ensemble.

    from modules.simulators.popula_dyn.ext.calibration import ensemble
    doc = ensemble.run(hm, identifiability_doc, stamp)
"""
from __future__ import annotations

import contextlib
from typing import Any, Dict, Iterator, Mapping, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import (gates, packs, registry,
                                               scenarios)
from modules.simulators.popula_dyn.ext.analysis import (
    range_policy, required_vs_observed as rvo, sourcing)

VERSION = "h26-v1"
DRAWS = 3
HEADLINE_N = 128


@contextlib.contextmanager
def patched(params: Mapping[str, Any]) -> Iterator[None]:
    """Apply a draw to every `packs.build` call inside the block."""
    original = packs.build

    def build(name: str = "urban", adoption: Any = 0.0, *,
              defaults: str = "sourced"):
        cfg, over = original(name, adoption, defaults=defaults)
        if defaults != "legacy":
            cfg["params"] = {**dict(cfg.get("params") or {}), **dict(params)}
        return cfg, over

    packs.build = build  # type: ignore[assignment]
    try:
        yield
    finally:
        packs.build = original  # type: ignore[assignment]


def _draw(hm: Mapping[str, Any], index: int) -> Dict[str, float]:
    return {name: float(values[index])
            for name, values in hm["posterior"]["samples"].items()}


def _median(hm: Mapping[str, Any]) -> Dict[str, float]:
    return {name: float(np.median(values))
            for name, values in hm["posterior"]["samples"].items()}


def gate_ensemble(hm: Mapping[str, Any], *, draws: int = DRAWS,
                  seed: int = 5) -> Dict[str, Any]:
    basis = list(hm["posterior"].get("basis") or [])
    total = hm["posterior"]["n"]
    if not total:
        return {"version": VERSION, "status": "empty posterior",
                "median_draw_stamp": None, "median_rows": [],
                "draws": [], "pass_share": {}, "unavailable_share": {}}
    simulated = [i for i, b in enumerate(basis) if b == "simulated"]
    pool = simulated or list(range(total))
    rng = np.random.default_rng(seed)
    chosen = sorted(int(i) for i in rng.choice(
        pool, size=min(draws, len(pool)), replace=False))
    runs, tally = [], {}
    for index in chosen:
        with patched(_draw(hm, index)):
            report = gates.run_all()
        runs.append({"draw": index, "basis": basis[index] if index < len(basis)
                     else "unknown", "stamp": report["stamp"]})
        for row in report["rows"]:
            tally.setdefault(row["name"], []).append(row["status"])
    median_stamp = None
    with patched(_median(hm)):
        median_report = gates.run_all()
    median_stamp = median_report["stamp"]
    return {
        "version": VERSION, "draws": runs,
        "median_draw_stamp": median_stamp,
        "median_rows": [{k: r.get(k) for k in
                         ("name", "status", "metric", "detail")}
                        for r in median_report["rows"]],
        "pass_share": {name: round(float(np.mean(
            [s == "pass" for s in values])), 4)
            for name, values in sorted(tally.items())},
        "unavailable_share": {name: round(float(np.mean(
            [s == "unavailable" for s in values])), 4)
            for name, values in sorted(tally.items())},
    }


def _shares(results: Mapping[str, Any], label: str) -> Dict[str, Any]:
    return {
        "label": label, "n": int(results["n"]),
        "reach_100x": round(float(np.mean(results["reach_100x"])), 4),
        "reach_1000x": round(float(np.mean(results["reach_1000x"])), 4),
        "dual_pass_100x": round(float(np.mean(results["dual_pass_100x"])), 4),
        "dual_pass_1000x": round(float(np.mean(results["dual_pass_1000x"])),
                                 4),
        "median_multiple": round(float(np.median(results["final_multiple"])),
                                 4),
        "implausible_growth": round(float(np.mean(
            results["implausible_growth"])), 4),
    }


def calibrated_config(ident: Mapping[str, Any],
                      posterior: Mapping[str, Any]) -> Dict[str, Any]:
    values = posterior.get("values") or {}
    cfg, params = packs.build("urban")
    cfg = dict(cfg)
    cfg["params"] = {**dict(cfg.get("params") or {}),
                     **{n: v["median"] for n, v in values.items()}}
    cfg["ranges"] = {n: [v["p10"], v["p90"]] for n, v in values.items()}
    return cfg


def headline(ident: Mapping[str, Any], posterior: Mapping[str, Any], *,
             stamp: Mapping[str, Any], n: int = HEADLINE_N,
             seed: int = 13) -> Dict[str, Any]:
    cfg, params = packs.build("urban")
    from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
    single = {**dict(cfg), "scenarios": 1, "horizon_years": 50,
              "record_every_years": 50}
    base_run = AggregateModel(single, params).run()
    baseline = _shares({
        "n": 1,
        "reach_100x": base_run["reach_100x"],
        "reach_1000x": base_run["reach_1000x"],
        "dual_pass_100x": base_run["dual_pass_100x"],
        "dual_pass_1000x": base_run["dual_pass_1000x"],
        "final_multiple": base_run["final_multiple"],
        "implausible_growth": base_run["implausible_growth"],
    }, "current baseline (sourced_h25)")
    widened = range_policy.attainability(cfg, n=n, seed=seed)
    hybrid = sourcing.attainability(cfg, registry.source_ranges(), n=n,
                                    seed=seed)
    calibrated_cfg = calibrated_config(ident, posterior)
    calibrated = _shares(
        scenarios.run_sweep(calibrated_cfg, n=n, method="sobol", seed=seed),
        "calibrated ensemble (posterior p10-p90)")
    return {
        "version": VERSION, "gate_stamp": dict(stamp),
        "baseline_id": "sourced_h25",
        "configurations": {
            "baseline": baseline,
            "widened_prior": widened["widened"],
            "hybrid_sourced": hybrid["hybrid"],
            "calibrated_ensemble": calibrated,
        },
        "supersedes": ["H18 headline", "H22 required-vs-observed headline",
                       "H23 resources headline", "H25 shock headline"],
        "note": ("every row carries the gate stamp; the calibrated row is a "
                 "posterior p10-p90 band, not a single tuned point"),
    }


def required_vs_observed(ident: Mapping[str, Any], posterior: Mapping[str, Any],
                         stamp: Mapping[str, Any]) -> Dict[str, Any]:
    values = posterior.get("values") or {}
    observed = rvo.observed_frontier()
    if "wage_share" in values:
        observed["alpha_median"] = round(
            1.0 - float(values["wage_share"]["median"]), 4)
    learning = values.get("energy_learning_rate", {}).get("median")
    rows = [rvo.requirement(t, observed, learning)
            for t in rvo.TARGETS.values()]
    return {"version": VERSION, "label": "MECHANISTIC_SCENARIO",
            "gate_stamp": dict(stamp), "observed": observed,
            "requirements": rows, "active_parameters": list(ident["active"]),
            "note": ("H22 arithmetic re-run with the calibrated ensemble's "
                     "labor share and learning rate")}


__all__ = ["DRAWS", "HEADLINE_N", "VERSION", "calibrated_config",
           "gate_ensemble", "headline", "patched", "required_vs_observed"]
