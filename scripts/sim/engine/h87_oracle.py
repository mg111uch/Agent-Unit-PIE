"""H87 Diagnosis III part 2: oracle-style bound on initial-capital change.

Analysis copies only (deepcopied configs, K0 scaled); engine untouched.
G5: per-capita MAPE (nsdp_per_capita field, gate-identical scoring) at
K0 scales {0.5, 1, 2, 3}. Urban: K0 rescaled to PWT median K/Y; per-capita
growth + final multiple vs baseline. Pre-registration: H87_preregistration.md.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import initialize, packs  # noqa: E402
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import growth_accounting as ga  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import data, g5_backcast as g5  # noqa: E402

OUT = ROOT / "data/reports/h87_oracle.json"


def _engine_path_scaled(population, area, horizon, year, k_scale):
    cfg, params = packs.build("urban")
    cfg = copy.deepcopy(cfg)
    cfg["horizon_years"] = int(horizon)
    cfg["record_every_years"] = 1
    cfg["scenarios"] = 1
    cfg.setdefault("population", {})["population"] = float(population)
    cfg["population"]["area_km2"] = float(area)
    cfg["population"]["mechanisms"] = list(g5.MECHANISMS)
    cfg["population"]["demography_mode"] = "scalar"
    init = initialize.init_from_vault(initialize.CITY, int(year))
    if not init["refused"]:
        cfg = initialize.apply_initial(cfg, init)
        cfg["population"]["mechanisms"] = list(g5.MECHANISMS)
        cfg["constraints"]["capital"]["stock"] = \
            float(cfg["constraints"]["capital"]["stock"]) * float(k_scale)
    out = AggregateModel(cfg, params).run()
    return {"output": np.asarray(out["multiple_trajectory"][0], float),
            "population": np.asarray(out["population_trajectory"][0], float)}


def _g5_percap_mape(k_scale: float) -> Dict[str, Any]:
    report = data.backcast_report()
    pop = g5._population(data.delhi("population"))
    area = float((data.city("delhi_ua") or {}).get("area_km2") or 0)
    conn = data.accounts_conn()
    try:
        deflator = g5.deflator_index(conn) or None
    finally:
        conn.close()
    field = "nsdp_per_capita"
    rows = data.delhi(field)
    by_year = {int(r["year"]): g5._deflate(float(r["value"]), int(r["year"]), deflator)
               for r in rows if r.get("value") is not None}
    body = (report.get("fields") or {}).get(field) or {}
    points = []
    for segment in body.get("segments") or []:
        for origin in segment.get("cutoffs") or []:
            cutoff = int(origin["cutoff"])
            if cutoff not in by_year:
                continue
            start = g5._start_year(pop, cutoff)
            if start is None:
                continue
            horizon = max(int(p["year"]) - cutoff for p in origin.get("points") or [])
            path = _engine_path_scaled(pop[start], area, horizon, start, k_scale)
            base_output, base_pop = float(path["output"][0]), float(path["population"][0])
            if base_output <= 0 or base_pop <= 0:
                continue
            for point in origin.get("points") or []:
                year = int(point["year"])
                observed = point.get("observed")
                if observed in (None, 0):
                    continue
                observed = g5._deflate(float(observed), year, deflator)
                h = year - cutoff
                ratio = ((path["output"][h] / base_output)
                         / (path["population"][h] / base_pop))
                points.append({"year": year, "observed": float(observed),
                               "engine": float(by_year[cutoff]) * float(ratio),
                               "cutoff": cutoff})
    mape = g5._mape([p["observed"] for p in points], [p["engine"] for p in points])
    return {"k_scale": k_scale, "n": len(points), "percap_mape": mape}


def _urban_run(k_scale_to_ky: Optional[float]) -> Dict[str, Any]:
    cfg, params = packs.build("urban")
    cfg = copy.deepcopy(cfg)
    cfg["horizon_years"], cfg["record_every_years"], cfg["scenarios"] = 20, 1, 1
    if k_scale_to_ky is not None:
        base = AggregateModel(copy.deepcopy(cfg), params).run()
        s0 = ga.engine_series(base)
        ky0 = s0["capital"]["engine"][0] / s0["output"]["engine"][0]
        f = k_scale_to_ky / ky0
        cfg["constraints"]["capital"]["stock"] = \
            float(cfg["constraints"]["capital"]["stock"]) * f
    res = AggregateModel(cfg, params).run()
    pop = np.asarray(res["population_trajectory"][0], float)
    out = np.asarray(res["output_trajectory"][0], float) \
        if "output_trajectory" in res else np.asarray(res["multiple_trajectory"][0], float)
    pc = (out / pop)
    return {"pc_growth_20y": float(np.log(pc[-1] / pc[0]) / 20),
            "final_multiple": float(np.asarray(res["final_multiple"])[0]),
            "KY0": float(ga.engine_series(res)["capital"]["engine"][0]
                         / ga.engine_series(res)["output"]["engine"][0])}


def main() -> int:
    scales = [0.5, 1.0, 2.0, 3.0]
    g5_res = [_g5_percap_mape(s) for s in scales]
    panel = ga.panel()
    v = panel["variables"]
    ky = {y: v["rnna"]["IND"][y] / v["rgdpna"]["IND"][y]
          for y in v["rgdpna"].get("IND", {}) if y in v.get("rnna", {}).get("IND", {})}
    ky_med = float(np.median([val for y, val in ky.items() if 1990 <= y <= 2014]))
    base = _urban_run(None)
    oracle = _urban_run(ky_med)
    ind_pc = None
    out = {"g5_oracle": g5_res, "urban_KY_median": ky_med,
           "urban_baseline": base, "urban_oracle": oracle,
           "manifest": {"scorer": "g5_backcast._score_field mirror (nsdp_per_capita, deflated)"}}
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    for r in g5_res:
        print("k_scale", r["k_scale"], "n", r["n"], "MAPE", r["percap_mape"])
    print("urban baseline pc_growth:", base["pc_growth_20y"], "KY0:", base["KY0"])
    print("urban oracle   pc_growth:", oracle["pc_growth_20y"], "KY0:", oracle["KY0"],
          "target KY:", ky_med)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
