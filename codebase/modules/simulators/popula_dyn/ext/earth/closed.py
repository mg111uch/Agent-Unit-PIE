"""Closed-Earth mode (L1, H19).

One focal region plus a rest-of-world node. Supplies and demands are read from
the country accounts; nothing is invented for a country that has no value.

Conservation is tested, never enforced silently. When demand exceeds supply in
a scenario the shortfall is recorded, `binding` is set, and the capped demand is
reported as a separate field. A missing material series stays `missing`; it is
not treated as zero and it is not treated as unlimited.

    regions = closed.regions()                 # focal=IND + rest of world
    nodes = closed.build_nodes(conn, 2023, regions)
    checks = closed.conservation(nodes)
    scenario = closed.run(nodes, growth=0.02, years=50)
"""
from __future__ import annotations

import sqlite3
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

from modules.simulators.popula_dyn.ext.earth import accounts

VERSION = "h19-v1"
LABEL = accounts.LABEL
DEFAULT_REGIONS = (
    {"name": "focal", "countries": ("IND",)},
    {"name": "rest_of_world", "countries": None},
)
FIELDS = ("population", "gdp_current", "gdp_constant", "capital_stock",
          "energy_use_total", "energy_production", "exports", "imports",
          "current_account")


def regions(spec: Optional[Iterable[Mapping[str, Any]]] = None
            ) -> List[Dict[str, Any]]:
    """Validate a region spec; the last region may use `countries=None`."""
    out = [dict(r) for r in (spec or DEFAULT_REGIONS)]
    names = [r.get("name") for r in out]
    if len(set(names)) != len(names) or not all(names):
        raise ValueError("every region needs a unique non-empty name")
    rest = [r for r in out if r.get("countries") is None]
    if len(rest) > 1:
        raise ValueError("at most one region may claim the rest of the world")
    return out


def _codes(conn: sqlite3.Connection) -> List[str]:
    return [r["code"] for r in conn.execute("SELECT code FROM country")]


def allocate(conn: sqlite3.Connection,
             spec: Optional[Iterable[Mapping[str, Any]]] = None
             ) -> List[Dict[str, Any]]:
    """Assign every country to exactly one region; unassigned is an error."""
    out = regions(spec)
    available = _codes(conn)
    used: set = set()
    for region in out:
        if region.get("countries") is not None:
            code_list = [str(c).upper() for c in region["countries"]]
            unknown = set(code_list) - set(available)
            if unknown:
                raise ValueError(f"countries not in the accounts: {sorted(unknown)}")
            overlap = used & set(code_list)
            if overlap:
                raise ValueError(f"countries assigned twice: {sorted(overlap)}")
            used |= set(code_list)
            region["codes"] = code_list
    rest = next((r for r in out if r.get("countries") is None), None)
    if rest is not None:
        rest["codes"] = [c for c in available if c not in used]
        used = set(available)
    missing = sorted(set(available) - used)
    if missing:
        raise ValueError(f"unassigned countries in a closed Earth: {missing}")
    return out


def _total(conn: sqlite3.Connection, indicator: str, codes: Sequence[str],
           year: int) -> Dict[str, Any]:
    if not codes:
        return {"value": None, "n": 0, "total": len(codes)}
    marks = ",".join("?" for _ in codes)
    row = conn.execute(
        f"SELECT SUM(value) AS value, COUNT(*) AS n FROM country_year "
        f"WHERE indicator=? AND year=? AND code IN ({marks})",
        (indicator, int(year), *codes)).fetchone()
    return {"value": row["value"], "n": row["n"], "total": len(codes)}


def build_nodes(conn: sqlite3.Connection, year: int,
                spec: Optional[Iterable[Mapping[str, Any]]] = None
                ) -> Dict[str, Any]:
    allocated = allocate(conn, spec)
    nodes = []
    for region in allocated:
        row = {"name": region["name"], "countries": list(region["codes"]),
               "n_countries": len(region["codes"])}
        for field in FIELDS:
            row[field] = _total(conn, field, region["codes"], year)
        nodes.append(row)
    return {"year": int(year), "regions": nodes, "label": LABEL}


def _check(name: str, lhs: Optional[float], rhs: Optional[float],
           denominator: Optional[float], tol: float,
           note: str) -> Dict[str, Any]:
    if lhs is None or rhs is None:
        return {"check_name": name, "lhs": lhs, "rhs": rhs,
                "residual": None, "residual_share": None,
                "status": "missing", "note": note}
    residual = lhs - rhs
    share = residual / denominator if denominator else None
    status = "closed" if share is not None and abs(share) <= tol else "residual"
    return {"check_name": name, "lhs": lhs, "rhs": rhs,
            "residual": residual, "residual_share": share,
            "status": status, "note": note}


def conservation(bundle: Mapping[str, Any]) -> List[Dict[str, Any]]:
    nodes = bundle["regions"]

    def total(field: str) -> Optional[float]:
        values = [n[field]["value"] for n in nodes
                  if n[field]["value"] is not None]
        return sum(values) if values else None

    energy_demand = total("energy_use_total")
    energy_supply = total("energy_production")
    gdp = total("gdp_current")
    checks = [
        _check("trade", total("exports"), total("imports"),
               max(abs(total("exports") or 0.0), abs(total("imports") or 0.0),
                   1.0), 0.02,
               "world exports equal imports when definitions match"),
        _check("capital", total("current_account"), 0.0,
               abs(gdp or 1.0), 0.01,
               "net capital flows sum to zero at world level"),
        _check("energy", energy_supply, energy_demand,
               max(abs(energy_demand or 0.0), 1.0), 0.05,
               "derived energy production must cover energy use"),
        _check("materials", None, None, None, 0.0,
               "no material supply series; UNEP/OECD and MRIO blocked"),
    ]
    return checks


def run(bundle: Mapping[str, Any], *, growth: float = 0.0,
        supply_growth: float = 0.0, years: int = 50) -> Dict[str, Any]:
    """Grow demand against fixed supply; report binding, never hide a shortfall."""
    nodes = bundle["regions"]
    demand0 = sum(n["energy_use_total"]["value"] for n in nodes
                  if n["energy_use_total"]["value"] is not None)
    supply0 = sum(n["energy_production"]["value"] for n in nodes
                  if n["energy_production"]["value"] is not None)
    if not demand0 or not supply0:
        return {"label": LABEL, "status": "missing",
                "note": "energy demand or supply absent from the accounts",
                "binding": {"energy": None, "materials": None}}
    trajectory = []
    first_binding = None
    for t in range(int(years) + 1):
        demand = demand0 * (1.0 + growth) ** t
        supply = supply0 * (1.0 + supply_growth) ** t
        binding = demand > supply
        if binding and first_binding is None:
            first_binding = bundle["year"] + t
        trajectory.append({"year": bundle["year"] + t, "demand": demand,
                           "supply": supply, "capped_demand": min(demand, supply),
                           "unmet": max(demand - supply, 0.0),
                           "binding": bool(binding)})
    return {"label": LABEL, "status": "ok", "year0": bundle["year"],
            "years": int(years), "demand_growth": growth,
            "supply_growth": supply_growth,
            "binding": {"energy": bool(first_binding is not None),
                        "materials": None},
            "first_binding_year": first_binding,
            "energy": {"demand0": demand0, "supply0": supply0},
            "trajectory": trajectory,
            "note": "observed accounts only; demand growth is a scenario, "
                    "materials stay missing"}


__all__ = ["VERSION", "LABEL", "DEFAULT_REGIONS", "FIELDS", "regions",
           "allocate", "build_nodes", "conservation", "run"]
