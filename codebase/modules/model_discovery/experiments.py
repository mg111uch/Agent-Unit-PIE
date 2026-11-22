"""Experiment Lab hooks (H08).

The mandatory experiment is synthetic recovery: generate data from a known power
law with noise, fit the pipeline, and check form/parameter recovery. Historical
backtesting (H12) and aggregate-engine scenario simulation are hooks only.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional

import numpy as np

from modules.model_discovery import fit, mechanisms


def _synthetic_dataset(n: int, noise: float, seed: int) -> fit.Dataset:
    rng = np.random.default_rng(seed)
    population = np.exp(rng.normal(np.log(5.0), 0.8, size=n))       # millions
    income = np.exp(rng.normal(np.log(2.0), 0.5, size=n))           # lakh INR
    true = {"b0": float(np.log(2.5)), "b1": 0.6, "b2": 0.3}
    clean = np.exp(true["b0"] + true["b1"] * np.log(population)
                   + true["b2"] * np.log(income))
    target = clean * np.exp(rng.normal(0.0, float(noise), size=n))
    rows = [{"city_id": f"synthetic_{i}", "tier": "tier_1",
             "target": float(target[i]), "target_truth": "derived",
             "features": [float(population[i]), float(income[i])],
             "feature_truth": ["observed", "observed"]}
            for i in range(n)]
    link = fit.LinkSpec(link_id="synthetic_power_law", target="synthetic_y",
                        features=("population", "income"), truth="derived",
                        description="known power law for recovery")
    return fit.dataset_from_rows(link, rows)


def synthetic_recovery(form_name: str = "log_log", *, n: int = 120,
                       noise: float = 0.02, seed: int = 0,
                       tolerance: float = 0.10) -> Dict[str, Any]:
    """Generate a noisy power law and check that the pipeline recovers it."""
    dataset = _synthetic_dataset(n=n, noise=noise, seed=seed)
    true = {"b0": float(np.log(2.5)), "b1": 0.6, "b2": 0.3}
    try:
        params = mechanisms.fit_form(form_name, dataset.X, dataset.y,
                                     tiers=None, tier_effects=False)
        pred = mechanisms.predict_form(form_name, dataset.X, params)
    except mechanisms.MechanismError as exc:
        return {"recovered": False, "form": form_name, "n": n,
                "noise": noise, "error": str(exc)}
    errors = {"b0": abs(params["b0"] - true["b0"]) / max(abs(true["b0"]), 1e-9),
              "b1": abs(params["b1"] - true["b1"]) / abs(true["b1"]),
              "b2": abs(params["b2"] - true["b2"]) / abs(true["b2"])}
    quality = fit.metrics(dataset.y, pred)
    recovered = bool(errors["b1"] <= tolerance
                     and errors["b2"] <= tolerance * 1.5
                     and (quality["mape"] or 1.0) <= max(0.05, noise * 3))
    report = fit.fit_link(dataset)
    return {"recovered": recovered, "form": form_name, "n": int(n),
            "noise": float(noise), "true_params": true,
            "fit_params": {k: round(float(v), 6) for k, v in params.items()},
            "relative_errors": {k: round(float(v), 6) for k, v in errors.items()},
            "fit_metrics": quality,
            "bic_selected_form": (report.get("winner") or {}).get("form"),
            "selected_by_bic": report.get("winner") is not None,
            "tolerance": float(tolerance)}


def historical_backtest_hook(**kwargs: Any) -> Dict[str, Any]:
    """H12 attaches the actual backcast; H08 only reserves the hook."""
    return {"status": "hook_only", "hook": "historical_backtest",
            "available_in": "H12", "config": dict(kwargs)}


def scenario_simulation_hook(params: Optional[Dict[str, Any]] = None, *,
                             engine: Optional[Callable] = None,
                             **kwargs: Any) -> Dict[str, Any]:
    """Run an injected aggregate-engine callable, or report the reserved hook."""
    if engine is None:
        return {"status": "hook_only", "hook": "scenario_simulation",
                "reason": "no aggregate engine supplied"}
    return {"status": "ok", "hook": "scenario_simulation",
            "result": engine(dict(params or {}), **kwargs)}


__all__ = ["synthetic_recovery", "historical_backtest_hook",
           "scenario_simulation_hook"]
