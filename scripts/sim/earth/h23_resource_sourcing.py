"""Source the H23 resource trends and write them into the registry.

    conda run -n myenv python scripts/sim/earth/h23_resource_sourcing.py
    conda run -n myenv python scripts/sim/earth/h23_resource_sourcing.py --no-write

Two trends, both computed from fetched data and never typed from memory:

* `energy_intensity_decline` — WDI energy use per capita divided by real GDP per
  capita (PWT), 1990-2012, per country, OLS slope of log intensity on year.
* `materials_intensity_decline` — Eurostat DMC (thousand tonnes) divided by real
  GDP (PWT), 1990-2012, per country, same slope.

The default is the median country decline and the registry range is the
p10-p90 band. Years stop at 2012 so the gate slices (G6 from 2013, G9 from
2013) stay disjoint from the sourcing windows, per the H21 ledger rule.

Writes `data/reports/h23_sourcing.json`; `--no-write` leaves the registry alone.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.store import VaultStore  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import growth_accounting as ga  # noqa: E402

WINDOW = (1990, 2012)
MIN_YEARS = 5
REPORT = ROOT / "data" / "reports" / "h23_sourcing.json"


def _slope(series: Dict[int, float], gdp: Dict[int, float],
           window: tuple = WINDOW) -> Optional[float]:
    points = [(y, series[y] / gdp[y]) for y in sorted(series)
              if window[0] <= y <= window[1] and series[y] > 0
              and gdp.get(y, 0) > 0]
    if len(points) < MIN_YEARS:
        return None
    x = np.array([p[0] for p in points], float)
    y = np.log(np.array([p[1] for p in points], float))
    slope = float(np.polyfit(x, y, 1)[0])
    return -slope


def _quantiles(values: List[float]) -> Dict[str, float]:
    arr = np.asarray([v for v in values if v is not None], float)
    return {"n": int(arr.size),
            "p10": float(np.percentile(arr, 10)),
            "median": float(np.median(arr)),
            "p90": float(np.percentile(arr, 90))}


def _panel() -> Dict[str, Any]:
    return ga.panel()["variables"]


def _energy_decline(panel: Dict[str, Any]) -> Dict[str, Any]:
    from modules.data_vault.fetchers import world_bank
    store = VaultStore()
    entry = store.source("wdi_eg_use_pcap_kg_oe")
    if not entry:
        raise FileNotFoundError("wdi_eg_use_pcap_kg_oe is not in the vault")
    data = world_bank.parse(store.root / entry["raw_path"])
    gdp, pop = panel["rgdpna"], panel["pop"]
    values: List[float] = []
    for code, row in data["rows"].items():
        years = row.get("years") or {}
        if code not in gdp or code not in pop:
            continue
        real_gdp_pc = {y: gdp[code][y] / pop[code][y] for y in gdp[code]
                       if pop.get(code, {}).get(y)}
        slope = _slope(years, real_gdp_pc)
        if slope is not None:
            values.append(slope)
    return {"values": values, "quantiles": _quantiles(values),
            "source_id": "wdi_eg_use_pcap_kg_oe",
            "variable": "energy_use_pc", "window": list(WINDOW),
            "definition": ("energy use per capita over real GDP per capita; "
                           "annual log decline, per country")}


def _materials_decline(panel: Dict[str, Any]) -> Dict[str, Any]:
    from modules.data_vault.fetchers import materials_flows
    store = VaultStore()
    entry = store.source("eurostat_mfa")
    if not entry:
        raise FileNotFoundError("eurostat_mfa is not in the vault")
    doc = materials_flows.parse(store.root / entry["raw_path"])
    dmc = doc["materials"]["TOTAL"]
    gdp = panel["rgdpna"]
    values: List[float] = []
    for geo, series in dmc.items():
        code = doc["iso3"].get(geo)
        if not code or code not in gdp:
            continue
        slope = _slope(series, gdp[code])
        if slope is not None:
            values.append(slope)
    return {"values": values, "quantiles": _quantiles(values),
            "source_id": "eurostat_mfa", "variable": "DMC",
            "window": list(WINDOW),
            "definition": ("domestic material consumption in thousand tonnes "
                           "over real GDP; annual log decline, per country")}


def _write(name: str, entry: Dict[str, Any]) -> None:
    path = ROOT / "codebase" / "modules" / "simulators" / "popula_dyn" / \
        "ext" / "params" / "registry.json"
    doc = json.loads(path.read_text())
    if name not in doc["parameters"]:
        raise KeyError(f"{name!r} is not in the registry")
    doc["parameters"][name].update(entry)
    path.write_text(json.dumps(doc, indent=1) + "\n")


def _apply(name: str, block: Dict[str, Any], apply: bool) -> Dict[str, Any]:
    q = block["quantiles"]
    entry = {"source": block["source_id"], "truth": "derived",
             "source_range": [round(q["p10"], 6), round(q["p90"], 6)],
             "default": round(q["median"], 6),
             "default_rule": ("H23 sourced median of the country trend; "
                              "the pre-H23 value is kept as `legacy_default`"),
             "provenance": {
                 "source_id": block["source_id"],
                 "retrieval_date": "2026-11-19",
                 "variable": block["variable"],
                 "transform": "log_linear_trend",
                 "quantiles": [0.1, 0.9],
                 "window": block["window"],
                 "geography": "country",
                 "countries": q["n"],
                 "observed": {"n": q["n"], "p10": q["p10"],
                              "median": q["median"], "p90": q["p90"]},
                 "manifest_sha256": (VaultStore().source(
                     block["source_id"]) or {}).get("sha256"),
                 "raw_path": (VaultStore().source(
                     block["source_id"]) or {}).get("raw_path"),
                 "license": (VaultStore().source(
                     block["source_id"]) or {}).get("license"),
             }}
    if apply:
        _write(name, entry)
    return entry


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    panel = _panel()
    energy = _energy_decline(panel)
    materials = _materials_decline(panel)
    doc = {"version": "h23-v1", "window": list(WINDOW),
           "energy_intensity_decline": {k: v for k, v in energy.items()
                                        if k != "values"},
           "materials_intensity_decline": {k: v for k, v in materials.items()
                                           if k != "values"}}
    if not args.no_write:
        _apply("energy_intensity_decline", energy, apply=True)
        _apply("materials_intensity_decline", materials, apply=True)
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    if args.json:
        print(json.dumps(doc, indent=1, sort_keys=True))
    else:
        for name in ("energy_intensity_decline",
                     "materials_intensity_decline"):
            q = doc[name]["quantiles"]
            print(f"{name:28} median {q['median']:.4f}/yr  "
                  f"p10-p90 {q['p10']:.4f}..{q['p90']:.4f}  n={q['n']}  "
                  f"({doc[name]['source_id']}, {doc[name]['window']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
