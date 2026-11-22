"""Link fitting over the city library (H08).

`load_dataset` joins vault observations into rows `(target, features, tier)`.
`fit_link` fits every interpretable mechanism form with optional tier effects,
reports in-sample error and a BIC-like penalty, and picks an exploratory winner.
Held-out selection lives in `validation_lab`; this module never promotes.
"""
from __future__ import annotations

import importlib.util
import json
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from modules.common.provenance import ANCHOR_TIERS, TruthTier
from modules.data_vault.store import VaultStore
from modules.model_discovery import mechanisms

MIN_CITIES_FOR_VALIDATION = 4


class FitError(ValueError):
    pass


class InsufficientData(FitError):
    pass


@dataclass(frozen=True)
class LinkSpec:
    link_id: str
    target: str
    features: Tuple[str, ...]
    unit: str = ""
    truth: str = "derived"
    description: str = ""
    derivation: Optional[str] = None
    numerator: Optional[str] = None
    denominator: Optional[str] = None
    source_fields: Tuple[str, ...] = ()


FIRST_LINK = LinkSpec(
    link_id="firms_per_1000",
    target="firms_per_1000",
    features=("population", "nsdp_per_capita"),
    unit="firms per 1000 people",
    truth="derived",
    description="Firm density versus city population and per-capita income.",
    derivation="per_1000",
    numerator="industrial_units",
    denominator="population",
    source_fields=("industrial_units", "population", "nsdp_per_capita"),
)

LINK_CATALOG: Dict[str, LinkSpec] = {FIRST_LINK.link_id: FIRST_LINK}


@dataclass
class Dataset:
    link: LinkSpec
    rows: List[Dict[str, Any]] = field(default_factory=list)
    coverage: Dict[str, Any] = field(default_factory=dict)

    @property
    def cities(self) -> List[str]:
        return sorted({r["city_id"] for r in self.rows})

    @property
    def X(self) -> np.ndarray:
        return np.asarray([r["features"] for r in self.rows], dtype=float)

    @property
    def y(self) -> np.ndarray:
        return np.asarray([r["target"] for r in self.rows], dtype=float)

    @property
    def tiers(self) -> List[str]:
        return [str(r.get("tier") or "unassigned") for r in self.rows]


def _numeric(obs) -> Optional[float]:
    if obs is None or obs.value is None:
        return None
    if isinstance(obs.value, bool) or not isinstance(obs.value, (int, float)):
        return None
    return float(obs.value)


def _latest(store: VaultStore, city: str, field: str):
    return store.latest(city, field)


def _library(store: VaultStore) -> Dict[str, Dict[str, Any]]:
    path = store.root / "cities.json"
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text())
    return {c["city_id"]: c for c in payload.get("cities") or []}


def _aliases(library: Mapping[str, Any]) -> Dict[str, str]:
    out = {}
    for city in library.values():
        out[city["city_id"].removesuffix("_ua")] = city["city_id"]
        for alias in city.get("aliases") or []:
            out[alias] = city["city_id"]
    return out


def _canonical(city: str, library: Mapping[str, Any],
               aliases: Mapping[str, str]) -> Optional[str]:
    if city in library:
        return city
    return aliases.get(city) or aliases.get(city.removeprefix("city_"))


def _tier_map(store: VaultStore) -> Dict[str, str]:
    path = store.root / "tiers.json"
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text())
    return {c: row.get("tier") for c, row in (payload.get("cities") or {}).items()}


def _derived_truth(truths: Iterable[TruthTier]) -> TruthTier:
    truths = list(truths)
    if not truths or any(t is TruthTier.MISSING for t in truths):
        return TruthTier.MISSING
    if any(t is TruthTier.PLACEHOLDER for t in truths):
        return TruthTier.PLACEHOLDER
    if any(t is TruthTier.IMPUTED for t in truths):
        return TruthTier.IMPUTED
    return TruthTier.DERIVED


def _target_row(store: VaultStore, city: str, link: LinkSpec):
    if link.derivation == "per_1000":
        if not link.numerator or not link.denominator:
            raise FitError("per_1000 link needs numerator and denominator")
        num = _latest(store, city, link.numerator)
        den = _latest(store, city, link.denominator)
        numerator, denominator = _numeric(num), _numeric(den)
        if numerator is None or denominator in (None, 0):
            return None
        truth = _derived_truth([num.provenance.truth, den.provenance.truth])
        return {"value": numerator / denominator * 1000.0, "truth": truth,
                "confidence": min(num.provenance.confidence,
                                  den.provenance.confidence),
                "sources": [num.source_id, den.source_id],
                "year": max((num.year or 0), (den.year or 0)) or None}
    obs = _latest(store, city, link.target)
    value = _numeric(obs)
    if value is None:
        return None
    return {"value": value, "truth": obs.provenance.truth,
            "confidence": obs.provenance.confidence,
            "sources": [obs.source_id], "year": obs.year}


def load_dataset(store: Optional[VaultStore] = None, link: LinkSpec = FIRST_LINK,
                 *, require_anchor: bool = True) -> Dataset:
    store = store or VaultStore()
    library, aliases = _library(store), _aliases(_library(store))
    tier_map = _tier_map(store)
    cities = sorted({o.city_id for o in store.observations()})
    rows: List[Dict[str, Any]] = []
    missing: Counter = Counter()
    with_target = 0
    for city in cities:
        target = _target_row(store, city, link)
        if target is None:
            missing["target"] += 1
            continue
        with_target += 1
        if require_anchor and target["truth"] not in ANCHOR_TIERS:
            missing[f"target_{target['truth'].value}"] += 1
            continue
        canonical = _canonical(city, library, aliases)
        features, feature_truth, feature_sources, feature_scopes = [], [], [], []
        ok = True
        for name in link.features:
            obs = _latest(store, city, name)
            used = city
            if obs is None and canonical and canonical != city:
                obs, used = _latest(store, canonical, name), canonical
            value = _numeric(obs)
            if value is None:
                missing[name] += 1
                ok = False
                break
            features.append(value)
            feature_truth.append(obs.provenance.truth.value)
            feature_sources.append(f"{used}:{obs.source_id}")
            feature_scopes.append(obs.scope.value)
        if not ok:
            continue
        rows.append({"city_id": city, "canonical": canonical,
                     "tier": tier_map.get(canonical or city),
                     "target": float(target["value"]),
                     "target_truth": target["truth"].value,
                     "target_confidence": float(target["confidence"]),
                     "target_sources": target["sources"],
                     "target_year": target["year"],
                     "features": features,
                     "feature_truth": feature_truth,
                     "feature_sources": feature_sources,
                     "feature_scopes": feature_scopes})
    coverage = {"cities_seen": len(cities), "cities_with_target": with_target,
                "cities_with_rows": len(rows), "missing": dict(sorted(missing.items())),
                "features": list(link.features), "truth": link.truth}
    return Dataset(link=link, rows=rows, coverage=coverage)


def dataset_from_rows(link: LinkSpec, rows: Sequence[Mapping[str, Any]]) -> Dataset:
    clean = []
    for row in rows:
        clean.append({"city_id": str(row["city_id"]),
                      "canonical": row.get("canonical", row["city_id"]),
                      "tier": row.get("tier", "tier_1"),
                      "target": float(row["target"]),
                      "target_truth": row.get("target_truth", "derived"),
                      "target_confidence": float(row.get("target_confidence", 0.5)),
                      "target_sources": list(row.get("target_sources") or []),
                      "target_year": row.get("target_year"),
                      "features": [float(v) for v in row["features"]],
                      "feature_truth": list(row.get("feature_truth") or []),
                      "feature_sources": list(row.get("feature_sources") or []),
                      "feature_scopes": list(row.get("feature_scopes") or [])})
    return Dataset(link=link, rows=clean,
                   coverage={"cities_seen": len(clean),
                             "cities_with_target": len(clean),
                             "cities_with_rows": len(clean),
                             "missing": {}, "features": list(link.features),
                             "truth": link.truth})


def metrics(y: np.ndarray, pred: np.ndarray) -> Dict[str, Optional[float]]:
    y, pred = np.asarray(y, float), np.asarray(pred, float)
    if not len(y):
        return {"mae": None, "rmse": None, "mape": None, "n": 0}
    floor = max(1e-9, 0.01 * float(np.mean(np.abs(y))))
    return {"mae": round(float(np.mean(np.abs(pred - y))), 6),
            "rmse": round(float(np.sqrt(np.mean((pred - y) ** 2))), 6),
            "mape": round(float(np.mean(np.abs(pred - y) / np.maximum(np.abs(y), floor))), 6),
            "n": int(len(y))}


def bic(y: np.ndarray, pred: np.ndarray, k: int) -> float:
    n = max(2, len(y))
    sse = max(float(np.sum((np.asarray(y) - np.asarray(pred)) ** 2)), 1e-12)
    return round(n * float(np.log(sse / n)) + k * float(np.log(n)), 6)


def fit_candidate(dataset: Dataset, name: str, *, lam: float = 1.0,
                  tier_effects: bool = True) -> Dict[str, Any]:
    entry: Dict[str, Any] = {"form": name, "family": mechanisms.FORMS[name].family}
    if len(dataset.rows) < mechanisms.FORMS[name].min_rows:
        entry.update({"status": "not_applicable",
                      "reason": f"needs at least {mechanisms.FORMS[name].min_rows} rows"})
        return entry
    try:
        params = mechanisms.fit_form(name, dataset.X, dataset.y,
                                     tiers=dataset.tiers, lam=lam,
                                     tier_effects=tier_effects)
        pred = mechanisms.predict_form(name, dataset.X, params,
                                       tiers=dataset.tiers)
    except mechanisms.NotApplicable as exc:
        entry.update({"status": "not_applicable", "reason": str(exc)})
        return entry
    k = mechanisms.complexity(name, dataset.X.shape[1])
    entry.update({"status": "fitted", "params": params,
                  "complexity": k, "in_sample": metrics(dataset.y, pred),
                  "bic": bic(dataset.y, pred, k),
                  "equation": mechanisms.equation(name, params,
                                                  dataset.link.features)})
    return entry


def stlsq(X: Any, y: Any, *, threshold: float = 0.1,
          max_iter: int = 10, lam: float = 1e-8) -> Dict[str, Any]:
    """Sequential thresholded least squares (SINDy-style) in numpy."""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    if X.ndim == 1:
        X = X.reshape(-1, 1)
    D = np.column_stack([np.ones(len(y)), X])
    active = np.ones(D.shape[1], dtype=bool)
    coef = np.zeros(D.shape[1])
    iterations = 0
    for iterations in range(1, int(max_iter) + 1):
        Da = D[:, active]
        penalty = float(lam) * np.eye(Da.shape[1])
        penalty[0, 0] = 0.0
        gram = Da.T @ Da + penalty
        try:
            beta = np.linalg.solve(gram, Da.T @ y)
        except np.linalg.LinAlgError:
            beta = np.linalg.pinv(gram) @ (Da.T @ y)
        coef = np.zeros(D.shape[1])
        coef[active] = beta
        scale = float(np.max(np.abs(coef[1:]))) if len(coef) > 1 else 0.0
        new_active = np.abs(coef) >= float(threshold) * max(scale, 1e-12)
        new_active[0] = True
        if np.array_equal(new_active, active):
            break
        active = new_active
    return {"coef": [round(float(v), 8) for v in coef],
            "active": [i - 1 for i, keep in enumerate(active) if keep and i > 0],
            "iterations": iterations}


def family_status() -> Dict[str, str]:
    has_sklearn = importlib.util.find_spec("sklearn") is not None
    return {"linear": "available", "nonlinear": "available",
            "random_forest": "available" if has_sklearn else "unavailable (sklearn absent)",
            "system_dynamics_reference": "reference_only",
            "abm_reference": "reference_only"}


def reference_candidates(dataset: Dataset) -> List[Dict[str, Any]]:
    """Light references: constant, population-only linear, optional forest."""
    y = dataset.y
    out: List[Dict[str, Any]] = []
    if len(y):
        pred = np.full(len(y), float(np.mean(y)))
        out.append({"family": "system_dynamics_reference", "status": "fitted",
                    "note": "constant equilibrium reference",
                    "in_sample": metrics(y, pred), "bic": bic(y, pred, 1)})
    if len(y) and dataset.X.shape[1]:
        x = dataset.X[:, 0]
        D = np.column_stack([np.ones(len(x)), x])
        beta = np.linalg.pinv(D) @ y
        pred = D @ beta
        out.append({"family": "abm_reference", "status": "fitted",
                    "note": "population-only linear reference",
                    "in_sample": metrics(y, pred), "bic": bic(y, pred, 2)})
    if importlib.util.find_spec("sklearn") is None:
        out.append({"family": "random_forest", "status": "unavailable",
                    "reason": "sklearn is not installed; optional family skipped"})
    else:  # pragma: no cover - optional dependency path
        from sklearn.ensemble import RandomForestRegressor
        model = RandomForestRegressor(n_estimators=50, random_state=0)
        model.fit(dataset.X, y)
        pred = model.predict(dataset.X)
        out.append({"family": "random_forest", "status": "fitted",
                    "in_sample": metrics(y, pred), "bic": bic(y, pred, 10)})
    return out


def fit_link(dataset: Dataset, forms: Optional[Sequence[str]] = None, *,
             lam: float = 1.0) -> Dict[str, Any]:
    forms = list(forms or mechanisms.available())
    candidates = [fit_candidate(dataset, name, lam=lam) for name in forms]
    fitted = [c for c in candidates if c["status"] == "fitted"]
    winner = min(fitted, key=lambda c: (c["bic"], c["in_sample"]["mae"])) if fitted else None
    cities = dataset.cities
    report = {"link_id": dataset.link.link_id, "target": dataset.link.target,
              "features": list(dataset.link.features), "unit": dataset.link.unit,
              "truth": dataset.link.truth, "description": dataset.link.description,
              "n_rows": len(dataset.rows), "n_cities": len(cities),
              "cities": cities, "tiers": dict(Counter(dataset.tiers)),
              "coverage": dataset.coverage, "candidates": candidates,
              "families": family_status(),
              "reference_candidates": reference_candidates(dataset),
              "winner": winner, "validated": False,
              "validation_status": ("pending" if len(cities) >= MIN_CITIES_FOR_VALIDATION
                                    else "exploratory_insufficient_cities"),
              "notes": []}
    if len(cities) < MIN_CITIES_FOR_VALIDATION:
        report["notes"].append(
            f"only {len(cities)} cities with usable data; leave-one-city-out is refused "
            f"until {MIN_CITIES_FOR_VALIDATION}")
    if winner is None:
        report["status"] = "no_fitted_candidate"
    else:
        report["status"] = "data_driven_candidate"
    return report


def deployable_params(dataset: Dataset, name: str, *, lam: float = 1.0) -> Dict[str, Any]:
    """Fit without tier effects for emitted code; tier effects stay in validation."""
    params = mechanisms.fit_form(name, dataset.X, dataset.y, tiers=None,
                                 lam=lam, tier_effects=False)
    return {k: v for k, v in params.items() if not str(k).startswith("_")}


def feature_defaults(dataset: Dataset) -> Dict[str, float]:
    X = dataset.X
    return {name: float(np.median(X[:, i]))
            for i, name in enumerate(dataset.link.features)}


__all__ = ["FitError", "InsufficientData", "LinkSpec", "FIRST_LINK",
           "LINK_CATALOG", "Dataset", "MIN_CITIES_FOR_VALIDATION",
           "load_dataset", "dataset_from_rows", "metrics", "bic", "stlsq",
           "family_status", "reference_candidates", "fit_candidate", "fit_link",
           "deployable_params", "feature_defaults"]
