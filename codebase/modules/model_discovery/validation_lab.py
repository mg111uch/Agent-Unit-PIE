"""Validation lab for link mechanisms (H08).

Leave-one-city-out (LOCO) is the primary held-out check. It refuses when too
few cities carry the field. Noise sensitivity is deterministic given a seed.
Falsification over frozen SIM attacks is marked not applicable for data-only
links; simulation-backed candidates can call the H07 adapters separately.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from modules.model_discovery import fit, mechanisms, promotion

MIN_LOCO_CITIES = 4


def loco(dataset: fit.Dataset, form_name: str, *, min_cities: int = MIN_LOCO_CITIES,
         lam: float = 1.0) -> Dict[str, Any]:
    cities = dataset.cities
    if len(cities) < min_cities:
        return {"status": "refused", "form": form_name,
                "reason": (f"only {len(cities)} cities with usable data; "
                           f"LOCO needs at least {min_cities}"),
                "n_cities": len(cities), "mae": None, "mape": None}
    y_all, pred_all, tiers_all, errors = [], [], [], []
    for city in cities:
        train = [r for r in dataset.rows if r["city_id"] != city]
        test = [r for r in dataset.rows if r["city_id"] == city]
        if not train or not test:
            continue
        train_ds = fit.dataset_from_rows(dataset.link, train)
        try:
            params = mechanisms.fit_form(form_name, train_ds.X, train_ds.y,
                                         tiers=train_ds.tiers, lam=lam,
                                         tier_effects=True)
            pred = mechanisms.predict_form(form_name, np.asarray(
                [r["features"] for r in test], float), params,
                tiers=[str(r.get("tier") or "unassigned") for r in test])
        except mechanisms.NotApplicable as exc:
            errors.append({"city_id": city, "error": str(exc)})
            continue
        y_all.extend(r["target"] for r in test)
        pred_all.extend(float(v) for v in np.atleast_1d(pred))
        tiers_all.extend(str(r.get("tier") or "unassigned") for r in test)
    if not y_all:
        return {"status": "failed", "form": form_name,
                "reason": "no city could be held out", "errors": errors,
                "n_cities": len(cities), "mae": None, "mape": None}
    overall = fit.metrics(np.asarray(y_all), np.asarray(pred_all))
    per_tier = {}
    for tier in sorted(set(tiers_all)):
        mask = np.asarray(tiers_all) == tier
        per_tier[tier] = fit.metrics(np.asarray(y_all)[mask],
                                     np.asarray(pred_all)[mask])
    return {"status": "ok" if not errors else "partial", "form": form_name,
            "n_cities": len(cities), "n_predictions": len(y_all),
            "mae": overall["mae"], "rmse": overall["rmse"],
            "mape": overall["mape"], "per_tier": per_tier,
            "errors": errors}


def noise_sensitivity(dataset: fit.Dataset, form_name: str, *,
                      noise: float = 0.05, repeats: int = 5,
                      seed: int = 0, lam: float = 1.0) -> Dict[str, Any]:
    X, y = dataset.X, dataset.y
    if len(y) < 2 or repeats < 1:
        return {"status": "refused", "form": form_name,
                "reason": "noise sensitivity needs at least 2 rows"}
    rng = np.random.default_rng(seed)
    maes = []
    for _ in range(int(repeats)):
        Xn = X * (1.0 + rng.normal(0.0, float(noise), X.shape))
        yn = y * (1.0 + rng.normal(0.0, float(noise), y.shape))
        try:
            params = mechanisms.fit_form(form_name, Xn, yn, tiers=dataset.tiers,
                                         lam=lam, tier_effects=True)
            pred = mechanisms.predict_form(form_name, X, params,
                                           tiers=dataset.tiers)
        except mechanisms.NotApplicable as exc:
            return {"status": "refused", "form": form_name, "reason": str(exc)}
        maes.append(fit.metrics(y, pred)["mae"])
    values = np.asarray([v for v in maes if v is not None], float)
    return {"status": "ok", "form": form_name, "noise": float(noise),
            "repeats": int(repeats),
            "mae_mean": round(float(values.mean()), 6) if len(values) else None,
            "mae_std": round(float(values.std()), 6) if len(values) else None}


def falsification_status(dataset: fit.Dataset, *,
                         kind: Optional[str] = None,
                         make_model=None, **kwargs: Any) -> Dict[str, Any]:
    if kind in (None, "none", "data_only", "not_applicable"):
        report = promotion.not_applicable(
            "data-only link has no simulation levers; frozen attacks are not applicable")
        return {"status": "not_applicable", **report}
    report = promotion.apply_frozen_attack(kind, make_model, **kwargs)
    return {"status": "attempted", **report}


def select(report: Dict[str, Any], dataset: fit.Dataset, *,
           min_cities: int = MIN_LOCO_CITIES, noise: float = 0.05,
           repeats: int = 5, seed: int = 0, lam: float = 1.0) -> Dict[str, Any]:
    """Attach LOCO/noise checks and choose a winner by held-out error, then BIC."""
    for candidate in report.get("candidates", []):
        if candidate.get("status") != "fitted":
            continue
        form_name = candidate["form"]
        candidate["loco"] = loco(dataset, form_name, min_cities=min_cities,
                                 lam=lam)
        candidate["noise"] = noise_sensitivity(dataset, form_name, noise=noise,
                                               repeats=repeats, seed=seed, lam=lam)
    fitted = [c for c in report.get("candidates", []) if c.get("status") == "fitted"]
    with_loco = [c for c in fitted if (c.get("loco") or {}).get("status") in ("ok", "partial")]
    if with_loco:
        winner = min(with_loco, key=lambda c: (c["loco"]["mae"], c["bic"]))
        report["selected_by"] = "loco_mae"
        report["validation_status"] = "loco_available"
    else:
        winner = min(fitted, key=lambda c: (c["bic"], c["in_sample"]["mae"])) if fitted else None
        report["selected_by"] = "bic_exploratory"
        report["validation_status"] = report.get("validation_status") or "exploratory"
    report["winner"] = winner
    report["falsification"] = falsification_status(dataset)
    return report


__all__ = ["MIN_LOCO_CITIES", "loco", "noise_sensitivity",
           "falsification_status", "select"]
