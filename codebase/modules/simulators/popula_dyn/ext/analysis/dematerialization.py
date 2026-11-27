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

H27 task 4 supersedes the single `flat primary extraction` point (which equals
GDP growth by arithmetic) with a curve over allowed extraction growth `gX`,
from zero up to the observed world extraction growth when the UNEP manual drop
is registered: `c = 1 - (1-c0)(1+gX)^H / (M(1+gI)^H)`. The zero-growth row is
exactly the old single point, so older reports stay comparable.

    from ...analysis import dematerialization as dm
    doc = dm.report(stamp)
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext.gates import g9_material_intensity as g9

VERSION = "h27-v1"
HORIZON = 50
TARGETS = {"100x": 100.0, "1000x": 1000.0}
CURVE_POINTS = 5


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


def observed_extraction_growth() -> Dict[str, Any]:
    """World primary extraction growth from the UNEP manual drop.

    Before H27 the only material evidence was EU consumption; the global series
    did not exist. When the drop is unregistered the curve falls back to the
    zero-growth single point and says so.
    """
    try:
        from modules.simulators.popula_dyn.ext.earth import materials_balance as mb
        doc = mb.report()
    except Exception as exc:  # noqa: BLE001 - absent vault must not crash a gate
        return {"status": "unavailable", "detail": str(exc)[:200],
                "basis": "none"}
    if doc.get("status") != "ok" or doc.get("growth") is None:
        return {"status": "unavailable", "detail": doc.get("status"),
                "basis": "none"}
    return {"status": "global", "cagr": float(doc["growth"]),
            "source": doc.get("source"), "window": doc.get("years"),
            "basis": "UNEP world extraction, all primary categories"}


def required_circularity(target: float, intensity_change: float,
                         c0: float, horizon: int = HORIZON,
                         extraction_growth: float = 0.0) -> float:
    """Circularity that keeps primary extraction on a path growing `gX`/yr.

    `c = 1 - (1 - c0)(1 + gX)^H / (M (1 + gI)^H)`. With `gX = 0` this is the
    H23 flat-extraction requirement; the extra factor is the only change.
    """
    demand_growth = target * (1.0 + intensity_change) ** horizon
    allowed = (1.0 - c0) * (1.0 + extraction_growth) ** horizon
    return float(1.0 - allowed / max(demand_growth, 1e-12))


def required_dematerialization(target: float, extraction_growth: float,
                               horizon: int = HORIZON) -> float:
    """Intensity change that keeps primary extraction at `gX`/yr.

    `(1 + gI)^H = (1 + gX)^H / M`, so `gI = (1 + gX) / M^(1/H) - 1`. It does
    not depend on the circularity level because the same `(1-c0)` cancels.
    """
    g_y = float(target ** (1.0 / horizon) - 1.0)
    return float((1.0 + extraction_growth) / (1.0 + g_y) - 1.0)


def curve(target: float, observed: Mapping[str, Any], *,
          extraction_growth: Optional[Mapping[str, Any]] = None,
          points: int = CURVE_POINTS,
          horizon: int = HORIZON) -> Dict[str, Any]:
    """Required circularity and dematerialization vs allowed extraction growth."""
    top = observed.get("dematerialization_top_decile")
    c0 = (observed.get("circularity") or {}).get("median")
    growth = extraction_growth if extraction_growth is not None \
        else observed_extraction_growth()
    g_max = growth.get("cagr") if growth.get("status") == "global" else 0.0
    g_max = max(float(g_max or 0.0), 0.0)
    grid = (np.linspace(0.0, g_max, points) if g_max > 0 else np.asarray([0.0]))
    rows = []
    for gx in grid:
        row = {"extraction_growth": float(gx)}
        if c0 is not None:
            c0c = float(np.clip(c0, 0.0, 0.99))
            row["required_circularity_no_dematerialization"] = (
                required_circularity(target, 0.0, c0c, horizon, gx))
            if top is not None:
                row["required_circularity_at_observed_dematerialization"] = (
                    required_circularity(target, -float(top), c0c, horizon, gx))
            row["required_dematerialization_at_observed_circularity"] = (
                required_dematerialization(target, gx, horizon))
        rows.append(row)
    return {"target": target, "status": "ok" if c0 is not None else "unavailable",
            "observed_extraction_growth": growth,
            "allowed_extraction_growth_range": [0.0, g_max],
            "rows": rows,
            "note": ("the zero-growth row is the H23 single point; at the "
                     "observed world extraction growth the circularity and "
                     "dematerialization requirements fall by construction")}


def requirement(target: float, observed: Mapping[str, Any],
                extraction_growth: Optional[Mapping[str, Any]] = None
                ) -> Dict[str, Any]:
    g_y = float(target ** (1.0 / HORIZON) - 1.0)
    c0 = (observed.get("circularity") or {}).get("median")
    top = observed.get("dematerialization_top_decile")
    if c0 is None or top is None:
        return {"target": target, "status": "unavailable",
                "detail": "observed frontier is incomplete"}
    c0 = float(np.clip(c0, 0.0, 0.99))
    curve_doc = curve(target, observed, extraction_growth=extraction_growth)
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
        "materials_curve": curve_doc,
        "note": ("primary extraction is (1 - c) * demand; the circularity "
                 "requirement is arithmetic and falls sharply once observed "
                 "dematerialization is included"),
    }


def report(stamp: Optional[Mapping[str, Any]] = None,
           engine: Optional[Mapping[str, Any]] = None,
           extraction_growth: Optional[Mapping[str, Any]] = None
           ) -> Dict[str, Any]:
    observed = observed_frontier()
    growth = (extraction_growth if extraction_growth is not None
              else observed_extraction_growth())
    rows = [requirement(t, observed, growth) for t in TARGETS.values()]
    return {
        "version": VERSION, "label": "MECHANISTIC_SCENARIO",
        "not_data": True, "horizon_years": HORIZON, "targets": dict(TARGETS),
        "observed": observed,
        "observed_extraction_growth": growth,
        "requirements": rows,
        "engine": dict(engine or {}), "gate_stamp": dict(stamp or {}),
        "note": ("scenario arithmetic on the material balance; the observed "
                 "dematerialization is the held-out DMC-per-GDP trend and the "
                 "observed circularity is the CMUR median; the extraction "
                 "growth range is the UNEP world series when registered"),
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
        curve_doc = row.get("materials_curve") or {}
        rows = curve_doc.get("rows") or []
        if len(rows) >= 2:
            first, last = rows[0], rows[-1]
            lines.append(
                f"    curve: allowed extraction growth 0 → "
                f"{curve_doc['allowed_extraction_growth_range'][1]:.2%}/yr "
                f"lowers required circularity "
                f"{first.get('required_circularity_no_dematerialization', float('nan')):.4f} → "
                f"{last.get('required_circularity_no_dematerialization', float('nan')):.4f} "
                f"and required dematerialization "
                f"{first.get('required_dematerialization_at_observed_circularity', float('nan')):.2%} → "
                f"{last.get('required_dematerialization_at_observed_circularity', float('nan')):.2%}/yr")
    engine = rep.get("engine") or {}
    if engine:
        lines.append(f"engine: materials binds {engine.get('binding_share', 0):.0%} "
                     f"of years over {engine.get('horizon')} years")
    return "\n".join(lines)


__all__ = ["CURVE_POINTS", "HORIZON", "TARGETS", "VERSION", "curve",
           "observed_extraction_growth", "observed_frontier", "render",
           "report", "required_circularity", "required_dematerialization",
           "requirement"]
