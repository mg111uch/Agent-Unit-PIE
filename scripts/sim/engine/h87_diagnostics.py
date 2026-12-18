"""H87 Diagnosis III part 1: capital-dynamics diagnostics (analysis only).

G5 origins: vault-initialised K0 (national K/Y x proxy output) vs PWT IND
observed K/Y paths; model K/Y drift and implied investment share vs csh_i.
Urban-20: pack-calibration KY0 vs PWT median. Pre-registration:
system_devpt_reports/sim_twn/H87_preregistration.md (sha256 pinned in tests).
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any, Dict

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import initialize, packs  # noqa: E402
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import growth_accounting as ga  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import data, g5_backcast as g5  # noqa: E402

OUT = ROOT / "data/reports/h87_diagnostics.json"


def _pwt(panel):
    v = panel["variables"]
    ky = {y: v["rnna"]["IND"][y] / v["rgdpna"]["IND"][y]
          for y in v["rgdpna"].get("IND", {}) if y in v.get("rnna", {}).get("IND", {})}
    return ky, v.get("csh_i", {}).get("IND", {})


def _implied_share(K, Y, delta):
    K = np.asarray(K, float); Y = np.asarray(Y, float)
    if len(K) < 2:
        return None
    return float(np.mean((np.diff(K) + delta * K[:-1]) / Y[:-1]))


def _run(population, area, horizon, year):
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
    res = AggregateModel(cfg, params).run()
    return cfg, params, init, res


def main() -> int:
    panel = ga.panel()
    ky_obs, csh = _pwt(panel)
    report = data.backcast_report()
    pop = g5._population(data.delhi("population"))
    area = float((data.city("delhi_ua") or {}).get("area_km2") or 0)
    horizons: Dict[int, int] = {}
    for field in g5.FIELDS:
        for seg in (report.get("fields") or {}).get(field, {}).get("segments") or []:
            for origin in seg.get("cutoffs") or []:
                cut = int(origin["cutoff"])
                h = max(int(pt["year"]) - cut for pt in origin.get("points") or [])
                horizons[cut] = max(horizons.get(cut, 0), h)
    origins = []
    for cut in sorted(horizons):
        start = g5._start_year(pop, cut)
        if start is None:
            continue
        cfg, params, init, res = _run(pop[start], area, horizons[cut], year=start)
        srs = ga.engine_series(res)
        K = [srs["capital"]["engine"][y] for y in sorted(srs["capital"]["engine"])]
        Y = [srs["output"]["engine"][y] for y in sorted(srs["output"]["engine"])]
        delta = float((cfg.get("constraints") or {}).get("capital", {}).get("depreciation")
                      or params.get("capital_depreciation") or 0.05)
        end_year = start + horizons[cut]
        # Unit consistency: capital state is in vault units (init_capital),
        # output series is engine-scaled; rescale output levels to init Y0.
        y0_init = (init.get("variables") or {}).get("output", {}).get("value")
        yscale = (y0_init / Y[0]) if (y0_init and Y[0]) else 1.0
        Ylvl = [y * yscale for y in Y]
        origins.append({
            "cutoff": cut, "start_year": start, "horizon": horizons[cut],
            "init_refused": bool(init.get("refused")),
            "init_KY_ratio": init.get("capital_output_ratio"),
            "init_capital": (init.get("variables") or {}).get("capital", {}).get("value"),
            "init_output": y0_init,
            "model_KY0_series_units": K[0] / Y[0] if Y[0] else None,
            "model_KY0": K[0] / Ylvl[0] if Ylvl[0] else None,
            "model_KY_end": K[-1] / Ylvl[-1] if Ylvl[-1] else None,
            "model_implied_investment_share": _implied_share(K, Ylvl, delta),
            "depreciation": delta,
            "observed_KY_start": ky_obs.get(start),
            "observed_KY_end": ky_obs.get(end_year),
            "observed_csh_mean": float(np.mean([csh[y] for y in range(start, end_year + 1)
                                                 if y in csh])) if csh else None,
            "model_pc_growth": float(np.log((Y[-1] / pop.get(end_year, np.nan)) /
                                            (Y[0] / pop[start])) / horizons[cut])
            if horizons[cut] and end_year in pop else None,
        })
    # Urban-20 (pack calibration, no vault init)
    cfg, params = packs.build("urban")
    cfg = copy.deepcopy(cfg)
    cfg["horizon_years"], cfg["record_every_years"], cfg["scenarios"] = 20, 1, 1
    res20 = AggregateModel(cfg, params).run()
    s20 = ga.engine_series(res20)
    K20 = [s20["capital"]["engine"][y] for y in sorted(s20["capital"]["engine"])]
    Y20 = [s20["output"]["engine"][y] for y in sorted(s20["output"]["engine"])]
    ky_med = float(np.median([v for y, v in ky_obs.items() if 1990 <= y <= 2014]))
    out = {"origins": origins,
           "urban20": {"model_KY0": K20[0] / Y20[0], "model_KY_end": K20[-1] / Y20[-1],
                       "pack_capital_stock": (cfg.get("constraints") or {}).get("capital", {}).get("stock"),
                       "final_multiple": float(np.asarray(res20["final_multiple"])[0])},
           "pwt_IND_KY_median_1990_2014": ky_med,
           "pwt_IND_KY": {str(y): ky_obs[y] for y in sorted(ky_obs)},
           "manifest": {"panel": "ga.panel() PWT vault (pwt_110)", "backcast": "data.backcast_report()"}}
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print("origins:", len(origins))
    for o in origins:
        print(o["cutoff"], "KY0 model/obs:",
              None if not o["observed_KY_start"] else round(o["model_KY0"] / o["observed_KY_start"], 3),
              "KYend ratio:",
              None if not o["observed_KY_end"] else round(o["model_KY_end"] / o["observed_KY_end"], 3),
              "impl_s:", None if o["model_implied_investment_share"] is None
              else round(o["model_implied_investment_share"], 3),
              "csh:", None if o["observed_csh_mean"] is None else round(o["observed_csh_mean"], 3))
    print("urban20 KY0:", out["urban20"]["model_KY0"], "PWT median KY:", ky_med)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
