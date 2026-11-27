"""G6 world materials and energy: engine stocks against the H19 accounts.

Energy is compared as a growth rate: the urban engine's energy stock CAGR over
50 years against observed country energy-use CAGRs (p10-p90). The closed-Earth
energy check from H19 is replayed so a binding year is on the record.

Materials cannot be scored: no manifest source carries global material
extraction or use, and the H19 materials balance is `missing`. The component is
`unavailable`, never zero and never a pass.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List

import numpy as np

from modules.simulators.popula_dyn.ext import initialize, packs
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
from modules.simulators.popula_dyn.ext.earth import accounts, closed
from modules.simulators.popula_dyn.ext.gates import data, framework

HORIZON = 11
START, END = 2013, 2024
MIN_YEARS = 5
GROWTH = 0.02
QUANTILES = (10, 50, 90)


def _cagr(first: float, last: float, years: int) -> float:
    if first <= 0 or last <= 0 or years <= 0:
        raise ValueError("CAGR needs positive endpoints")
    return float((last / first) ** (1.0 / years) - 1.0)


def _country_cagrs(series: Dict[str, Dict[int, float]]) -> List[float]:
    out = []
    for by_year in series.values():
        years = sorted(y for y, v in by_year.items() if v and v > 0
                       and START <= y <= END)
        if len(years) >= 2 and years[-1] - years[0] >= MIN_YEARS:
            out.append(_cagr(by_year[years[0]], by_year[years[-1]],
                             years[-1] - years[0]))
    return out


def _engine_energy() -> Dict[str, Any]:
    cfg, params = packs.build("urban")
    cfg = copy.deepcopy(cfg)
    init = initialize.init_from_vault(initialize.CITY, START)
    if not init["refused"]:
        cfg = initialize.apply_initial(cfg, init)
    cfg["horizon_years"] = HORIZON
    cfg["record_every_years"] = 5
    cfg["scenarios"] = 1
    model = AggregateModel(cfg, params)
    initial = float(model.constraints["energy"].stock)
    out = model.run()
    final = float(np.asarray(model.state["energy"]).ravel()[0])
    return {"initial": initial, "final": final,
            "cagr": _cagr(initial, final, HORIZON),
            "final_multiple": float(out["final_multiple"][0])}


def run(conn: Any = None) -> Dict[str, Any]:
    if conn is None:
        conn = data.accounts_conn()
    world = {y: v for y, v in data.world_energy_years(conn).items()
             if START <= y <= END}
    series = accounts.series(conn, "energy_use_total")
    if not world:
        return framework.unavailable(
            "G6", "world materials and energy", source_ids=[data.WDI_ENERGY],
            metric="energy stock CAGR", detail="no world energy-use series")
    first, last = min(world), max(world)
    observed_cagr = _cagr(world[first], world[last], last - first)
    country = _country_cagrs(series)
    quantile = (np.percentile(country, QUANTILES) if len(country) >= 2
                else np.array([np.nan, np.nan, np.nan]))
    engine = _engine_energy()
    band = {"n": len(country), "p10": float(quantile[0]),
            "median": float(quantile[1]), "p90": float(quantile[2])}
    inside = band["p10"] <= engine["cagr"] <= band["p90"]
    components = [{
        "name": "energy", "status": "pass" if inside else "fail",
        "model": engine, "observed": {"world": observed_cagr,
                                       "years": [first, last],
                                       "countries": band},
        "tolerance": [band["p10"], band["p90"]],
        "detail": ("engine energy CAGR is inside the observed country "
                   "p10-p90 band" if inside else
                   "engine energy CAGR is outside the observed country "
                   "p10-p90 band; reported, not tuned")}]

    nodes = closed.build_nodes(conn, closed_year(conn))
    scenario = closed.run(nodes, growth=GROWTH, years=HORIZON)
    components.append({
        "name": "closed_earth", "status": "descriptive",
        "observed": {"first_binding_year": scenario.get("first_binding_year"),
                     "binding": scenario.get("binding")},
        "model": {"pack": "urban", "energy_cagr": engine["cagr"]},
        "detail": "H19 closed Earth fixes supply; the engine grows an energy "
                  "stock, so the two are compared descriptively and this row "
                  "does not decide the gate"})
    components.append({
        "name": "materials", "status": "unavailable",
        "detail": "no manifest source for global material extraction or use; "
                  "the H19 materials balance is missing, so no gate can be "
                  "scored"})
    scored = [c for c in components if c["status"] in ("pass", "fail")]
    status = "fail" if any(c["status"] == "fail" for c in scored) else (
        "pass" if scored else "unavailable")
    detail = ("; ".join(f"{c['name']}: {c['status']} "
                        f"({c['detail']})" for c in components))
    return framework.result(
        "G6", "world materials and energy", status,
        source_ids=[data.WDI_ENERGY],
        metric="engine energy stock CAGR vs observed country energy-use CAGR",
        tolerance={"basis": "observed country CAGR p10-p90",
                   "quantiles": list(QUANTILES)},
        observed={"world_cagr": observed_cagr, "world_years": [first, last],
                  "country_band": band},
        model=engine,
        split={"by": "country", "train": "all observed countries",
               "test": "none; the comparison is descriptive",
               "initialization": "observed Delhi start state (H21 task 3)"},
        slices=[
            {"source_id": data.WDI_ENERGY, "variable": "energy_use_total",
             "years": [START, END], "countries": "all"},
            {"source_id": data.WDI_ENERGY, "variable": "energy_use_pc",
             "years": [START, END], "countries": "split:init"},
        ],
        units=("energy",),
        detail=detail + ". The energy start stock is the observed value "
                "(H21 task 3), so the comparison tests the growth path, not the "
                "level; materials stay unavailable.", suspected=(
            "energy capital is built as energy_capex_share x output, so the "
            "energy stock compounds with output and is not tied to final "
            "energy service demand"),
        components=components)


def closed_year(conn) -> int:
    row = conn.execute("SELECT value FROM meta WHERE key='anchor_year'"
                       ).fetchone() if _has_meta(conn) else None
    return int(row["value"]) if row else 2023


def _has_meta(conn) -> bool:
    return bool(conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='meta'"
    ).fetchone())


__all__ = ["run", "HORIZON", "GROWTH", "closed_year"]
