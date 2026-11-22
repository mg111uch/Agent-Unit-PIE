"""G7 growth accounting: engine capital/TFP shares against held-out countries.

Observed: the H22 identity on the PWT panel, 1990-2014, per country. The years
are outside every H18 PWT sourcing window (2015-2023), so the ledger is clean.

Engine: the urban pack calibration, horizon 20. Only dimensionless shares are
compared, so the engine level does not enter; the observed-start run is not used
because the unanchored materials constraint dominates it (H21 finding, H23).
The capital share `alpha` used for the engine decomposition is the median of the
train-fold countries, so the engine residual is computed with the same weight as
the data and is not free to choose its own.

A share outside the held-out p10-p90 band fails the gate. A run that cannot be
decomposed (non-positive output growth) is reported as `unavailable` with the
reason; it is never rewritten as a pass.
"""
from __future__ import annotations

from typing import Any, Dict, List

import numpy as np

from modules.simulators.popula_dyn.ext import packs
from modules.simulators.popula_dyn.ext.analysis import growth_accounting as ga
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
from modules.simulators.popula_dyn.ext.gates import data, framework, splits

HORIZON = 20
START, END = ga.GATE_PERIOD
MIN_COUNTRIES = 60


def _engine(alpha: float) -> Dict[str, Any]:
    cfg, params = packs.build("urban")
    cfg["horizon_years"] = HORIZON
    cfg["record_every_years"] = 1
    cfg["scenarios"] = 1
    out = AggregateModel(cfg, params).run()
    series = ga.engine_series(out)
    series["labor_share"]["engine"] = {y: 1.0 - alpha
                                      for y in series["output"]["engine"]}
    row = ga.decomposition(series, "engine", 0, HORIZON)
    return {"row": row, "config": cfg, "result": out,
            "initialization": "urban pack calibration (shares only)"}


def run(conn=None) -> Dict[str, Any]:
    doc = ga.panel()
    rows = ga.table(doc, START, END)
    if len(rows) < MIN_COUNTRIES:
        return framework.unavailable(
            "G7", "growth accounting", source_ids=[data.PWT],
            metric="capital and TFP shares of growth 1990-2014",
            detail=f"only {len(rows)} country decompositions in the PWT panel",
            slices=[{"source_id": data.PWT, "variable": "rgdpna,rnna,emp,hc,"
                                                         "labsh,rtfpna",
                     "years": [START, END], "countries": "split:test"}])
    split = splits.country_split([r["code"] for r in rows])
    by_code = {r["code"]: r for r in rows}
    test = [by_code[c] for c in split["test"] if c in by_code]
    train = [by_code[c] for c in split["train"] if c in by_code]
    if len(test) < 10 or len(train) < 10:
        return framework.unavailable(
            "G7", "growth accounting", source_ids=[data.PWT],
            metric="capital and TFP shares of growth 1990-2014",
            detail="country fold leaves too few countries on one side")
    alpha = float(np.median([r["alpha"] for r in train]))
    engine = _engine(alpha)
    row = engine["row"]
    bands = {
        "capital_share": ga.quantiles(test, "capital_share"),
        "tfp_share": ga.quantiles(test, "tfp_share"),
    }
    components: List[Dict[str, Any]] = []
    scored = bool(row and row.get("output_growth", 0) > 0)
    for key in ("capital_share", "tfp_share"):
        band = bands[key]
        if not scored:
            components.append({"name": key, "status": "unavailable",
                               "observed": band,
                               "detail": "engine run has no positive output "
                                         "growth to decompose"})
            continue
        model = float(row[key])
        inside = band["p10"] <= model <= band["p90"]
        components.append({"name": key,
                           "status": "pass" if inside else "fail",
                           "model": model, "observed": band,
                           "tolerance": [band["p10"], band["p90"]],
                           "detail": ("inside the held-out p10-p90 band"
                                      if inside else
                                      "outside the held-out p10-p90 band")})
    if any(c["status"] == "fail" for c in components):
        status = "fail"
    elif all(c["status"] == "pass" for c in components):
        status = "pass"
    else:
        status = "unavailable"
    detail = "; ".join(f"{c['name']}: {c['status']}" for c in components)
    detail += (f". Engine run: {engine['initialization']}, {HORIZON} years, "
               f"alpha={alpha:.3f} from the train fold; observed 1990-2014, "
               f"n_test={len(test)}, n_train={len(train)}.")
    return framework.result(
        "G7", "growth accounting", status, source_ids=[data.PWT],
        metric="engine capital and TFP shares of growth vs held-out countries",
        tolerance={"basis": "held-out country p10-p90",
                   "quantiles": [10, 50, 90], "period": [START, END]},
        observed={"capital_share": bands["capital_share"],
                  "tfp_share": bands["tfp_share"],
                  "tfp_growth": ga.quantiles(test, "tfp_growth"),
                  "output_growth": ga.quantiles(test, "output_growth"),
                  "period": [START, END], "n_test": len(test),
                  "n_train": len(train)},
        model={"alpha": alpha, "engine": row,
               "initialization": engine["initialization"],
               "horizon": HORIZON},
        split={"by": "country_hash", "rule": "sha256(ISO3) mod 3 == 0 holds out",
               "salt": split["salt"], "test_fold": split["test_fold"],
               "period": [START, END], "n_test": len(test),
               "n_train": len(train)},
        detail=detail,
        suspected=("the engine has no separate TFP state before H22; the "
                   "residual is what the productivity mechanisms leave over"),
        slices=[{"source_id": data.PWT,
                 "variable": "rgdpna,rnna,emp,hc,labsh,rtfpna",
                 "years": [START, END], "countries": "split:test"}],
        units=("output", "capital"),
        components=components)


__all__ = ["HORIZON", "MIN_COUNTRIES", "START", "END", "run"]
