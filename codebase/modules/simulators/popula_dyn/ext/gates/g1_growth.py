"""G1 growth frontier: engine multiples inside the observed country frontier.

Empirical windows are rolling `L`-year multiples of constant-price GDP. The
split is by window end year, so the test windows are later than the train
windows. The urban pack at adoption 0 is not tuned; it either lands inside the
test p10-p90 band or the gate fails.

    from modules.simulators.popula_dyn.ext.gates import g1_growth
    row = g1_growth.run(conn)
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List

import numpy as np

from modules.simulators.popula_dyn.ext import packs
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
from modules.simulators.popula_dyn.ext.gates import data, framework

HORIZONS = (20, 30, 50)
TRAIN_END = 2000
MIN_WINDOWS = 30


def _multiples(series: Dict[str, Dict[int, float]], length: int) -> List[Dict]:
    rows = []
    for code, by_year in series.items():
        for start, value in by_year.items():
            end = start + length
            later = by_year.get(end)
            if value and value > 0 and later and later > 0:
                rows.append({"country": code, "start": start, "end": end,
                             "multiple": later / value})
    return rows


def _summary(rows: List[Dict]) -> Dict[str, Any]:
    if not rows:
        return {"n": 0}
    values = np.asarray([r["multiple"] for r in rows], dtype=float)
    q = np.percentile(values, [10, 50, 90])
    return {"n": len(rows), "p10": float(q[0]), "median": float(q[1]),
            "p90": float(q[2]), "min": float(values.min()),
            "max": float(values.max())}


def _engine_multiple(horizon: int) -> float:
    cfg, params = packs.build("urban")
    cfg = copy.deepcopy(cfg)
    cfg["horizon_years"] = int(horizon)
    cfg["record_every_years"] = int(horizon)
    cfg["scenarios"] = 1
    run = AggregateModel(cfg, params).run()
    return float(run["final_multiple"][0])


def run(conn: Any = None, *, birth: Any = None) -> Dict[str, Any]:
    if conn is None:
        conn = data.accounts_conn()
    series = data.country_series(conn, "gdp_constant")
    if not series:
        return framework.unavailable(
            "G1", "growth frontier", source_ids=[data.WDI_GDP_CONST],
            metric="20/30/50-year GDP multiples",
            detail="no constant-price country GDP series in the accounts")
    observed, model, components = {}, {}, []
    for length in HORIZONS:
        rows = _multiples(series, length)
        train = [r for r in rows if r["end"] <= TRAIN_END]
        test = [r for r in rows if r["end"] > TRAIN_END]
        train_s, test_s = _summary(train), _summary(test)
        multi = _engine_multiple(length)
        band = test_s if test_s["n"] >= MIN_WINDOWS else train_s
        inside = bool(band.get("n") and
                      band["p10"] <= multi <= band["p90"])
        observed[str(length)] = {"train": train_s, "test": test_s,
                                 "full": _summary(rows)}
        model[str(length)] = multi
        components.append({"horizon": length, "engine_multiple": multi,
                           "test_band": [band.get("p10"), band.get("p90")],
                           "inside": inside, "basis": "test" if
                           test_s["n"] >= MIN_WINDOWS else "train"})
    city = data.delhi("gdp_nsdp")
    city_multiples = [r["multiple"] for r in
                      _multiples({"delhi": {r["year"]: r["value"]
                                            for r in city}}, 20)]
    status = ("pass" if all(c["inside"] for c in components)
              else "fail")
    years = sorted({y for s in series.values() for y in s})
    city_years = sorted({int(r["year"]) for r in city})
    slices = [
        {"source_id": data.WDI_GDP_CONST, "variable": "gdp_constant",
         "years": [years[0], years[-1]], "countries": "split:window_end"},
        {"source_id": data.DELHI, "variable": "gdp_nsdp",
         "years": [city_years[0], city_years[-1]], "countries": "delhi_ua"},
    ]
    detail = ("urban adoption 0 is inside the observed test band for every "
              "horizon" if status == "pass" else
              "urban adoption 0 is outside the observed test band for at "
              "least one horizon; reported, not tuned")
    return framework.result(
        "G1", "growth frontier", status,
        source_ids=[data.WDI_GDP_CONST, data.DELHI],
        metric="sustained 20/30/50-year GDP multiples",
        tolerance={"basis": "test p10-p90 of country windows",
                   "train_end_year": TRAIN_END},
        observed=observed, model=model,
        split={"by": "window end year", "train": f"<= {TRAIN_END}",
               "test": f"> {TRAIN_END}",
               "train_end_year": TRAIN_END},
        detail=detail, slices=slices,
        components={"horizons": components,
                    "delhi_20y_multiples": city_multiples,
                    "city_note": "Delhi GDP multiples are descriptive; the "
                                 "gate band is country-level."})


__all__ = ["run", "HORIZONS", "TRAIN_END"]
