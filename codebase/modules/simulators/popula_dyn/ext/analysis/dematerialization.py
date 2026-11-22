"""Required dematerialization and circularity for 100x / 1000x (H23 task 4).

Scenario arithmetic on the material balance, not a forecast. For an output
multiple `M` over 50 years:

* output grows at `gY = M ** (1/50) - 1`;
* material demand grows at `gY + gI`, where `gI` is the annual change of
  material intensity (negative is dematerialization);
* primary extraction is `(1 - c) * demand` for a circularity `c` (the Eurostat
  CMUR definition: recycled over demand).

Three questions get a number:

1. if intensity never falls, what circularity keeps primary extraction at its
   starting level after 50 years? `c = 1 - (1 - c0) / M`;
2. with the observed top-decile dematerialization, what circularity is needed?
   `c = 1 - (1 - c0) / (M * (1 + gI) ** 50)`;
3. how fast must intensity fall to keep primary extraction flat at the observed
   circularity? that is `gI = -gY`.

The observed top decile comes from the fetched Eurostat DMC-per-GDP trend
(2013-2023, leave-out window) and the CMUR series. Every ratio says how far the
requirement is from the observed value; nothing is tuned to make a target look
reachable.

    from ...analysis import dematerialization as dm
    doc = dm.report(stamp)
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext.gates import g9_material_intensity as g9

VERSION = "h23-v1"
HORIZON = 50
TARGETS = {"100x": 100.0, "1000x": 1000.0}


def _circularity() -> Dict[str, Any]:
    from modules.data_vault.store import VaultStore
    store = VaultStore()
    entry = store.source("eurostat_cmur")
    if not entry:
        return {"status": "unavailable",
                "detail": "eurostat_cmur is not in the vault"}
    from modules.data_vault.fetchers import eurostat
    doc = eurostat.parse(store.root / entry["raw_path"])
    values = [v for by_year in doc["values"].values() for v in by_year.values()
              if v is not None]
    if len(values) < 10:
        return {"status": "unavailable", "detail": "no CMUR observations"}
    arr = np.asarray(values, float) / 100.0
    return {"status": "ok", "n": int(arr.size),
            "median": float(np.median(arr)),
            "p90": float(np.percentile(arr, 90)),
            "source_id": "eurostat_cmur", "window": [2024, 2024]}


def observed_frontier() -> Dict[str, Any]:
    rows = g9._observed()
    values = np.asarray([r["decline"] for r in rows], float)
    circularity = _circularity()
    out: Dict[str, Any] = {"n_countries": int(values.size),
                           "dematerialization_top_decile": (
                               float(np.percentile(values, 90))
                               if values.size else None),
                           "dematerialization_median": (
                               float(np.median(values)) if values.size else None),
                           "circularity": circularity,
                           "period": [g9.START, g9.END]}
    return out


def required_circularity(target: float, intensity_change: float,
                         c0: float, horizon: int = HORIZON) -> float:
    demand_growth = target * (1.0 + intensity_change) ** horizon
    return float(1.0 - (1.0 - c0) / max(demand_growth, 1e-12))


def requirement(target: float, observed: Mapping[str, Any]) -> Dict[str, Any]:
    g_y = float(target ** (1.0 / HORIZON) - 1.0)
    c0 = (observed.get("circularity") or {}).get("median")
    top = observed.get("dematerialization_top_decile")
    if c0 is None or top is None:
        return {"target": target, "status": "unavailable",
                "detail": "observed frontier is incomplete"}
    c0 = float(np.clip(c0, 0.0, 0.99))
    at_zero = required_circularity(target, 0.0, c0)
    at_top = required_circularity(target, -float(top), c0)
    at_growth = required_circularity(target, -g_y, c0)
    return {
        "target": target, "status": "ok",
        "required_output_growth": g_y,
        "observed_circularity": c0,
        "circularity_if_no_dematerialization": at_zero,
        "circularity_at_observed_dematerialization": at_top,
        "circularity_if_intensity_falls_with_output": at_growth,
        "required_dematerialization_flat_primary": g_y,
        "observed_dematerialization_top_decile": float(top),
        "dematerialization_ratio": float(g_y / top) if top > 0 else None,
        "note": ("primary extraction is (1 - c) * demand; the circularity "
                 "requirement is arithmetic and falls sharply once observed "
                 "dematerialization is included"),
    }


def report(stamp: Optional[Mapping[str, Any]] = None,
           engine: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    observed = observed_frontier()
    rows = [requirement(t, observed) for t in TARGETS.values()]
    return {
        "version": VERSION, "label": "MECHANISTIC_SCENARIO",
        "not_data": True, "horizon_years": HORIZON, "targets": dict(TARGETS),
        "observed": observed, "requirements": rows,
        "engine": dict(engine or {}), "gate_stamp": dict(stamp or {}),
        "note": ("scenario arithmetic on the material balance; the observed "
                 "dematerialization is the held-out DMC-per-GDP trend and the "
                 "observed circularity is the CMUR median"),
    }


def render(doc: Optional[Mapping[str, Any]] = None) -> str:
    rep = dict(doc or report())
    obs = rep["observed"]
    lines = [f"REQUIRED DEMATERIALIZATION (h23) stamp="
             f"{rep.get('gate_stamp', {}).get('gates_passed', 'n/a')}"]
    if obs.get("dematerialization_top_decile") is not None:
        lines.append(f"observed: dematerialization top decile "
                     f"{obs['dematerialization_top_decile']:.2%}/yr, "
                     f"median {obs['dematerialization_median']:.2%}/yr, "
                     f"circularity median "
                     f"{(obs['circularity'] or {}).get('median', 0):.2%} "
                     f"(n={obs['n_countries']} countries)")
    for row in rep["requirements"]:
        if row.get("status") != "ok":
            lines.append(f"  {row['target']:.0f}x unavailable: "
                         f"{row.get('detail')}")
            continue
        lines.append(
            f"  {row['target']:.0f}x: circularity needed "
            f"{row['circularity_if_no_dematerialization']:.4f} with no "
            f"dematerialization, "
            f"{row['circularity_at_observed_dematerialization']:.4f} at the "
            f"observed top decile, "
            f"{row['circularity_if_intensity_falls_with_output']:.4f} if "
            f"intensity falls with output; required dematerialization to keep "
            f"primary extraction flat {row['required_dematerialization_flat_primary']:.2%}/yr "
            f"= {row['dematerialization_ratio']:.2f}x observed")
    engine = rep.get("engine") or {}
    if engine:
        lines.append(f"engine: materials binds {engine.get('binding_share', 0):.0%} "
                     f"of years over {engine.get('horizon')} years")
    return "\n".join(lines)


__all__ = ["HORIZON", "TARGETS", "VERSION", "observed_frontier", "render",
           "report", "required_circularity", "requirement"]
