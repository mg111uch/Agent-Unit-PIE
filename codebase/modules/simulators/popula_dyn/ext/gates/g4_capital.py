"""G4 capital-output and savings: engine shares against a held-out country panel.

Both scored components are flow ratios, so no unit conversion is needed to
compare them: the engine reinvests `capital_reinvest_rate` of output and saves
`savings_rate` of output, and WDI reports gross capital formation and gross
savings as shares of GDP.

H21 split rules:

* `capital_reinvest_rate` was sourced from PWT `csh_i`, 2015-2023 (H18). This
  gate therefore uses WDI gross capital formation on years up to 2014 and a
  held-out country fold, so the sourcing slice and the gate slice are disjoint.
* `savings_rate` was sourced from WDI `NY.GNS.ICTR.ZS`, 2015-2024. The gate uses
  the same indicator family in current US$ up to 2014; the years are disjoint.
* The capital-output ratio is reported but not scored: the run is initialized
  from the same observed national K/Y (H21 task 3), so the comparison is an
  identity rather than a test.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np

from modules.simulators.popula_dyn.ext import initialize, packs
from modules.simulators.popula_dyn.ext.earth import accounts
from modules.simulators.popula_dyn.ext.gates import data, framework, splits

MIN_COUNTRIES = 100
QUANTILES = (10, 50, 90)
#: years at or before this are held out from every H18 sourcing window
GATE_LAST_YEAR = 2014
SOURCING_WINDOWS = ((2015, 2024),)


def _latest(series: Dict[str, Dict[int, float]], *, maximum: int,
            minimum: int = MIN_COUNTRIES) -> Tuple[Any, Dict[int, int]]:
    years: Dict[int, int] = {}
    for by_year in series.values():
        for year, value in by_year.items():
            if value is not None and value > 0 and year <= maximum:
                years[year] = years.get(year, 0) + 1
    usable = [y for y, n in years.items() if n >= minimum]
    return (max(usable) if usable else None), years


def _band(values: List[float]) -> Dict[str, Any]:
    arr = np.asarray([v for v in values if v is not None and v > 0], float)
    if arr.size < 2:
        return {"n": int(arr.size)}
    q = np.percentile(arr, QUANTILES)
    return {"n": int(arr.size), "p10": float(q[0]), "median": float(q[1]),
            "p90": float(q[2])}


def _share(series: Dict[str, Dict[int, float]],
           gdp: Dict[str, Dict[int, float]]) -> Dict[str, Dict[int, float]]:
    return {code: {y: v / gdp[code][y] for y, v in by_year.items()
                   if y in gdp.get(code, {}) and gdp[code][y] and v is not None}
            for code, by_year in series.items()}


def _held_out_band(series: Dict[str, Dict[int, float]], *, maximum: int
                   ) -> Tuple[Any, Dict[str, Any], Dict[str, Any]]:
    year, _ = _latest(series, maximum=maximum)
    if year is None:
        return None, {}, {}
    rows = {c: s[year] for c, s in series.items() if year in s}
    split = splits.country_split(rows)
    test = [rows[c] for c in split["test"] if c in rows]
    return year, _band(test), split


def _engine() -> Dict[str, Any]:
    cfg, params = packs.build("urban")
    init = initialize.init_from_vault(initialize.CITY, initialize.DEFAULT_YEAR)
    cfg = initialize.apply_initial(cfg, init)
    output = float(cfg["initial_demand"])  # apply_initial set it from the vault
    merged = {**dict(cfg.get("params") or {}), **dict(params or {})}
    capital = float((cfg["constraints"].get("capital") or {}).get("stock", 0.0))
    return {"capital_output": capital / max(output, 1e-12),
            "investment_share": float(merged.get("capital_reinvest_rate", 0.23)),
            "savings_rate": float(merged.get("savings_rate", 0.22)),
            "initialization": init.get("region") and f"{init['region']} "
                              f"{init['year']}"}


def _component(name: str, model: float, band: Dict[str, Any]) -> Dict[str, Any]:
    if not band.get("n"):
        return {"name": name, "status": "unavailable",
                "detail": "no observed band"}
    inside = band["p10"] <= model <= band["p90"]
    return {"name": name, "status": "pass" if inside else "fail",
            "model": model, "observed": band,
            "tolerance": [band["p10"], band["p90"]],
            "detail": ("engine value is inside the held-out p10-p90 band"
                       if inside else
                       "engine value is outside the held-out p10-p90 band")}


def run(conn=None) -> Dict[str, Any]:
    if conn is None:
        conn = data.accounts_conn()
    gdp_current = accounts.series(conn, "gdp_current")
    investment = _share(accounts.series(conn, "investment"), gdp_current)
    savings = _share(accounts.series(conn, "savings"), gdp_current)
    capital = accounts.series(conn, "capital_stock")
    real_gdp = accounts.series(conn, "real_gdp_pwt")
    engine = _engine()
    source_ids = [data.PWT, data.WDI_INVEST, data.WDI_SAVINGS,
                  data.WDI_GDP_CURRENT]
    components: List[Dict[str, Any]] = []

    inv_year, inv_band, inv_split = _held_out_band(investment,
                                                   maximum=GATE_LAST_YEAR)
    components.append(_component("investment_share",
                                 engine["investment_share"], inv_band))

    sav_year, sav_band, sav_split = _held_out_band(savings,
                                                   maximum=GATE_LAST_YEAR)
    components.append(_component("savings_rate", engine["savings_rate"],
                                 sav_band))

    cap_year = None
    cap_band: Dict[str, Any] = {}
    latest = [y for c, s in capital.items() for y in s
              if y <= GATE_LAST_YEAR and (real_gdp.get(c) or {}).get(y)]
    if latest:
        cap_year = max(latest)
        cap_band = _band([s[cap_year] / real_gdp[c][cap_year]
                          for c, s in capital.items()
                          if cap_year in s and (real_gdp.get(c) or {}).get(
                              cap_year)])
    tested = [c for c in components if c["status"] != "unavailable"]
    status = "fail" if any(c["status"] == "fail" for c in tested) else (
        "pass" if tested else "unavailable")
    detail = ("; ".join(f"{c['name']}: {c['status']} ({c['detail']})"
                        for c in components)
              + f". Capital-output is {engine['capital_output']:.3f} against "
                f"an observed median of {cap_band.get('median')}; it is not "
                "scored because the run starts from the same observed K/Y, so "
                "the comparison would be an identity. Sourcing and gate slices "
                "are disjoint by year and country fold.")
    return framework.result(
        "G4", "capital-output and savings", status, source_ids=source_ids,
        metric="engine investment and savings shares vs held-out observed "
               "p10-p90",
        tolerance={"basis": "held-out country p10-p90",
                   "quantiles": list(QUANTILES),
                   "gate_last_year": GATE_LAST_YEAR},
        observed={"capital_output": {"year": cap_year, "scored": False,
                                     **_as_band(cap_band)},
                  "investment_share": {"year": inv_year, **_as_band(inv_band)},
                  "savings_rate": {"year": sav_year, **_as_band(sav_band)}},
        model=engine,
        split={"by": "country_hash + year window",
               "rule": "sha256(ISO3) mod 3 == 0 and years <= "
                       f"{GATE_LAST_YEAR}",
               "sourcing_windows_excluded": [list(w) for w in SOURCING_WINDOWS],
               "investment_test_countries": inv_split.get("n_test"),
               "savings_test_countries": sav_split.get("n_test"),
               "year": inv_year,
               "held_out_years": splits.latest_held_out(
                   range(1960, GATE_LAST_YEAR + 1), SOURCING_WINDOWS)},
        detail=detail, suspected=(
            "capital_reinvest_rate and savings_rate now carry sourced medians "
            "(H21 task 4); this gate checks them against a different source "
            "and disjoint years, so a pass is cross-source validation, not a "
            "fit"),
        slices=[
            {"source_id": data.WDI_INVEST, "variable": "investment",
             "years": [inv_year or GATE_LAST_YEAR, inv_year or GATE_LAST_YEAR],
             "countries": "split:test"},
            {"source_id": data.WDI_SAVINGS, "variable": "savings",
             "years": [sav_year or GATE_LAST_YEAR, sav_year or GATE_LAST_YEAR],
             "countries": "split:test"},
            {"source_id": data.WDI_GDP_CURRENT, "variable": "gdp_current",
             "years": [GATE_LAST_YEAR, GATE_LAST_YEAR], "countries": "split:test"},
            {"source_id": data.PWT, "variable": "capital_stock",
             "years": [cap_year or GATE_LAST_YEAR, cap_year or GATE_LAST_YEAR],
             "countries": "split:test"},
            {"source_id": data.PWT, "variable": "real_gdp_pwt",
             "years": [cap_year or GATE_LAST_YEAR, cap_year or GATE_LAST_YEAR],
             "countries": "split:test"},
        ],
        units=("output", "capital"),
        components=components)


def _as_band(band: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in band.items() if k in ("n", "p10", "median", "p90")}


__all__ = ["run", "MIN_COUNTRIES", "GATE_LAST_YEAR"]
