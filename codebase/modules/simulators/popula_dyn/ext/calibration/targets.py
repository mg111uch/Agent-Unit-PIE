"""Calibration targets from country panels on free data slices (H26 task 2).

A slice is **free** when neither a sourced prior nor a gate uses it. The
sourcing windows end in 2012 for the resource-intensities and in 2015-2024 for
the rate parameters; the gates start in 2013. The windows below are earlier:

* growth multiple 1970-1990 -- PWT ``rgdpna`` (G7 uses 1990-2014, G9 2013-2023)
* investment share 1970-1989 -- PWT ``csh_i`` (sourcing uses 2015-2023)
* capital-output 1970-1989 -- PWT ``rnna`` (G4 uses 2014, G7 1990-2014)
* population growth 1970-1990 -- WDI population (G3 uses 2019)

Blocked, and reported as such instead of substituted:

* energy intensity -- WDI ``energy_use_pc`` starts in 1990, which is the
  sourcing window and then the G6 gate window; no free year exists;
* material intensity -- Eurostat DMC 1990-2012 is sourcing and 2013-2023 is G9.

Factor shares are a **prior**, not a target: ``labsh`` 2015-2023 already set
`wage_share`, so re-using it as a target would score the prior against itself.

    from modules.simulators.popula_dyn.ext.calibration import targets
    doc = targets.targets()
"""
from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Mapping, Optional

import numpy as np

VERSION = "h26-v1"
START, END = 1970, 1990
WINDOW = list(range(START, END))
TARGETS = ("growth_multiple", "investment_share", "capital_output",
           "population_growth")

#: H31 adds five targets for core_v2, kept separate so H26 reports and its
#: four-target emulator contract are unchanged.
CORE_V2_TARGETS = TARGETS + ("human_capital_growth", "death_rate",
                             "employment_rate", "implied_depreciation",
                             "tfp_growth")
#: one row per target: source, variable, years and why it is free
SLICES = (
    {"target": "growth_multiple", "source_id": "pwt_110",
     "variable": "rgdpna", "years": [START, END],
     "free_because": "G7 uses 1990-2014 and G9 2013-2023"},
    {"target": "investment_share", "source_id": "pwt_110",
     "variable": "csh_i", "years": [START, END - 1],
     "free_because": "sourcing uses 2015-2023"},
    {"target": "capital_output", "source_id": "pwt_110",
     "variable": "rnna", "years": [START, END - 1],
     "free_because": "G4 uses 2014 and G7 1990-2014"},
    {"target": "population_growth", "source_id": "wdi_sp_pop_totl",
     "variable": "population", "years": [START, END],
     "free_because": "G3 uses 2019"},
)

#: H31-only free slices. H26's four-target contract is left untouched.
CORE_V2_SLICES = (
    {"target": "human_capital_growth", "source_id": "pwt_110",
     "variable": "hc", "years": [START, END - 1],
     "free_because": "G7 uses 1990-2014; no prior uses hc"},
    {"target": "death_rate", "source_id": "wdi_sp_dyn_cdrt_in",
     "variable": "death_rate", "years": [START, END - 1],
     "free_because": "sourcing uses 2020-2024; no gate uses 1970-1989"},
    {"target": "employment_rate", "source_id": "pwt_110",
     "variable": "emp", "years": [START, END - 1],
     "free_because": "G7 uses 1990-2014; WDI population 1970-1990 is free"},
    {"target": "implied_depreciation", "source_id": "derived:pwt_110",
     "variable": "investment_share*rgdpna/rnna - capital growth",
     "years": [START, END - 1],
     "free_because": "derived from the three free PWT slices above"},
    {"target": "tfp_growth", "source_id": "pwt_110",
     "variable": "rtfpna", "years": [START, END - 1],
     "free_because": "G7 uses 1990-2014; no prior uses rtfpna"},
)
BLOCKED = (
    {"target": "energy_intensity", "source_id": "wdi_eg_use_pcap_kg_oe",
     "reason": "WDI energy use per capita starts in 1990, inside the sourcing "
               "window; G6 then covers 2013-2024, leaving no free year"},
    {"target": "material_intensity", "source_id": "eurostat_mfa",
     "reason": "the DMC 1990-2012 window is sourcing and 2013-2023 is G9; no "
               "free year exists"},
    {"target": "factor_shares", "source_id": "pwt_110",
     "reason": "labsh 2015-2023 already set the `wage_share` prior; re-using it "
               "as a target would score the prior against itself"},
)
_PER_GROUP = 3


def connect(conn: Optional[sqlite3.Connection] = None) -> sqlite3.Connection:
    from modules.simulators.popula_dyn.ext.earth import accounts
    return conn or accounts.connect(accounts.db_path())


def _income(conn: sqlite3.Connection) -> Dict[str, str]:
    return {str(r["code"]): (r["income"] or "unknown")
            for r in conn.execute("SELECT code, income FROM country")}


def instances(conn: Optional[sqlite3.Connection] = None, *,
              per_group: int = _PER_GROUP) -> List[Dict[str, Any]]:
    """Countries with complete 1970-1990 panels, spread across income groups."""
    from modules.simulators.popula_dyn.ext.earth import accounts

    conn = connect(conn)
    need = ("real_gdp_pwt", "capital_stock", "investment_share", "population")
    series = {name: accounts.series(conn, name) for name in need}
    income = _income(conn)
    complete = []
    for code, by_year in series["real_gdp_pwt"].items():
        if code not in income:
            continue
        if all(code in series[name] and
               all(y in series[name][code] for y in (START, END))
               for name in need):
            complete.append(code)
    complete.sort()
    groups: Dict[str, List[str]] = {}
    for code in complete:
        groups.setdefault(income[code], []).append(code)
    chosen: List[Dict[str, Any]] = []
    for label in sorted(groups):
        members = groups[label]
        step = max(len(members) // per_group, 1)
        for code in members[::step][:per_group]:
            chosen.append({"code": code, "income": label,
                           "start": START, "end": END})
    return chosen


def _mean(values: List[float]) -> Optional[float]:
    values = [v for v in values if v is not None and np.isfinite(v)]
    return float(np.mean(values)) if values else None


def observed(conn: Optional[sqlite3.Connection] = None,
             rows: Optional[List[Dict[str, Any]]] = None
             ) -> Dict[str, Any]:
    """Per-instance observed targets and their cross-instance summary."""
    from modules.simulators.popula_dyn.ext.earth import accounts

    conn = connect(conn)
    rows = rows or instances(conn)
    series = {name: accounts.series(conn, name) for name in
              ("real_gdp_pwt", "capital_stock", "investment_share",
               "population", "death_rate")}
    from modules.simulators.popula_dyn.ext.analysis import growth_accounting as ga
    variables = ga.panel().get("variables") or {}
    hc = variables.get("hc") or {}
    emp = variables.get("emp") or {}
    rtfp = variables.get("rtfpna") or {}
    death = series.get("death_rate") or {}  # {code: {year: per-1000 rate}}
    out: Dict[str, Any] = {}
    for row in rows:
        code = row["code"]
        gdp = series["real_gdp_pwt"].get(code) or {}
        cap = series["capital_stock"].get(code) or {}
        inv = series["investment_share"].get(code) or {}
        pop = series["population"].get(code) or {}
        if not all(y in gdp for y in (START, END)):
            continue
        ky = [cap[y] / gdp[y] for y in WINDOW
              if y in cap and y in gdp and gdp[y]]
        out[code] = {
            "income": row["income"],
            "growth_multiple": gdp[END] / gdp[START],
            "investment_share": _mean([inv[y] for y in WINDOW if y in inv]),
            "capital_output": _mean(ky),
            "population_growth": pop[END] / pop[START],
            "human_capital_growth": (
                (hc.get(code) or {}).get(END - 1, 0.0)
                / (hc.get(code) or {}).get(START, float("nan"))),
            "death_rate": _mean([
                (death.get(code) or {}).get(y, 0.0) / 1000.0
                for y in WINDOW
                if (death.get(code) or {}).get(y)]),
            "employment_rate": _mean([
                (emp.get(code) or {}).get(y, 0.0) * 1e6 / pop[y]
                for y in WINDOW
                if y in pop and pop[y] and (emp.get(code) or {}).get(y)]),
            "implied_depreciation": _mean([
                inv[y] - (cap[y + 1] - cap[y]) / cap[y]
                for y in WINDOW
                if y in inv and y in gdp and y in cap and y + 1 in cap
                and cap[y] and gdp[y]
                and (inv[y] - (cap[y + 1] - cap[y]) / cap[y]) > 0]),
            "tfp_growth": (
                (((rtfp.get(code) or {}).get(END - 1, 0.0)
                  / (rtfp.get(code) or {}).get(START, float("nan")))
                 ** (1.0 / (END - START - 1)) - 1.0)
                if (rtfp.get(code) or {}).get(START, 0) > 0
                and (rtfp.get(code) or {}).get(END - 1, 0) > 0
                else None),
        }
    summary = {}
    for name in TARGETS:
        values = [r[name] for r in out.values()
                  if r.get(name) and np.isfinite(r[name]) and r[name] > 0]
        logs = [float(np.log(v)) for v in values if v and v > 0]
        summary[name] = {
            "n": len(values),
            "median": round(float(np.median(values)), 4) if values else None,
            "log_mad": round(float(np.median(np.abs(
                np.asarray(logs) - np.median(logs)))), 4) if logs else None,
        }
    return {"instances": out, "summary": summary}


def targets(conn: Optional[sqlite3.Connection] = None) -> Dict[str, Any]:
    conn = connect(conn)
    rows = instances(conn)
    obs = observed(conn, rows)
    return {
        "version": VERSION, "window": [START, END],
        "instances": rows,
        "observed": obs["instances"], "summary": obs["summary"],
        "slices": [dict(s) for s in SLICES],
        "blocked": [dict(b) for b in BLOCKED],
        "rule": ("a free slice is one no sourced prior and no gate uses; the "
                 "sourcing windows end in 2012/2015-2024 and gates start in "
                 "2013"),
    }


__all__ = ["BLOCKED", "END", "SLICES", "START", "TARGETS", "VERSION",
           "WINDOW", "connect", "instances", "observed", "targets"]
