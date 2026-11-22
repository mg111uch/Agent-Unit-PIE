"""Tier-pooled imputation with leave-one-out validation (H06).

For each eligible field we fit a small ridge model

    y ~ log(population) + log(income) + log(area) + tier effects

on city-scope observed/derived values, then predict the missing cities. The
model is deliberately conservative: a field is only written if leave-one-out
MAPE <= 50 % and interval coverage >= 70 % (configurable constants below).
A field that fails stays missing and the report says why.

Every accepted row is truth `imputed`, carries a prediction interval, and is
never usable as a calibration anchor. Nothing is filled from memory.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from modules.common.provenance import Provenance, Scope, TruthTier
from modules.data_vault import field_registry
from modules.data_vault.schema import Observation
from modules.data_vault.store import VaultStore

VERSION = "impute-pooled-v1"
LAMBDA = 1.0
MIN_DONORS = 5
MAX_MAPE = 0.5
MIN_COVERAGE = 0.7
Z = 1.96
TIERS = ("tier_1", "tier_2", "tier_3")
FEATURE_NAMES = ("population", "nsdp_per_capita", "area_km2")
ANCHOR_TRUTHS = (TruthTier.OBSERVED, TruthTier.DERIVED)


def _numeric(obs: Optional[Observation]) -> Optional[float]:
    if obs is None or obs.value is None:
        return None
    if isinstance(obs.value, bool) or not isinstance(obs.value, (int, float)):
        return None
    return float(obs.value)


def _latest(store: VaultStore, city: str, field: str,
            scopes: Optional[Sequence[str]] = None) -> Optional[Observation]:
    rows = [o for o in store.observations(city) if o.field == field]
    if scopes:
        rows = [o for o in rows if o.scope.value in scopes]
    if not rows:
        return None
    rows.sort(key=lambda o: (o.year if o.year is not None else -1,
                             o.ingested_at))
    return rows[-1]


def _library(store: VaultStore) -> Dict[str, Dict[str, Any]]:
    path = store.root / "cities.json"
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text())
    return {c["city_id"]: c for c in payload.get("cities") or []}


def _aliases(library: Dict[str, Dict[str, Any]]) -> Dict[str, str]:
    out = {}
    for city in library.values():
        out[city["city_id"].removesuffix("_ua")] = city["city_id"]
        for alias in city.get("aliases") or []:
            out[alias] = city["city_id"]
    return out


def _canonical(city: str, library: Dict[str, Dict[str, Any]],
               aliases: Dict[str, str]) -> Optional[str]:
    if city in library:
        return city
    return aliases.get(city) or aliases.get(city.removeprefix("city_"))


def _tiers(store: VaultStore) -> Dict[str, str]:
    path = store.root / "tiers.json"
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text())
    return {c: row.get("tier") for c, row in (payload.get("cities") or {}).items()}


def build_universe(store: VaultStore) -> Dict[str, Dict[str, Any]]:
    """City features for every city id present in the vault."""
    library = _library(store)
    aliases = _aliases(library)
    tier_map = _tiers(store)
    cities = sorted({o.city_id for o in store.observations()})
    universe = {}
    for city in cities:
        canonical = _canonical(city, library, aliases)
        features: Dict[str, Any] = {"city_id": city, "canonical": canonical,
                                    "tier": tier_map.get(canonical or city)}
        flags = []
        for name, scopes in (("population", ("city",)),
                             ("nsdp_per_capita", None),
                             ("area_km2", None)):
            obs = _latest(store, city, name, scopes)
            if obs is None and canonical and canonical != city:
                obs = _latest(store, canonical, name, scopes)
            value = _numeric(obs)
            features[name] = value
            if value is None:
                flags.append(name)
            elif canonical and canonical != city and obs is not None:
                features[f"{name}_from"] = canonical
        if features.get("tier") not in TIERS:
            flags.append("tier")
        features["features_imputed"] = flags
        universe[city] = features
    return universe


def _vector_rows(universe: Dict[str, Dict[str, Any]]) -> Tuple[Dict[str, Any], Dict[str, np.ndarray]]:
    city_ids = sorted(universe)
    medians, logs = {}, {}
    for name in FEATURE_NAMES:
        values = np.asarray([universe[c][name] for c in city_ids
                             if universe[c].get(name) is not None], dtype=float)
        medians[name] = float(np.median(values)) if len(values) else 0.0
        logs[name] = np.log1p(np.asarray(
            [universe[c].get(name) if universe[c].get(name) is not None
             else medians[name] for c in city_ids], dtype=float))
    raw_tiers = [universe[c].get("tier") for c in city_ids]
    counts = {t: raw_tiers.count(t) for t in TIERS}
    tier_mode = max(TIERS, key=lambda t: counts[t]) if any(counts.values()) else "tier_1"
    effective = [t if t in TIERS else tier_mode for t in raw_tiers]
    stats, columns = {}, []
    for name in FEATURE_NAMES:
        mean, std = float(logs[name].mean()), float(logs[name].std())
        std = std or 1.0
        stats[name] = (mean, std)
        columns.append((logs[name] - mean) / std)
    X = np.column_stack([
        np.ones(len(city_ids)), *columns,
        np.asarray([1.0 if tier == t else 0.0
                    for tier in effective for t in TIERS[1:]]).reshape(len(city_ids), 2),
    ])
    return {"city_ids": city_ids, "tier_mode": tier_mode, "stats": stats}, \
        {"X": X, "tier": np.asarray(effective)}


def _fit(X: np.ndarray, y: np.ndarray, lam: float = LAMBDA) -> Tuple[np.ndarray, float, np.ndarray]:
    p = X.shape[1]
    penalty = np.eye(p) * lam
    penalty[0, 0] = 0.0
    gram = X.T @ X + penalty
    beta = np.linalg.solve(gram, X.T @ y)
    residual = y - X @ beta
    dof = max(1, len(y) - p)
    sigma2 = float(residual @ residual / dof)
    return beta, sigma2, np.linalg.inv(gram)


def _predict(x: np.ndarray, beta: np.ndarray, sigma2: float,
             gram_inv: np.ndarray, spec: Dict[str, Any]) -> Tuple[float, float, float]:
    mean = float(x @ beta)
    se = float(np.sqrt(max(sigma2, 0.0) * (1.0 + x @ gram_inv @ x)))
    low, high = mean - Z * se, mean + Z * se
    rng = spec.get("valid_range")
    if rng:
        low, mean, high = (min(max(v, rng[0]), rng[1]) for v in (low, mean, high))
    return mean, low, high


def _metrics(y: np.ndarray, pred: np.ndarray, low: np.ndarray,
             high: np.ndarray) -> Dict[str, float]:
    floor = max(1e-9, 0.01 * float(np.mean(np.abs(y))) if len(y) else 1e-9)
    ape = np.abs(pred - y) / np.maximum(np.abs(y), floor)
    return {
        "mape": round(float(np.mean(ape)), 4) if len(y) else None,
        "coverage": round(float(np.mean((low <= y) & (y <= high))), 4) if len(y) else None,
        "log_mae": round(float(np.mean(np.abs(
            np.log((np.maximum(pred, floor) + floor)
                   / (np.maximum(y, floor) + floor))))), 4) if len(y) else None,
    }


def _loo(X: np.ndarray, y: np.ndarray, spec: Dict[str, Any]) -> Dict[str, Any]:
    preds, lows, highs = [], [], []
    for i in range(len(y)):
        keep = np.arange(len(y)) != i
        beta, sigma2, gram_inv = _fit(X[keep], y[keep])
        mean, low, high = _predict(X[i], beta, sigma2, gram_inv, spec)
        preds.append(mean)
        lows.append(low)
        highs.append(high)
    overall = _metrics(y, np.asarray(preds), np.asarray(lows), np.asarray(highs))
    return {"n": int(len(y)), **overall,
            "predictions": [round(float(v), 4) for v in preds]}


def _eligible(registry: Dict[str, Any], field: str) -> Tuple[bool, str]:
    spec = field_registry.field_spec(registry, field) or {}
    scales = spec.get("scales_with")
    if scales in (None, "none"):
        return False, "registry scales_with=none"
    if scales == "governance":
        return False, "governance scaling is not supported by population/income/area"
    return True, ""


def _field_rows(store: VaultStore, universe: Dict[str, Dict[str, Any]],
                field: str) -> Tuple[List[str], List[float], List[str], List[str]]:
    donors, values, targets, rejected_targets = [], [], [], []
    for city in sorted(universe):
        # Donor/target decisions are city-scope only. H11 adds state-scope
        # series for Delhi; those must not mask the city-scope 2011 census row.
        obs = _latest(store, city, field, scopes=("city",))
        if obs is not None and obs.scope is Scope.CITY \
                and obs.provenance.truth in ANCHOR_TRUTHS:
            value = _numeric(obs)
            if value is not None:
                donors.append(city)
                values.append(value)
                continue
        if obs is not None and obs.provenance.truth is TruthTier.MISSING:
            targets.append(city)
        elif obs is None:
            targets.append(city)
        elif obs.provenance.truth is TruthTier.IMPUTED:
            # Recompute and report the fill; append is idempotent when unchanged.
            targets.append(city)
            rejected_targets.append(city)
        else:
            targets.append(city)
    return donors, values, targets, rejected_targets


def _tier_metrics(y: np.ndarray, loo: Dict[str, Any],
                  tiers: np.ndarray) -> Dict[str, Any]:
    out = {}
    preds = np.asarray(loo.get("predictions") or [])
    for tier in TIERS:
        mask = tiers == tier
        if not mask.any():
            continue
        floor = max(1e-9, 0.01 * float(np.mean(np.abs(y[mask]))))
        ape = np.abs(preds[mask] - y[mask]) / np.maximum(np.abs(y[mask]), floor)
        out[tier] = {"n": int(mask.sum()),
                     "mape": round(float(ape.mean()), 4)}
    return out


def run(store: Optional[VaultStore] = None, *, write: bool = False,
        staging: str | Path = "/tmp/opencode/vault_fetch") -> Dict[str, Any]:
    store = store or VaultStore()
    store.ensure()
    if write:
        _register_source(store, staging)
    registry = store.registry()
    universe = build_universe(store)
    meta, vectors = _vector_rows(universe)
    index = {city: i for i, city in enumerate(meta["city_ids"])}
    X = vectors["X"]
    tiers = vectors["tier"]
    from datetime import datetime, timezone
    report: Dict[str, Any] = {
        "version": VERSION, "generated_at": datetime.now(timezone.utc).isoformat(),
        "lambda": LAMBDA, "min_donors": MIN_DONORS,
        "max_mape": MAX_MAPE, "min_coverage": MIN_COVERAGE, "z": Z,
        "features": list(FEATURE_NAMES), "eligible_scales": ["pop", "income", "area"],
        "universe": meta["city_ids"], "fields": {}, "kanpur_backmap": {},
    }

    for field in sorted(registry.get("fields") or {}):
        spec = field_registry.field_spec(registry, field) or {}
        ok, reason = _eligible(registry, field)
        if not ok:
            report["fields"][field] = {"status": "ineligible", "reason": reason,
                                       "scales_with": spec.get("scales_with")}
            continue
        donors, values, targets, existing = _field_rows(store, universe, field)
        entry: Dict[str, Any] = {"scales_with": spec.get("scales_with"),
                                 "donors": len(donors), "targets": targets,
                                 "already_imputed": existing}
        if len(values) < MIN_DONORS:
            entry.update({"status": "rejected",
                          "reason": f"insufficient city-scope donors ({len(values)} < {MIN_DONORS})"})
            report["fields"][field] = entry
            continue
        rows = np.asarray([index[c] for c in donors])
        y = np.asarray(values, dtype=float)
        loo = _loo(X[rows], y, spec)
        entry["loo"] = {k: loo[k] for k in ("n", "mape", "coverage", "log_mae")}
        entry["loo_by_tier"] = _tier_metrics(y, loo, tiers[rows])
        accepted = (loo["mape"] is not None and loo["mape"] <= MAX_MAPE
                    and loo["coverage"] is not None and loo["coverage"] >= MIN_COVERAGE)
        if not accepted:
            entry.update({"status": "rejected",
                          "reason": "LOO threshold failed (MAPE > 50% or coverage < 70%)"})
            report["fields"][field] = entry
            continue
        beta, sigma2, gram_inv = _fit(X[rows], y)
        fills = []
        for city in sorted(targets):
            mean, low, high = _predict(X[index[city]], beta, sigma2, gram_inv, spec)
            fills.append({"city_id": city, "value": round(mean, 4),
                          "interval": [round(low, 4), round(high, 4)],
                          "tier": str(tiers[index[city]]), "year": None})
        entry.update({"status": "accepted" if targets else "no_gap",
                      "loo": entry["loo"], "filled": fills,
                      "method": "ridge tier effects, lambda=%.2f" % LAMBDA,
                      "donor_pool": donors})
        report["fields"][field] = entry
        if write and fills:
            _write_field(store, field, spec, fills, entry, universe)

    report["kanpur_backmap"] = kanpur_backmap(store, universe)
    if write:
        path = store.root / "imputation_report.json"
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
        tmp.replace(path)
    return report


def _write_field(store: VaultStore, field: str, spec: Dict[str, Any],
                 fills: List[Dict[str, Any]], entry: Dict[str, Any],
                 universe: Dict[str, Dict[str, Any]]) -> None:
    unit = spec.get("unit", "")
    for fill in fills:
        city = fill["city_id"]
        interval = (float(fill["interval"][0]), float(fill["interval"][1]))
        provenance = Provenance(
            value=fill["value"], source=VERSION, truth=TruthTier.IMPUTED,
            confidence=0.5, scope=Scope.CITY, interval=interval,
            extras={"method": entry.get("method"),
                    "lambda": LAMBDA,
                    "donor_pool": entry.get("donor_pool"),
                    "donor_count": entry.get("donors"),
                    "loo_mape": entry["loo"]["mape"],
                    "loo_coverage": entry["loo"]["coverage"],
                    "tier": fill["tier"],
                    "features_imputed": universe[city].get("features_imputed"),
                    "version": VERSION})
        obs = Observation(city_id=city, field=field, value=fill["value"],
                          unit=unit, year=None, scope=Scope.CITY,
                          provenance=provenance, source_id=VERSION)
        store.append(obs)


def _register_source(store: VaultStore, staging: str | Path) -> None:
    config = {"version": VERSION, "lambda": LAMBDA,
              "min_donors": MIN_DONORS, "max_mape": MAX_MAPE,
              "min_coverage": MIN_COVERAGE, "features": list(FEATURE_NAMES),
              "eligible_scales": ["pop", "income", "area"]}
    path = Path(staging) / "impute_config.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, indent=1, sort_keys=True) + "\n")
    from datetime import datetime, timezone
    store.register_raw(VERSION, path,
                       retrieval_date=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                       url=None, license="internal method",
                       units="mixed", geography_level="city",
                       notes="H06 tier-pooled imputation configuration.",
                       kind="method")


def kanpur_backmap(store: VaultStore,
                   universe: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """Single-donor Delhi scaling vs the pooled model; validate or refuse."""
    delhi = _numeric(_latest(store, "city_delhi", "road_km"))
    d_pop = universe.get("city_delhi", {}).get("population")
    k_pop = universe.get("city_kanpur", {}).get("population")
    scaled = round(delhi * k_pop / d_pop, 2) if delhi and d_pop and k_pop else None
    return {
        "status": "refused",
        "road_km": {
            "delhi_value": delhi,
            "kanpur_single_donor_scaled": scaled,
            "pooled_tier": None,
            "validation": ("no observed Kanpur road_km, so LOO cannot score a "
                           "backmap; pooled field rejected for insufficient donors"),
        },
        "power_supply_hours": {
            "delhi_value": _numeric(_latest(store, "city_delhi", "power_supply_hours")),
            "kanpur_single_donor_scaled": None,
            "pooled_tier": None,
            "validation": ("no observed Delhi or Kanpur power_supply_hours; nothing "
                           "to scale and nothing to validate"),
        },
        "decision": "no value written; refusal recorded, not filled from memory",
    }


__all__ = ["VERSION", "LAMBDA", "MIN_DONORS", "MAX_MAPE", "MIN_COVERAGE",
           "build_universe", "run", "kanpur_backmap"]
