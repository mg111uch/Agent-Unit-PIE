"""G2 urban scaling: output and infrastructure exponents against population.

Observed: the H24 city layer, GHSL urban centres. `Y = a * population ** beta`
is fitted in logs for two outcomes -- downscaled GDP in PPP and road length in
km -- globally and for India, on a held-out city fold (a stable hash of the city
id, not a random split). Confidence intervals are bootstrap percentiles over the
held-out cities.

Engine: the `agglomeration` mechanism multiplies output by
`(population / initial population) ** agglomeration_exponent`, so total output
scales with population at `1 + exponent`. The gate simulates two city sizes
through the mechanism instead of reading the formula off the source.

The output series is a GHSL estimate, not a city account: it is marked `derived`
in the layer and the gate says so in its detail. Road length is reported next to
it, but it has no engine counterpart, so it cannot pass or fail the gate.
"""
from __future__ import annotations

from typing import Any, Dict, List

import numpy as np

from modules.simulators.popula_dyn.ext import packs, productivity
from modules.simulators.popula_dyn.ext.cities import table
from modules.simulators.popula_dyn.ext.gates import framework, splits

MIN_CITIES = 100
BOOTSTRAP = 1000
SEED = 0
SALT = "h24"
SOURCES = ("ghsl_ucdb_general", "ghsl_ucdb_socioeconomic",
           "ghsl_ucdb_infrastructure")
WHERE = ("boundary_type='urban_centre' AND population > 0 "
         "AND gdp_total_ppp > 0 AND road_km > 0")


def _elasticity(rows: List[Dict[str, Any]], field: str, rng
                ) -> Dict[str, Any]:
    x = np.log(np.asarray([r["population"] for r in rows], dtype=float))
    y = np.log(np.asarray([r[field] for r in rows], dtype=float))
    slope = float(np.polyfit(x, y, 1)[0])
    draws = []
    n = len(x)
    for _ in range(BOOTSTRAP):
        pick = rng.integers(0, n, n)
        draws.append(float(np.polyfit(x[pick], y[pick], 1)[0]))
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return {"n": n, "beta": round(slope, 4),
            "ci95": [round(float(lo), 4), round(float(hi), 4)],
            "sd": round(float(np.std(draws)), 4)}


def _engine() -> Dict[str, Any]:
    """Agglomeration beta at both pack anchors: urban (off) and futuristic (1)."""
    values = {}
    for name, adoption in (("urban", 0.0), ("futuristic", 1.0)):
        _cfg, params = packs.build(name, adoption)
        get = params if callable(params) else params.get

        def p(key: str, default: Any = None, _get=get) -> Any:
            return _get(key, default)

        mech = productivity.Productivity(
            {"productivity": {"mechanisms": ["agglomeration"]}}, p, 2,
            [1_000_000.0, 1_000_000.0])
        multiplier = mech.output_multiplier(np.asarray([1_000_000.0, 2_000_000.0]))
        values[name] = {
            "agglomeration_exponent": float(p("agglomeration_exponent", 0.0)),
            "beta_output": round(float(np.log(multiplier[1] / multiplier[0])
                                       / np.log(2.0)) + 1.0, 4)}
    low = min(v["beta_output"] for v in values.values())
    high = max(v["beta_output"] for v in values.values())
    return {"packs": values, "range": [low, high],
            "sizes": [1_000_000, 2_000_000]}


def _fold(rows: List[Dict[str, Any]], test: bool) -> List[Dict[str, Any]]:
    keep = [r for r in rows
            if (splits.fold(r["city_id"], k=splits.FOLDS, salt=SALT)
                == splits.TEST_FOLD) == test]
    return keep


def run(conn: Any = None) -> Dict[str, Any]:
    rows = table.rows(conn, where=WHERE)
    if len(rows) < MIN_CITIES:
        return framework.unavailable(
            "G2", "urban scaling", source_ids=list(SOURCES),
            metric="city output and infrastructure scaling exponents (beta)",
            detail=(f"the city layer has {len(rows)} urban centres with "
                    f"population, output and road length; {MIN_CITIES} are "
                    "needed"),
            split={"by": "city_hash", "test": None, "train": None})

    test = _fold(rows, True)
    train = _fold(rows, False)
    if len(test) < MIN_CITIES // 2:
        return framework.unavailable(
            "G2", "urban scaling", source_ids=list(SOURCES),
            metric="city output and infrastructure scaling exponents (beta)",
            detail=f"the held-out city fold has only {len(test)} cities",
            split={"by": "city_hash", "test": len(test), "train": len(train)})

    rng = np.random.default_rng(SEED)
    gdp = _elasticity(test, "gdp_total_ppp", rng)
    road = _elasticity(test, "road_km", rng)
    india = [r for r in test if r.get("country_iso3") == "IND"]
    india_gdp = (_elasticity(india, "gdp_total_ppp", rng)
                 if len(india) >= MIN_CITIES else None)
    engine = _engine()

    inside = bool(gdp["ci95"][0] <= engine["range"][1]
                  and gdp["ci95"][1] >= engine["range"][0])
    india_inside = bool(india_gdp is not None and india_gdp["ci95"][0]
                        <= engine["range"][1]
                        and india_gdp["ci95"][1] >= engine["range"][0])
    status = "pass" if inside else "fail"
    return framework.result(
        "G2", "urban scaling", status,
        source_ids=list(SOURCES),
        metric="output elasticity beta in Y = a * population^beta (GHSL urban "
               "centres, held-out city fold)",
        tolerance={"basis": "bootstrap 95% CI of the held-out output slope",
                   "bootstrap": BOOTSTRAP, "seed": SEED,
                   "test": "engine agglomeration beta range inside the CI"},
        observed={"output": gdp, "infrastructure": road,
                  "india_output": india_gdp, "output_truth": "derived",
                  "years": {"output_p": 2020, "population": 2025,
                            "road": 2024}},
        model=engine,
        split={"by": "city_hash",
               "rule": "sha256(h24:city_id) mod 3 == 0 holds out",
               "salt": SALT, "test_fold": splits.TEST_FOLD,
               "n_test": len(test), "n_train": len(train),
               "n_india_test": len(india)},
        detail=(f"held-out output beta {gdp['beta']:.3f} "
                f"[{gdp['ci95'][0]:.3f}, {gdp['ci95'][1]:.3f}] "
                f"(n={gdp['n']}); engine agglomeration beta "
                f"{engine['range'][0]:.3f}-{engine['range'][1]:.3f} "
                f"(urban {engine['packs']['urban']['beta_output']:.3f}, "
                f"futuristic {engine['packs']['futuristic']['beta_output']:.3f}). "
                + ("engine inside the CI" if inside else
                   "engine outside the CI; reported, not tuned")
                + (f". India beta {india_gdp['beta']:.3f} "
                   f"[{india_gdp['ci95'][0]:.3f}, {india_gdp['ci95'][1]:.3f}] "
                   f"(n={india_gdp['n']}), "
                   + ("engine inside" if india_inside else "engine outside")
                   if india_gdp else ". India fold too small")
                + f". Road beta {road['beta']:.3f} "
                  f"[{road['ci95'][0]:.3f}, {road['ci95'][1]:.3f}] has no "
                  "engine counterpart and is not scored. City output is a "
                  "GHSL downscaled PPP estimate, truth tier derived."),
        suspected=("the GHSL GDP is a downscaled raster sum, so the output "
                   "slope inherits the downscaling method, not city accounts; "
                   "road length is a 2024 snapshot against 2025 boundaries"),
        components={"plan": "global + India, output scored, road reported",
                    "min_cities": MIN_CITIES},
        slices=[
            {"source_id": "ghsl_ucdb_general", "variable": "GC_POP_TOT_2025",
             "years": [2025, 2025], "countries": "split:test"},
            {"source_id": "ghsl_ucdb_socioeconomic",
             "variable": "SC_GDP_SUM_2020", "years": [2020, 2020],
             "countries": "split:test"},
            {"source_id": "ghsl_ucdb_infrastructure",
             "variable": "IN_ROA_LEN_2024", "years": [2024, 2024],
             "countries": "split:test,india"},
        ])


__all__ = ["BOOTSTRAP", "MIN_CITIES", "SALT", "SEED", "SOURCES", "WHERE",
           "run"]
