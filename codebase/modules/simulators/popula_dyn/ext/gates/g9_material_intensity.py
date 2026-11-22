"""G9 material intensity: engine dematerialization against held-out countries.

Observed: domestic material consumption per unit of real GDP from the Eurostat
material flow accounts (env_ac_mfa), 2013-2023, annual log decline per country,
held-out country fold.

Engine: the urban run's material demand over output, which follows the
`materials_intensity_decline` parameter. A decline rate outside the held-out
p10-p90 band fails.

The observed window starts after the H23 sourcing window (1990-2012), so the
gate never scores the years that set the parameter.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List

import numpy as np

from modules.simulators.popula_dyn.ext import packs
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
from modules.simulators.popula_dyn.ext.analysis import growth_accounting as ga
from modules.simulators.popula_dyn.ext.gates import data, framework, splits

START, END = 2013, 2023
HORIZON = END - START
MIN_YEARS = 5
MIN_COUNTRIES = 20


def _decline(series: Dict[int, float], gdp: Dict[int, float]
             ) -> Any:
    points = [(y, series[y] / gdp[y]) for y in sorted(series)
              if START <= y <= END and series[y] > 0 and gdp.get(y, 0) > 0]
    if len(points) < MIN_YEARS:
        return None
    x = np.array([p[0] for p in points], float)
    y = np.log(np.array([p[1] for p in points], float))
    return float(-np.polyfit(x, y, 1)[0])


def _observed() -> List[Dict[str, Any]]:
    from modules.data_vault.fetchers import materials_flows
    from modules.data_vault.store import VaultStore
    store = VaultStore()
    entry = store.source("eurostat_mfa")
    if not entry:
        return []
    doc = materials_flows.parse(store.root / entry["raw_path"])
    gdp = ga.panel()["variables"]["rgdpna"]
    rows: List[Dict[str, Any]] = []
    for geo, series in doc["materials"]["TOTAL"].items():
        code = doc["iso3"].get(geo)
        if not code or code not in gdp:
            continue
        rate = _decline(series, gdp[code])
        if rate is not None:
            rows.append({"code": code, "geo": geo, "decline": rate})
    return rows


def _engine() -> Dict[str, Any]:
    cfg, params = packs.build("urban")
    cfg = copy.deepcopy(cfg)
    cfg["horizon_years"] = HORIZON
    cfg["record_every_years"] = HORIZON
    cfg["scenarios"] = 1
    out = AggregateModel(cfg, params).run()
    demand = np.asarray(out["material_demand_trajectory"])[0]
    output = np.asarray(out["output_trajectory"])[0]
    if demand[0] <= 0 or output[0] <= 0 or demand[-1] <= 0:
        return {"status": "unavailable",
                "detail": "run has no positive material demand"}
    rate = float(-np.log((demand[-1] / output[-1])
                         / (demand[0] / output[0])) / HORIZON)
    return {"status": "ok", "decline": rate,
            "horizon": HORIZON,
            "circularity": float(np.mean(out["circularity_trajectory"][0][-1])),
            "final_multiple": float(out["final_multiple"][0])}


def run(conn: Any = None) -> Dict[str, Any]:
    rows = _observed()
    if len(rows) < MIN_COUNTRIES:
        return framework.unavailable(
            "G9", "material intensity trend", source_ids=["eurostat_mfa"],
            metric="DMC per unit of output, annual log decline 2013-2023",
            detail=(f"only {len(rows)} countries with a usable DMC/GDP series; "
                    f"{MIN_COUNTRIES} are needed"),
            slices=[{"source_id": "eurostat_mfa", "variable": "DMC",
                     "years": [START, END], "countries": "split:test"}])
    split = splits.country_split([r["code"] for r in rows])
    by_code = {r["code"]: r for r in rows}
    test = [by_code[c] for c in split["test"] if c in by_code]
    train = [by_code[c] for c in split["train"] if c in by_code]
    if len(test) < 8 or len(train) < 8:
        return framework.unavailable(
            "G9", "material intensity trend", source_ids=["eurostat_mfa"],
            metric="DMC per unit of output, annual log decline 2013-2023",
            detail="country fold leaves too few countries on one side")
    values = np.array([r["decline"] for r in test], float)
    band = {"n": int(values.size),
            "p10": float(np.percentile(values, 10)),
            "median": float(np.median(values)),
            "p90": float(np.percentile(values, 90))}
    engine = _engine()
    scored = engine.get("status") == "ok"
    inside = bool(scored and band["p10"] <= engine["decline"] <= band["p90"])
    status = ("pass" if inside else "fail") if scored else "unavailable"
    return framework.result(
        "G9", "material intensity trend", status,
        source_ids=["eurostat_mfa", data.PWT],
        metric="engine dematerialization vs held-out country DMC per GDP trend",
        tolerance={"basis": "held-out country p10-p90",
                   "quantiles": [10, 50, 90], "period": [START, END]},
        observed={"band": band, "period": [START, END],
                  "n_test": len(test), "n_train": len(train)},
        model=engine,
        split={"by": "country_hash",
               "rule": "sha256(ISO3) mod 3 == 0 holds out",
               "salt": split["salt"], "test_fold": split["test_fold"],
               "period": [START, END], "n_test": len(test),
               "n_train": len(train)},
        detail=(f"observed DMC-per-GDP decline p10/median/p90 "
                f"{band['p10']:.2%}/{band['median']:.2%}/{band['p90']:.2%} "
                f"per year (n={band['n']}); engine "
                f"{engine.get('decline', float('nan')):.2%}/yr. "
                + ("engine trend is inside the held-out band"
                   if inside else
                   "engine trend is outside the held-out band; reported, "
                   "not tuned")),
        suspected=("the dematerialization rate is a sourced median from "
                   "1990-2012; the gate asks whether it still holds later"),
        slices=[
            {"source_id": "eurostat_mfa", "variable": "DMC",
             "years": [START, END], "countries": "split:test"},
            {"source_id": data.PWT, "variable": "rgdpna",
             "years": [START, END], "countries": "split:test"},
        ],
        units=("output",))


__all__ = ["HORIZON", "MIN_COUNTRIES", "START", "END", "run"]
