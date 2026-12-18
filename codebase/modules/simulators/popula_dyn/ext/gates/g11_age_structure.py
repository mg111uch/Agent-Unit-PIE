"""G11 age structure: cohort trajectories on held-out countries (H28).

The WPP 2024 compact drop has median age and life expectancy but no age/sex
shares. G11 therefore scores the observable part: a cohort model initialised
from each country's 1990 median age and projected with observed birth, death
and migration rates is compared with that country's observed 2019 median age.
The dependency-ratio trajectory is reported beside it as a derived proxy, not
scored against measured shares (which do not exist in the vault).
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext.demography import cohort, data
from modules.simulators.popula_dyn.ext.gates import framework

YEAR_START, YEAR_END = 1990, 2019
SOURCE_IDS = [data.SOURCE_ID]
VARIABLES = ("Median Age, as of 1 July (years)",
             "Crude Birth Rate (births per 1,000 population)",
             "Crude Death Rate (deaths per 1,000 population)",
             "Life Expectancy at Birth, both sexes (years)",
             "Net Number of Migrants (thousands)")
TOLERANCE_YEARS = 2.0
#: the model must beat the naive constant-age predictor by at least this share
NAIVE_MARGIN = 0.95


def _shares(median_age: float) -> np.ndarray:
    """Derived initial age shares from observed median age (explicit proxy)."""
    old = float(np.clip((median_age - 20.0) / 50.0, 0.02, 0.30))
    young = float(np.clip(0.45 - (median_age - 20.0) * 0.006, 0.12, 0.45))
    return np.array([young, max(1.0 - old - young, 0.10), old])


def _country_path(rows: Mapping[int, Mapping[str, Any]],
                  measured: Optional[Mapping[int, Any]] = None) -> Optional[Dict[str, float]]:
    start, end = rows.get(YEAR_START), rows.get(YEAR_END)
    if not start or not end or start.get("median_age") is None \
            or end.get("median_age") is None or start.get("population") is None:
        return None
    pop = float(start["population"]) * 1000.0
    # H68: measured WPP 1990 band shares when fetched; median-age proxy else.
    init_shares = (measured or {}).get(YEAR_START)
    init_source = "measured" if init_shares else "proxy"
    state = cohort.shares_from(
        pop, init_shares if init_shares else _shares(float(start["median_age"])))
    le = float(start.get("le") or 75.0)
    for year in range(YEAR_START + 1, YEAR_END + 1):
        row = rows.get(year) or start
        b = pop * float(row.get("birth_rate") or 0.0) / 1000.0
        d = pop * float(row.get("death_rate") or 0.0) / 1000.0
        m = float(row.get("migrants") or 0.0) * 1000.0
        state, _ = cohort.project(
            state, births=np.array([b]), deaths=np.array([d]),
            migrants=np.array([m]), life_expectancy=np.array([le]))
        pop = float(state.sum())
    model_age = float(cohort.median_age(state)[0])
    observed_age = float(end["median_age"])
    le65 = end.get("le65")
    dep_proxy = None
    dep_measured = None
    end_shares = (measured or {}).get(YEAR_END)
    if end_shares:
        dep_measured = (float(end_shares[0]) + float(end_shares[2])) \
            / max(float(end_shares[1]), 1e-12)
    elif le65 and end.get("le"):
        share = le65 / (le65 + float(end["le"]))
        dep_proxy = share / max(1.0 - share, 1e-12)
    return {"country": end["country"], "model_median_age": model_age,
            "observed_median_age": observed_age,
            "abs_error": abs(model_age - observed_age),
            "init_source": init_source,
            "model_dependency": float(cohort.dependency_ratio(state)[0]),
            "observed_dependency_proxy": dep_proxy,
            "observed_dependency_measured": dep_measured}


def run(conn=None) -> Dict[str, Any]:
    raw = data.panel()
    if not raw:
        return framework.unavailable(
            "G11", "age structure", source_ids=SOURCE_IDS,
            metric="held-out median-age error (years), cohort projection",
            detail="WPP manual drop is absent; no observed age structure")
    parts = data.split_panel(raw, years=(YEAR_START, YEAR_END))
    shares_all = data.age_shares()
    by_country: Dict[str, Dict[int, Dict[str, Any]]] = {}
    for row in parts["train"] + parts["test"]:
        by_country.setdefault(row["country"], {})[row["year"]] = row
    train = [r for c in parts["split"]["train"]
             if (r := _country_path(by_country.get(c, {}),
                                     shares_all.get(c))) is not None]
    test = [r for c in parts["split"]["test"]
            if (r := _country_path(by_country.get(c, {}),
                                    shares_all.get(c))) is not None]
    slices = [{"source_id": data.SOURCE_ID, "variable": v,
               "years": [YEAR_START, YEAR_END], "countries": "split:test"}
              for v in VARIABLES]
    if len(train) < 5 or len(test) < 5:
        return framework.unavailable(
            "G11", "age structure", source_ids=SOURCE_IDS,
            metric="held-out median-age error (years), cohort projection",
            detail="too few countries with 1990 and 2019 WPP records",
            split=parts["split"], slices=slices)
    train_mae = float(np.mean([r["abs_error"] for r in train]))
    test_mae = float(np.mean([r["abs_error"] for r in test]))
    # H30: a naive constant-median-age predictor is the accuracy baseline.
    naive_age = float(np.median([r["observed_median_age"] for r in train]))
    naive_mae = float(np.mean([abs(r["observed_median_age"] - naive_age)
                               for r in test]))
    dep = [r for r in test if r["observed_dependency_proxy"] is not None]
    dep_meas = [r for r in test if r["observed_dependency_measured"] is not None]
    n_init_measured = sum(1 for r in train + test
                          if r.get("init_source") == "measured")
    accuracy_ok = bool(test_mae <= naive_mae * NAIVE_MARGIN)
    generalisation_ok = bool(test_mae <= train_mae + TOLERANCE_YEARS)
    passed = bool(accuracy_ok and generalisation_ok)
    detail = (f"held-out median-age MAE {test_mae:.2f}y vs train {train_mae:.2f}y "
              f"and naive constant-age {naive_mae:.2f}y (tolerance {NAIVE_MARGIN:.0%} "
              f"of naive plus {TOLERANCE_YEARS}y generalisation gap); "
              "dependency ratio is a derived proxy (WPP has no age shares) and "
              "is reported, not scored; initial shares measured (WPP age5, H68) "
              f"for {n_init_measured} countries where fetched, median-age proxy otherwise")
    return framework.result(
        "G11", "age structure", "pass" if passed else "fail",
        source_ids=SOURCE_IDS,
        metric="held-out median-age error (years), 1990-2019 cohort projection",
        tolerance={"basis": "naive constant-median-age predictor and "
                   "train-fold MAE plus fixed years",
                   "naive_mae": naive_mae, "naive_margin": NAIVE_MARGIN,
                   "years": TOLERANCE_YEARS, "train_mae": train_mae},
        observed={"year": YEAR_END, "median_age_p50": float(np.median(
            [r["observed_median_age"] for r in test])),
                  "n_train": len(train), "n_test": len(test)},
        model={"test_mae": test_mae, "train_mae": train_mae,
               "accuracy_beats_naive": accuracy_ok,
               "generalisation_ok": generalisation_ok,
               "dependency_proxy_rows": len(dep),
               "dependency_measured_rows": len(dep_meas),
               "init_measured_rows": n_init_measured,
               "dependency_observed_measured_p50": float(np.median(
                   [r["observed_dependency_measured"] for r in dep_meas]))
               if dep_meas else None,
               "dependency_model_p50": float(np.median(
                   [r["model_dependency"] for r in dep])) if dep else None,
               "dependency_observed_p50": float(np.median(
                   [r["observed_dependency_proxy"] for r in dep]))
               if dep else None},
        split={"by": "country_hash", "rule": "sha256(h21:ISO3) mod 3 == 0",
               "salt": "h21", "train": len(train), "test": len(test)},
        slices=slices, detail=detail,
        suspected="initial age shares measured (WPP age5) where fetched, "
                  "median-age proxy otherwise; dependency scored descriptively only",
        components=test[:10])


__all__ = ["SOURCE_IDS", "VARIABLES", "YEAR_END", "YEAR_START", "run"]
