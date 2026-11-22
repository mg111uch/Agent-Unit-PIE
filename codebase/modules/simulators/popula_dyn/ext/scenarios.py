"""Sobol / Latin-hypercube sweeps over the aggregate model (H03).

    config = load_config("params/model_city.json")
    results = run_sweep(config, n=5000, method="sobol", seed=7)
    summary(results)

One vectorized `AggregateModel.run()` handles all scenarios at once; there is
no Python loop over scenarios. Ranges come from the JSON config, so a new
parameter is a data edit. Results are stored through `common.run_store`.
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

import numpy as np
from scipy.stats import qmc

from modules.simulators.popula_dyn.ext import registry
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel

SAMPLERS = ("sobol", "lhs")


def load_config(path: str | Path) -> Dict[str, Any]:
    return json.loads(Path(path).read_text())


def sample(ranges: Mapping[str, Any], n: int, method: str = "sobol",
           seed: int = 0) -> Dict[str, np.ndarray]:
    if method not in SAMPLERS:
        raise ValueError(f"unknown sampler {method!r}; choose {SAMPLERS}")
    keys = sorted(ranges or {})
    if not keys:
        return {}
    lo = np.array([float(ranges[k][0]) for k in keys])
    hi = np.array([float(ranges[k][1]) for k in keys])
    if np.any(hi < lo):
        raise ValueError("range upper bound below lower bound")
    sampler = (qmc.Sobol(d=len(keys), scramble=True, seed=seed)
               if method == "sobol"
               else qmc.LatinHypercube(d=len(keys), seed=seed))
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message=".*Sobol.*")
        unit = sampler.random(int(n))
    return {k: lo[i] + unit[:, i] * (hi[i] - lo[i])
            for i, k in enumerate(keys)}


def run_sweep(config: Mapping[str, Any], n: Optional[int] = None,
              method: Optional[str] = None,
              seed: Optional[int] = None) -> Dict[str, Any]:
    registry.validate_config(config)
    sampling = dict(config.get("sampling") or {})
    n = int(n if n is not None else sampling.get("n", 100))
    method = method or sampling.get("method", "sobol")
    seed = int(seed if seed is not None else sampling.get("seed", 0))
    sampled = sample(config.get("ranges") or {}, n, method, seed)
    base = dict(config.get("params") or {})
    params = {**base, **sampled}
    model = AggregateModel({**dict(config), "scenarios": n}, params)
    results = model.run()
    results.update({
        "seed": seed, "method": method, "params": params,
        "sampled": sampled, "base_params": base,
        "config": {k: v for k, v in config.items() if k != "ranges"},
    })
    return results


def _mask(results, target: int):
    key = f"dual_pass_{int(target)}x"
    return np.asarray(results[key], dtype=bool)


def _envelope(values: np.ndarray, mask: np.ndarray) -> Dict[str, Any]:
    chosen = np.asarray(values)[mask]
    if chosen.size == 0:
        return {"n": 0, "min": None, "median": None, "max": None}
    return {"n": int(chosen.size), "min": float(chosen.min()),
            "median": float(np.median(chosen)), "max": float(chosen.max())}


def summary(results: Mapping[str, Any]) -> Dict[str, Any]:
    n = int(results["n"])
    names = list(results["binder_names"])
    binders = np.asarray(results["binder_sequence"]).ravel()
    counts = np.bincount(binders, minlength=len(names))
    targets = sorted({int(k.split("_")[-1].rstrip("x"))
                      for k in results if k.startswith("reach_")})
    out: Dict[str, Any] = {
        "n": n, "targets": targets,
        "share_sustainable": float(np.mean(results["sustainable"])),
        "share_sustainable_v2": float(np.mean(results["sustainable_v2"]))
        if "sustainable_v2" in results else None,
        "share_population_driven": float(np.mean(results["population_driven"]))
        if "population_driven" in results else None,
        "binder_frequency": {names[i]: int(counts[i])
                             for i in range(len(names))},
        "mechanisms": results.get("mechanisms", []),
        "seed": results.get("seed"), "method": results.get("method"),
    }
    for t in targets:
        out[f"share_reach_{t}x"] = float(np.mean(results[f"reach_{t}x"]))
        out[f"share_dual_pass_{t}x"] = float(np.mean(
            results[f"dual_pass_{t}x"]))
    primary = targets[0] if targets else None
    if primary is not None:
        mask = _mask(results, primary)
        out["dual_target"] = primary
        out["dual_parameter_envelope"] = {
            k: _envelope(v, mask)
            for k, v in sorted((results.get("params") or {}).items())
            if np.asarray(v).ndim == 1}
        out["dual_binder_frequency"] = {
            names[i]: int(np.sum(binders.reshape(n, -1)[mask] == i))
            for i in range(len(names))}
    return out


def scenario_records(results: Mapping[str, Any]) -> list:
    """One compact, JSON-ready record per scenario."""
    names = list(results["binder_names"])
    params = results.get("params") or {}
    numeric = {k: v for k, v in params.items()
               if np.asarray(v).ndim == 1
               and np.asarray(v).dtype.kind in "iuf"}
    keys = sorted(numeric)
    mult = np.asarray(results["multiple_trajectory"])
    pops = np.asarray(results["population_trajectory"])
    binders = np.asarray(results["binder_sequence"])
    out = []
    for i in range(int(results["n"])):
        rec = {
            "params": {k: float(np.asarray(numeric[k])[i]) for k in keys},
            "form_params": {k: str(v) for k, v in params.items()
                            if isinstance(v, str)},
            "multiple_trajectory": [float(x) for x in mult[i]],
            "population_trajectory": [float(x) for x in pops[i]],
            "binder_sequence": [names[j] for j in binders[i]],
            "switch_times": list(results["switch_times"][i]),
            "final_multiple": float(results["final_multiple"][i]),
            "per_capita_multiple": float(results["per_capita_multiple"][i])
            if "per_capita_multiple" in results else None,
            "population_growth_share": float(
                results["population_growth_share"][i])
            if "population_growth_share" in results else None,
            "population_driven": bool(results["population_driven"][i])
            if "population_driven" in results else None,
            "sustainable_v2": bool(results["sustainable_v2"][i])
            if "sustainable_v2" in results else None,
            "final_population": float(results["final_population"][i]),
            "peak_population": float(results["peak_population"][i]),
            "fertility_index": float(results["fertility_index"][i]),
            "sustainable": bool(results["sustainable"][i]),
        }
        for key in results:
            if key.startswith("reach_") or key.startswith("dual_pass_"):
                rec[key] = bool(results[key][i])
        out.append(rec)
    return out


__all__ = ["SAMPLERS", "load_config", "sample", "run_sweep", "summary",
           "scenario_records"]
