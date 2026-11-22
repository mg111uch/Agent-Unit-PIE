"""Initialization from observed data, and the year-0 transient diagnostic (H21).

`init_from_vault(region, year)` sets the engine's start variables from fetched
data instead of pack calibration values:

* population and area from the vault when the region is a city (observed);
* output from national real GDP per capita x population when the city has no
  output in a comparable currency (derived, scope `national_scaled`);
* capital from the observed capital-output ratio times output (derived);
* energy from national energy use per capita x population (derived);
* materials stay `missing` because no material-flow series is in the vault.

A variable with no observed or derived value stays missing; the init report
refuses a run only when a required variable (population, output, capital) is
missing. Nothing is filled with zero.

    rep = init_from_vault("delhi_ua", 2011)
    cfg = apply_initial(cfg, rep)          # raises when rep["refused"]
    diag = transient_diagnostic(cfg)       # first-year jump per state variable
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Mapping, Optional

import numpy as np

VERSION = "h21-v1"
REQUIRED = ("population", "output", "capital")
ANCHOR_TIERS = ("observed", "derived")
CITY = "delhi_ua"
COUNTRY = "IND"
DEFAULT_YEAR = 2011
JUMP_BOUND = 0.25
#: state variables with a sourced unit anchor; only these enter the jump bound
ANCHORED_STATE = ("demand", "capital", "energy", "population")


def _vault(city: str, field: str, year: int) -> Optional[Dict[str, Any]]:
    try:
        from modules.data_vault import api
        row = api.get(city, field, year=year)
    except Exception:
        return None
    if not row or row.get("value") in (None, 0):
        return None
    prov = dict(row.get("provenance") or {})
    truth = str(prov.get("truth") or "missing").lower()
    if truth not in ANCHOR_TIERS:
        return None
    return {"value": float(row["value"]), "truth": truth,
            "source_id": prov.get("source_id") or prov.get("source"),
            "unit": row.get("unit")}


def _country(conn, indicator: str, code: str, year: int
             ) -> Optional[float]:
    from modules.simulators.popula_dyn.ext.earth import accounts
    series = accounts.series(conn, indicator).get(code) or {}
    value = series.get(year)
    return None if value in (None, 0) else float(value)


def _conn(conn=None):
    if conn is not None:
        return conn
    from modules.simulators.popula_dyn.ext.earth import accounts
    return accounts.connect()


def _row(value: Optional[float], unit: str, truth: str, source_id: str,
         method: str, *, scope: str = "region") -> Dict[str, Any]:
    if value is None:
        return {"value": None, "unit": unit, "truth": "missing",
                "source_id": "missing", "method": method, "scope": scope}
    return {"value": float(value), "unit": unit, "truth": truth,
            "source_id": source_id, "method": method, "scope": scope}


def init_from_vault(region: str = CITY, year: int = DEFAULT_YEAR, *,
                    country: str = COUNTRY, conn=None) -> Dict[str, Any]:
    """Observed/derived start variables for a city or a country."""
    conn = _conn(conn)
    is_country = bool(_country(conn, "population", region, year))
    variables: Dict[str, Any] = {}
    if is_country:
        pop = _country(conn, "population", region, year)
        gdp = _country(conn, "real_gdp_pwt", region, year)
        capital = _country(conn, "capital_stock", region, year)
        energy = _country(conn, "energy_use_total", region, year)
        variables["population"] = _row(pop, "people", "observed",
                                       "wdi_sp_pop_totl",
                                       "national population, same year")
        variables["output"] = _row(gdp, "million 2017 US$ per year", "observed",
                                   "pwt_110", "PWT real GDP, same year")
        variables["capital"] = _row(capital, "million 2017 US$", "observed",
                                    "pwt_110", "PWT capital stock, same year")
        variables["energy"] = _row(energy, "kg oil equivalent per year",
                                   "derived", "derived:wdi+vault",
                                   "energy use per capita x population")
        variables["area_km2"] = _row(None, "km2", "missing", "missing",
                                     "no country land series in the vault")
        variables["materials"] = _row(None, "tonnes per year", "missing",
                                      "missing",
                                      "no material-flow series in the vault")
        return _report(region, year, variables, is_country=True)

    pop_row = _vault(region, "population", year)
    area_row = _vault(region, "area_km2", year)
    gdp_total = _country(conn, "real_gdp_pwt", country, year)
    pop_country = _country(conn, "population", country, year)
    k_over_y = None
    capital = _country(conn, "capital_stock", country, year)
    if capital and gdp_total:
        k_over_y = capital / gdp_total
    energy_pc = _country(conn, "energy_use_pc", country, year)

    population = pop_row["value"] if pop_row else None
    national_pc = (gdp_total / pop_country) if (gdp_total and pop_country) else None
    output = (national_pc * population) if (national_pc and population) else None
    variables["population"] = _row(
        population, "people",
        pop_row["truth"] if pop_row else "missing",
        (pop_row or {}).get("source_id") or "missing",
        f"city population in {year} from the vault")
    variables["area_km2"] = _row(
        area_row["value"] if area_row else None, "km2",
        area_row["truth"] if area_row else "missing",
        (area_row or {}).get("source_id") or "missing",
        "city area from the vault; density is area-based")
    variables["output"] = _row(
        output, "million 2017 US$ per year", "derived", "pwt_110",
        "national real GDP per capita x city population; the city has no "
        "output series in a comparable currency, so the national level is "
        "applied and labelled derived", scope="national_scaled")
    variables["capital"] = _row(
        (k_over_y * output) if (k_over_y and output) else None,
        "million 2017 US$", "derived", "pwt_110",
        "observed national capital-output ratio x city output; the ratio is "
        "taken at the national level and labelled derived", scope="national")
    variables["energy"] = _row(
        (energy_pc * population) if (energy_pc and population) else None,
        "kg oil equivalent per year", "derived", "wdi_eg_use_pcap_kg_oe",
        "national energy use per capita x city population", scope="national")
    variables["materials"] = _row(None, "tonnes per year", "missing", "missing",
                                  "no material-flow series in the vault")
    return _report(region, year, variables, is_country=False,
                   k_over_y=k_over_y, national_pc=national_pc)


def _report(region: str, year: int, variables: Mapping[str, Any], *,
            is_country: bool, k_over_y: Optional[float] = None,
            national_pc: Optional[float] = None) -> Dict[str, Any]:
    missing = sorted(k for k, v in variables.items() if v["value"] is None)
    refused = [k for k in REQUIRED if k in missing]
    return {"version": VERSION, "region": region, "year": int(year),
            "scope": "country" if is_country else "city",
            "variables": dict(variables), "missing": missing,
            "refused": bool(refused), "refuse_reasons": refused,
            "capital_output_ratio": k_over_y,
            "national_output_per_capita": national_pc,
            "note": ("missing stays missing; the engine refuses a run when a "
                     "required variable (population, output, capital) has no "
                     "observed or derived value")}


def apply_initial(config: Mapping[str, Any], report: Mapping[str, Any]
                  ) -> Dict[str, Any]:
    """Patch an engine config with the accepted start variables."""
    if report.get("refused"):
        raise ValueError(
            "cannot initialize: missing required variable(s) "
            f"{report.get('refuse_reasons')} for {report.get('region')} "
            f"{report.get('year')}")
    cfg = copy.deepcopy(dict(config))
    variables = report["variables"]
    pop = variables["population"]["value"]
    out = variables["output"]["value"]
    cap = variables["capital"]["value"]
    cfg.setdefault("population", {})["population"] = float(pop)
    cfg["initial_demand"] = float(out)
    constraints = cfg.setdefault("constraints", {})
    constraints.setdefault("capital", {})["stock"] = float(cap)
    energy = variables["energy"]["value"]
    if energy is not None:
        constraints.setdefault("energy", {})["stock"] = float(energy)
        # H23: the energy intensity is re-expressed in the units of the observed
        # stock on the first step, so the start state is demand-consistent
        cfg.setdefault("resources", {})["energy_calibrate"] = True
    cfg["meta"] = {**dict(cfg.get("meta") or {}),
                   "initialization": {"version": report["version"],
                                      "region": report["region"],
                                      "year": report["year"],
                                      "scope": report["scope"]}}
    return cfg


def transient_diagnostic(config: Mapping[str, Any],
                         params: Optional[Mapping[str, Any]] = None, *,
                         years: int = 5, bound: float = JUMP_BOUND
                         ) -> Dict[str, Any]:
    """First-year jump of each state variable, plus the recorded trajectory."""
    from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
    cfg = copy.deepcopy(dict(config))
    cfg["horizon_years"] = max(int(years), 1)
    cfg["record_every_years"] = 1
    cfg["scenarios"] = 1
    model = AggregateModel(cfg, params)
    start = {k: np.asarray(v, dtype=float).copy() for k, v in model.state.items()}
    start_pop = float(np.mean(model.population))
    supply = model._supply()
    output = model._output(supply)
    model._update(supply, output)
    jumps: Dict[str, float] = {}
    undefined: List[str] = []
    for name, value in model.state.items():
        base = float(np.mean(start[name]))
        if base <= 1e-9:
            undefined.append(name)  # zero start stock: a relative jump is undefined
            continue
        jumps[name] = float(np.mean(value) / base) - 1.0
    jumps["population"] = float(np.mean(model.population)) / max(start_pop, 1e-12) - 1.0
    anchored = [k for k in ANCHORED_STATE if k in jumps]
    worst = max(anchored, key=lambda k: abs(jumps[k])) if anchored else ""
    worst_abs = abs(jumps[worst]) if worst else 0.0
    return {"version": VERSION, "years": int(years), "bound": float(bound),
            "jumps_year0_to_year1": jumps, "worst": worst,
            "worst_abs": worst_abs, "pass": worst_abs <= bound,
            "anchored_state": list(anchored),
            "unanchored_state": sorted(k for k in jumps if k not in anchored),
            "undefined_start_zero": undefined,
            "note": "a large first-year jump means the start state is a "
                    "calibration value, not an observation"}


def render(report: Mapping[str, Any]) -> str:
    lines = [f"INITIALIZATION {report.get('region')} {report.get('year')} "
             f"({report.get('scope')})"]
    for name, row in (report.get("variables") or {}).items():
        value = "missing" if row["value"] is None else f"{row['value']:.6g}"
        lines.append(f"  {name:<12} {value:<18} {row['truth']:<9} "
                     f"{row['source_id']:<24} {row['method']}")
    if report.get("refused"):
        lines.append("REFUSED: missing " + ", ".join(report["refuse_reasons"]))
    return "\n".join(lines)


def manifest_ids(report: Mapping[str, Any]) -> List[str]:
    return sorted({v["source_id"] for v in (report.get("variables") or {}).values()
                   if v["source_id"] not in (None, "missing")})


__all__ = ["ANCHOR_TIERS", "CITY", "COUNTRY", "DEFAULT_YEAR", "JUMP_BOUND",
           "REQUIRED", "VERSION", "apply_initial", "init_from_vault",
           "manifest_ids", "render", "transient_diagnostic"]
