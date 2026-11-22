"""Technology cost curves: Wright's law on fetched data (H22 task 3).

Wright's law says unit cost falls by a constant fraction per doubling of
cumulative production:

    C(Q) = C0 * (Q / Q0) ** (-b),   learning_rate = 1 - 2 ** (-b)

The fit is a log-log regression of cost on the cumulative quantity. Only
sources already in the vault are used: OWID levelized cost of electricity
(solar PV, USD/kWh) against OWID installed solar capacity (GW). Installed
capacity is a proxy for cumulative production and is labelled as such.

Curves with no fetched series (batteries, robots, compute) are returned as
`unavailable` with the reason; no cost number is invented. The observed solar
learning rate is the `observed_comparator` for the registry's technology
parameters.

    fit = technology.wright(numpy_points)
    report = technology.report()
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple

import numpy as np

VERSION = "h22-v1"
LCOE = "owid_lcoe"
CAPACITY = "owid_solar_capacity"
LCOE_COLUMN = "Solar photovoltaic"
CAPACITY_COLUMN = "Solar"
WORLD = "World"
WINDOW = (2010, 2024)
UNAVAILABLE = {
    "batteries": "no battery price/capacity series is in the vault",
    "robots": "no robot price or installation series is in the vault",
    "compute": "no compute price or FLOP series is in the vault",
}


def _path(source_id: str) -> Path:
    from modules.data_vault.store import VaultStore
    store = VaultStore()
    entry = store.source(source_id)
    if not entry:
        raise FileNotFoundError(f"{source_id} is not in the vault manifest")
    return store.root / entry["raw_path"]


def world_series(source_id: str, column: str) -> Dict[int, float]:
    """`{year: value}` for the World row of an OWID grapher CSV."""
    out: Dict[int, float] = {}
    with _path(source_id).open(newline="") as fh:
        for row in csv.DictReader(fh):
            if str(row.get("Entity", "")).strip() != WORLD:
                continue
            raw = str(row.get(column, "") or "").strip()
            year = str(row.get("Year", "") or "").strip()
            if not raw or not year.isdigit():
                continue
            try:
                out[int(year)] = float(raw)
            except ValueError:
                continue
    return out


def points(cost: Mapping[int, float], quantity: Mapping[int, float],
           window: Tuple[int, int] = WINDOW
           ) -> List[Tuple[float, float]]:
    years = sorted(set(cost) & set(quantity))
    return [(float(quantity[y]), float(cost[y])) for y in years
            if window[0] <= y <= window[1]
            and quantity[y] > 0 and cost[y] > 0]


def wright(sample: Iterable[Tuple[float, float]]) -> Dict[str, Any]:
    """Fit `b` in log C = a - b log Q and report the learning rate."""
    rows = [(q, c) for q, c in sample if q > 0 and c > 0]
    if len(rows) < 3:
        return {"status": "unavailable", "n": len(rows),
                "detail": "fewer than three positive cost/quantity points"}
    x = np.log(np.array([r[0] for r in rows], float))
    y = np.log(np.array([r[1] for r in rows], float))
    b, a = np.polyfit(x, y, 1)
    slope = float(-b)
    predicted = a + b * x
    ss_res = float(np.sum((y - predicted) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    return {"status": "ok", "n": len(rows), "slope": slope,
            "b": slope, "learning_rate": float(1.0 - 2.0 ** (-slope)),
            "r2": float(1.0 - ss_res / max(ss_tot, 1e-12)),
            "cost_first": float(np.exp(a + b * x[0])),
            "cost_last": float(np.exp(a + b * x[-1]))}


def solar_curve() -> Dict[str, Any]:
    cost = world_series(LCOE, LCOE_COLUMN)
    capacity = world_series(CAPACITY, CAPACITY_COLUMN)
    sample = points(cost, capacity)
    fit = wright(sample)
    fit.update({
        "name": "solar_pv", "source_ids": [LCOE, CAPACITY],
        "cost_variable": LCOE_COLUMN, "quantity_variable": CAPACITY_COLUMN,
        "unit": "2024 US$ per kWh vs GW installed",
        "window": list(WINDOW),
        "proxy_note": ("installed capacity is a proxy for cumulative "
                       "production; the fit is a comparator, not an anchor"),
    })
    return fit


def curves() -> Dict[str, Any]:
    out: Dict[str, Any] = {"solar_pv": solar_curve()}
    for name, reason in UNAVAILABLE.items():
        out[name] = {"name": name, "status": "unavailable", "detail": reason}
    return out


def observed_comparator() -> Dict[str, Any]:
    """Learning-rate range an engine technology parameter must be read against."""
    fit = solar_curve()
    if fit["status"] != "ok":
        return {"status": "unavailable", "detail": fit.get("detail")}
    rate = float(fit["learning_rate"])
    return {"source_ids": [LCOE, CAPACITY], "window": list(WINDOW),
            "learning_rate": rate, "range": [min(0.0, rate), max(0.0, rate)],
            "n": fit["n"], "r2": fit["r2"],
            "note": "observed solar-PV learning rate per doubling; the only "
                    "technology cost series in the vault"}


def report() -> Dict[str, Any]:
    return {"version": VERSION, "label": "MECHANISTIC_SCENARIO",
            "curves": curves(), "observed_comparator": observed_comparator(),
            "unavailable": sorted(UNAVAILABLE),
            "note": "no cost number is invented for an unavailable curve"}


def render(doc: Optional[Mapping[str, Any]] = None) -> str:
    rep = dict(doc or report())
    lines = [f"TECHNOLOGY COST CURVES ({rep.get('version')})"]
    for name, row in rep["curves"].items():
        if row.get("status") == "ok":
            lines.append(f"  {name:<10} LR={row['learning_rate']:.3f} per "
                         f"doubling (n={row['n']}, r2={row['r2']:.3f})")
        else:
            lines.append(f"  {name:<10} unavailable: {row.get('detail')}")
    return "\n".join(lines)


__all__ = ["CAPACITY", "CAPACITY_COLUMN", "LCOE", "LCOE_COLUMN", "UNAVAILABLE",
           "VERSION", "WINDOW", "WORLD", "curves", "observed_comparator",
           "points", "report", "render", "solar_curve", "world_series", "wright"]
