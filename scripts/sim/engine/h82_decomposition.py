"""H82 Diagnosis II part 1: growth-accounting decomposition of the G5
per-capita error (analysis only — never imported by production code).

Observed side: PWT panel via growth_accounting.decomposition (IND,
income terciles, G8 test-fold median; periods 1990-2000/2000-2014/
1990-2014), per-capita adjusted with pop growth.
Model side: engine_decomposition of the urban pack (G7-style) plus
per-origin G5 engine runs decomposed over their horizons.
Writes data/reports/h82_decomposition.json and prints the gap table.
Pre-registration: system_devpt_reports/sim_twn/H82_preregistration.md
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import initialize, packs  # noqa: E402
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import growth_accounting as ga  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import data, g5_backcast as g5  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import splits  # noqa: E402

OUT = ROOT / "data/reports/h82_decomposition.json"
PERIODS = [(1990, 2000), (2000, 2014), (1990, 2014)]


def _pop_growth(panel_doc, code, start, end):
    pop = (panel_doc["variables"].get("pop") or {}).get(code, {})
    return ga._annual_log(pop.get(start), pop.get(end), end - start)


def _percap(row, panel_doc, code, start, end):
    """Per-capita component contributions from a decomposition row."""
    pg = _pop_growth(panel_doc, code, start, end)
    if row is None or pg is None:
        return None
    y_pc = row["output_growth"] - pg
    if abs(y_pc) < 1e-9:
        return None
    comps = {
        "capital": row["capital_growth"],
        "human": row["human_growth"],
        "labor_pc": row["labor_growth"] - pg,
        "tfp": row["tfp_growth"],
    }
    return {"code": code, "start": start, "end": end, "pop_growth": pg,
            "pc_growth": y_pc, **comps,
            "shares": {k: v / y_pc for k, v in comps.items()}}


def _median_row(rows, label):
    keys = ("capital", "human", "labor_pc", "tfp", "pc_growth")
    med = {k: float(np.median([r[k] for r in rows])) for k in keys if rows}
    return {"group": label, "n": len(rows), **med}


def observed(panel_doc):
    series = ga._series_by_code(panel_doc)
    codes = sorted(series["output"])
    out: Dict[str, Any] = {}
    # income terciles by 1990 rgdpna/pop
    inc = []
    for c in codes:
        g = (panel_doc["variables"].get("rgdpna") or {}).get(c, {}).get(1990)
        p = (panel_doc["variables"].get("pop") or {}).get(c, {}).get(1990)
        if g and p:
            inc.append((c, g / p))
    inc.sort(key=lambda t: t[1])
    n3 = len(inc) // 3
    groups = {
        "IND": ["IND"],
        "income_low": [c for c, _ in inc[:n3]],
        "income_mid": [c for c, _ in inc[n3:2 * n3]],
        "income_high": [c for c, _ in inc[2 * n3:]],
        "g8_test_fold": splits.country_split(codes)["test"],
    }
    for label, members in groups.items():
        out[label] = {}
        for (s, e) in PERIODS:
            rows = []
            for c in members:
                r = ga.decomposition(series, c, s, e)
                pc = _percap(r, panel_doc, c, s, e) if r else None
                if pc:
                    rows.append(pc)
            key = f"{s}-{e}"
            out[label][key] = (_median_row(rows, label) if label != "IND"
                               else (rows[0] if rows else None))
            if label == "IND":
                # sensitivity: alpha fixed at G7 train alpha 0.490
                ser2 = copy.deepcopy(series)
                ser2["labor_share"] = {"IND": {y: 0.51 for y in range(s, e + 1)}}
                r2 = ga.decomposition(ser2, "IND", s, e)
                out[label][key + "_alpha049"] = _percap(r2, panel_doc, "IND", s, e)
    return out


def _engine_run_full(population, area, horizon, year):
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
    return AggregateModel(cfg, params).run()


def _model_percap(row, result):
    pop = np.asarray(result["population_trajectory"][0], float)
    if len(pop) < 2 or pop[0] <= 0:
        return None
    horizon = len(pop) - 1
    pg = float(np.log(pop[-1] / pop[0]) / horizon) if horizon else 0.0
    y_pc = row["output_growth"] - pg
    if abs(y_pc) < 1e-9:
        return None
    comps = {"capital": row["capital_growth"], "human": row["human_growth"],
             "labor_pc": row["labor_growth"] - pg, "tfp": row["tfp_growth"]}
    return {"pc_growth": y_pc, "pop_growth": pg, **comps,
            "shares": {k: v / y_pc for k, v in comps.items()}}


def model_side(panel_doc):
    out: Dict[str, Any] = {}
    # G7-style urban run (alpha injected 0.490, as in g7._engine)
    cfg, params = packs.build("urban")
    cfg["horizon_years"], cfg["record_every_years"], cfg["scenarios"] = 20, 1, 1
    res = AggregateModel(cfg, params).run()
    series = ga.engine_series(res)
    series["labor_share"]["engine"] = {y: 0.51 for y in series["output"]["engine"]}
    row20 = ga.decomposition(series, "engine", 0, 20)
    out["urban20"] = _model_percap(row20, res) if row20 else None
    # H-CATCH sub-periods from the same run's series
    def sub(a, b):
        r = ga.decomposition(series, "engine", a, b)
        pg = float(np.log(res["population_trajectory"][0][b] /
                          res["population_trajectory"][0][a]) / (b - a))
        if not r:
            return None
        y_pc = r["output_growth"] - pg
        return {"tfp_share_pc": (r["tfp_growth"] / y_pc) if abs(y_pc) > 1e-9 else None,
                "tfp_growth": r["tfp_growth"], "pc_growth": y_pc}
    out["urban_0_5"] = sub(0, 5)
    out["urban_15_20"] = sub(15, 20)
    # G5 origins: full runs decomposed over each origin horizon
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
    origin_rows = []
    for cut in sorted(horizons):
        start = g5._start_year(pop, cut)
        if start is None:
            continue
        full = _engine_run_full(pop[start], area, horizons[cut], year=start)
        srs = ga.engine_series(full)
        r = ga.decomposition(srs, "engine", 0, horizons[cut])
        if r:
            pc = _model_percap(r, full)
            if pc:
                origin_rows.append({"cutoff": cut, "horizon": horizons[cut], **pc})
    out["g5_origins"] = origin_rows
    if origin_rows:
        keys = ("capital", "human", "labor_pc", "tfp", "pc_growth")
        out["g5_origins_mean"] = {k: float(np.mean([r[k] for r in origin_rows]))
                                 for k in keys}
    return out


def main() -> int:
    doc = ga.panel()
    obs = observed(doc)
    mod = model_side(doc)
    ind = (obs.get("IND") or {}).get("1990-2014") or {}
    gaps = {}
    for label, mrow in (("urban20", mod.get("urban20")),
                        ("g5_origins_mean", mod.get("g5_origins_mean"))):
        if mrow and ind:
            g = {}
            for k in ("capital", "human", "labor_pc", "tfp"):
                g[k] = mrow[k] - ind[k]
            tot = sum(abs(v) for v in g.values())
            g["pc_gap"] = mrow["pc_growth"] - ind["pc_growth"]
            g["shares_of_abs_gap"] = {k: (v / tot if tot else 0.0)
                                      for k, v in g.items() if k != "pc_gap"}
            gaps[label] = g
    result = {"observed": obs, "model": mod, "gaps_vs_IND_1990_2014": gaps,
              "manifest": {"source_id": "pwt_110", "source_path": doc.get("path")}}
    OUT.write_text(json.dumps(result, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"gaps": gaps,
                      "urban_sub": {"0_5": mod.get("urban_0_5"),
                                    "15_20": mod.get("urban_15_20")},
                      "ind_pc": {k: ind.get(k) for k in ("pc_growth", "capital", "tfp")}},
                     indent=1, default=str)[:3000])
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
