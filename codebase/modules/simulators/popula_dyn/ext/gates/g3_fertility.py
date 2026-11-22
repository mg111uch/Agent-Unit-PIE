"""G3 demographic transition: fertility against income on held-out countries.

The observed test is the cross-country elasticity of the crude birth rate to
GDP per capita in one common year. Countries are split deterministically by
sorted ISO3 code: every third country is held out, so the test countries are
never used to fit the observed elasticity.

Each H03 mechanism set is evaluated at the engine's own operating point. The
model output per capita is in model units; there is no declared conversion to
currency, so the mechanism elasticity is a property of the model as configured,
not a calibrated effect. A sign or slope mismatch fails the gate and is left in
the model-gap ledger.
"""
from __future__ import annotations

import copy
import math
from typing import Any, Dict, List, Optional

import numpy as np

from modules.simulators.popula_dyn.ext import initialize, packs, population
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
from modules.simulators.popula_dyn.ext.earth import accounts
from modules.simulators.popula_dyn.ext.gates import data, framework, splits

YEAR_MIN_COUNTRIES = 120
#: the birth-rate parameter was sourced from 2020-2024 (H18), so the gate must
#: use a year outside that window (H21 ledger rule)
SOURCING_WINDOW = (2020, 2024)
INCOME_STEP = 1.25
MECHANISMS = ("density_stress", "role_status", "demographic_transition",
              "social_withdrawal")
UNAVAILABLE = {
    "density_stress": "no country land-area or density series in the vault, so "
                      "the observed density elasticity cannot be estimated",
    "social_withdrawal": "tie loss has no observed country counterpart; the "
                         "mechanism cannot be scored against data",
}


def _ols(x: np.ndarray, y: np.ndarray) -> Optional[Dict[str, float]]:
    if len(x) < 3 or np.ptp(x) == 0:
        return None
    slope, intercept = np.polyfit(x, y, 1)
    resid = y - (intercept + slope * x)
    sxx = float(np.sum((x - x.mean()) ** 2))
    if sxx <= 0:
        return None
    se = math.sqrt(float(np.sum(resid ** 2)) / (len(x) - 2) / sxx)
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = 1.0 - float(np.sum(resid ** 2)) / ss_tot if ss_tot > 0 else None
    return {"n": len(x), "slope": float(slope), "intercept": float(intercept),
            "se": se, "r2": r2}


def _cross_section(conn) -> Dict[str, Any]:
    birth = data.birth_series()
    gdp = accounts.series(conn, "gdp_constant")
    pop = accounts.series(conn, "population")
    by_year: Dict[int, List[Dict[str, Any]]] = {}
    for code, series in birth.items():
        for year, rate in series.items():
            g = (gdp.get(code) or {}).get(year)
            p = (pop.get(code) or {}).get(year)
            if not rate or rate <= 0 or not g or g <= 0 or not p or p <= 0:
                continue
            by_year.setdefault(year, []).append(
                {"country": code, "birth_rate": float(rate),
                 "gdp_per_capita": float(g) / float(p)})
    usable = {y: rows for y, rows in by_year.items()
              if len(rows) >= YEAR_MIN_COUNTRIES}
    if not usable:
        return {}
    pick = splits.latest_held_out(
        usable, (SOURCING_WINDOW,), minimum=YEAR_MIN_COUNTRIES,
        counts={y: len(rows) for y, rows in usable.items()})
    year = pick["year"]
    if year is None:
        return {}
    rows = sorted(usable[year], key=lambda r: r["country"])
    split = splits.country_split([r["country"] for r in rows])
    test_codes = set(split["test"])
    test = [r for r in rows if r["country"] in test_codes]
    train = [r for r in rows if r["country"] not in test_codes]
    return {"year": year, "rows": rows, "train": train, "test": test,
            "split": split, "held_out": pick}


def _model_point() -> Dict[str, Any]:
    cfg, _ = packs.build("urban")
    cfg = copy.deepcopy(cfg)
    init = initialize.init_from_vault(initialize.CITY, initialize.DEFAULT_YEAR)
    if not init["refused"]:
        cfg = initialize.apply_initial(cfg, init)
    cfg["horizon_years"] = 1
    cfg["record_every_years"] = 1
    cfg["scenarios"] = 1
    out = AggregateModel(cfg, cfg.get("params") or {}).run()
    model_pop = float(np.mean(out["population_trajectory"][0][:1]))
    output = float(np.mean(out["initial_output"]))
    area = float(cfg["population"]["area_km2"])
    labor_need = float(cfg["constraints"]["labor"]["need"])
    return {"config": cfg, "population": model_pop, "output": output,
            "area": area, "labor_need": labor_need,
            "output_per_capita": output / max(model_pop, 1e-12)}


def _elasticity(mech: str, point: Dict[str, Any], step: float) -> float:
    cfg = point["config"]
    params = dict(cfg.get("params") or {})

    def p(name: str, default: Any) -> Any:
        return params.get(name, default)

    def mult(output: float) -> float:
        value, _ = population.fertility_multiplier(
            np.array([point["population"]]), np.array([output]),
            np.array([point["area"]]), point["labor_need"], p, [mech])
        return float(value[0])

    base = mult(point["output"])
    bumped = mult(point["output"] * step)
    if base <= 0 or bumped <= 0:
        return float("nan")
    return math.log(bumped / base) / math.log(step)


def run(conn=None) -> Dict[str, Any]:
    if conn is None:
        conn = data.accounts_conn()
    panel = _cross_section(conn)
    source_ids = [data.BIRTH, data.WDI_GDP_CONST, data.WDI_POP]
    if not panel:
        return framework.unavailable(
            "G3", "demographic transition", source_ids=source_ids,
            metric="log birth rate vs log GDP per capita elasticity",
            detail="no common year with enough countries for a held-out split")
    x_train = np.log([r["gdp_per_capita"] for r in panel["train"]])
    y_train = np.log([r["birth_rate"] for r in panel["train"]])
    x_test = np.log([r["gdp_per_capita"] for r in panel["test"]])
    y_test = np.log([r["birth_rate"] for r in panel["test"]])
    train_fit, test_fit = _ols(x_train, y_train), _ols(x_test, y_test)
    if not train_fit or not test_fit:
        return framework.unavailable(
            "G3", "demographic transition", source_ids=source_ids,
            metric="log birth rate vs log GDP per capita elasticity",
            detail="held-out fit is not identified (too few countries or no "
                   "income variation)")
    point = _model_point()
    components: List[Dict[str, Any]] = []
    for mech in MECHANISMS:
        if mech in UNAVAILABLE:
            components.append({"mechanism": mech, "status": "unavailable",
                               "detail": UNAVAILABLE[mech]})
            continue
        elastic = _elasticity(mech, point, INCOME_STEP)
        tolerance = float(1.96 * test_fit["se"])
        sign_match = bool(np.sign(elastic) == np.sign(test_fit["slope"]))
        slope_gap = abs(float(elastic) - float(test_fit["slope"]))
        inside = bool(sign_match and slope_gap <= tolerance)
        components.append({
            "mechanism": mech,
            "status": "pass" if inside else "fail",
            "model_elasticity": elastic,
            "observed_test_slope": test_fit["slope"],
            "observed_train_slope": train_fit["slope"],
            "sign_match": sign_match,
            "tolerance_95ci": tolerance,
            "slope_gap": slope_gap,
            "detail": ("matches sign and slope within the held-out 95% CI"
                       if inside else
                       "sign matches but slope is outside the held-out 95% CI"
                       if sign_match else
                       "model elasticity has the opposite sign to the "
                       "held-out countries")})
    tested = [c for c in components if c["status"] != "unavailable"]
    status = "fail" if any(c["status"] == "fail" for c in tested) else (
        "pass" if tested else "unavailable")
    detail = ("; ".join(f"{c['mechanism']}: {c['detail']}" for c in components)
              + ". The model-side elasticity is measured in model units; "
              "there is no output-unit conversion to GDP per capita, so the "
              "magnitude gap is a unit-normalisation gap, not a tuned effect.")
    return framework.result(
        "G3", "demographic transition", status, source_ids=source_ids,
        metric="held-out country elasticity of log birth rate to log GDP pc",
        tolerance={"basis": "95% CI of the held-out slope",
                   "value": 1.96 * test_fit["se"],
                   "income_step": INCOME_STEP},
        observed={"year": panel["year"], "train": train_fit,
                  "test": test_fit,
                  "n_train": len(panel["train"]),
                  "n_test": len(panel["test"])},
        model={"operating_output_per_capita": point["output_per_capita"],
               "components": components},
        split={"by": "country_hash", "rule": "sha256(ISO3) mod 3 == 0 holds out",
               "salt": panel["split"]["salt"],
               "test_fold": panel["split"]["test_fold"],
               "year": panel["year"],
               "held_out_years": panel["held_out"]["excluded_windows"],
               "train": len(panel["train"]), "test": len(panel["test"])},
        slices=[
            {"source_id": data.BIRTH, "variable": "Birth rate",
             "years": [panel["year"], panel["year"]], "countries": "split:test"},
            {"source_id": data.WDI_GDP_CONST, "variable": "gdp_constant",
             "years": [panel["year"], panel["year"]], "countries": "split:test"},
            {"source_id": data.WDI_POP, "variable": "population",
             "years": [panel["year"], panel["year"]], "countries": "split:test"},
        ],
        detail=detail, suspected=(
            "income_reference=1.0 while model output per capita is ~1e-3, so "
            "the saturating income signal is nearly flat; no output-unit to "
            "GDP-per-capita conversion is declared"),
        components=components)


__all__ = ["run", "MECHANISMS", "UNAVAILABLE"]
