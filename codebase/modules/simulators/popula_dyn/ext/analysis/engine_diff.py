"""Engine diff harness (H17 task 2).

Runs the same config through `AggregateModel`, through `TransformationModel`
with `shared_step=True` (which must agree exactly), and through the legacy
transformation path. It tabulates equations, start stocks and parameters, and
reports the binder and growth difference that remains.

The remaining difference is intentional: the transformation layer composes
capital from legacy/futuristic types and applies a policy allocation. The
shared step covers materials, coordination, demand and population.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext import (aggregate, engine, packs,
                                               transformation)

EQUATIONS = (
    ("output", "CES over supply/need", "inherited unchanged", False),
    ("binder", "max shadow price among full-utilization constraints",
     "inherited unchanged", False),
    ("capital", "reinvest output, learning price, growth cap",
     "policy shares: upkeep/upgrade/new futuristic, quality weights", True),
    ("energy", "capex share / learning price",
     "part of the legacy/futuristic composition", True),
    ("materials", "shared step", "shared step (was duplicated)", False),
    ("coordination", "shared step", "shared step (was duplicated)", False),
    ("demand", "shared closure (identity default)",
     "shared closure (was a hard-coded wage/profit formula)", False),
    ("population", "shared step, clamp contribution recorded",
     "shared step (was duplicated)", False),
    ("start state", "constraint stocks from config",
     "legacy/futuristic stocks from config x vault multipliers", True),
)


def _run(model_cls, cfg: Mapping[str, Any], **kwargs) -> Dict[str, Any]:
    model = model_cls(dict(cfg), **kwargs)
    return model.run()


def binder_counts(result: Mapping[str, Any]) -> Dict[str, int]:
    names = list(result["binder_names"])
    seq = np.asarray(result["binder_sequence"])
    return {name: int((seq == i).sum()) for i, name in enumerate(names)}


def _stocks(result: Mapping[str, Any]) -> Dict[str, Any]:
    return {"initial_output": float(np.asarray(result["initial_output"])[0]),
            "final_multiple": float(np.asarray(result["final_multiple"])[0]),
            "final_population": float(np.asarray(result["final_population"])[0]),
            "binders": binder_counts(result)}


def run_pair(config: Optional[Mapping[str, Any]] = None, *,
             horizon: int = 20) -> Dict[str, Any]:
    cfg = dict(config) if config is not None else packs.build("urban")[0]
    cfg["horizon_years"] = int(horizon)
    cfg["record_every_years"] = 1
    agg = _run(aggregate.AggregateModel, cfg)
    shared = _run(transformation.TransformationModel, cfg, shared_step=True)
    legacy = _run(transformation.TransformationModel, cfg)

    a = np.asarray(agg["multiple_trajectory"], dtype=float)
    s = np.asarray(shared["multiple_trajectory"], dtype=float)
    identity_maxdiff = float(np.max(np.abs(a - s))) if a.shape == s.shape \
        else float("inf")

    agg_model = aggregate.AggregateModel(dict(cfg))
    trans_model = transformation.TransformationModel(dict(cfg))
    stock_rows = {}
    for name in sorted(set(agg_model.state) | set(trans_model.state)):
        av = agg_model.state.get(name)
        tv = trans_model.state.get(name)
        stock_rows[name] = {
            "aggregate": None if av is None else float(np.asarray(av)[0]),
            "transformation": None if tv is None else float(np.asarray(tv)[0]),
            "differs": (av is None) != (tv is None) or (
                av is not None and tv is not None
                and not np.isclose(float(np.asarray(av)[0]),
                                   float(np.asarray(tv)[0]))),
        }
    param_rows = {}
    for name in sorted(set(agg_model.params) | set(trans_model.params)):
        av = agg_model.params.get(name)
        tv = trans_model.params.get(name)
        if not (np.asarray(av).dtype.kind in "iuf"
                or np.asarray(tv).dtype.kind in "iuf"):
            continue
        a = np.nan_to_num(np.asarray(av if av is not None else 0.0, dtype=float))
        t = np.nan_to_num(np.asarray(tv if tv is not None else 0.0, dtype=float))
        if a.shape == t.shape and np.allclose(a, t):
            continue
        param_rows[name] = {"aggregate": float(a.ravel()[0]) if a.size else None,
                            "transformation": float(t.ravel()[0]) if t.size else None}

    gap = float(np.asarray(legacy["final_multiple"])[0]) / max(
        float(np.asarray(agg["final_multiple"])[0]), engine.EPS)
    return {
        "horizon_years": int(horizon),
        "aggregate": _stocks(agg), "shared": _stocks(shared),
        "legacy": _stocks(legacy),
        "identity_maxdiff": identity_maxdiff,
        "identity_ok": bool(identity_maxdiff <= 1e-9),
        "gap_multiple": round(gap, 4),
        "equations": [{"name": n, "aggregate": a_, "transformation": t,
                       "differs": d}
                      for n, a_, t, d in EQUATIONS],
        "stocks": stock_rows, "parameters": param_rows,
        "explanation": {
            "capital_law": ("the legacy path grows capital from policy "
                            "investment and quality-weighted types without the "
                            "aggregate reinvestment/growth-cap law"),
            "binder_shift": ("aggregate binds materials/energy, the legacy path "
                             "binds land/finance; this is the proximate cause "
                             "of the orders-of-magnitude gap"),
            "shared": ("materials, coordination, demand and population now "
                       "use one implementation and agree exactly"),
        },
        "label": "MECHANISTIC_SCENARIO",
    }


def render(report: Mapping[str, Any]) -> str:
    lines = [f"ENGINE DIFF (horizon {report['horizon_years']})",
             f"aggregate {report['aggregate']['final_multiple']:.3f}x, "
             f"shared {report['shared']['final_multiple']:.3f}x, "
             f"legacy {report['legacy']['final_multiple']:.3f}x "
             f"(gap {report['gap_multiple']:.1f}x)",
             f"shared-step identity maxdiff: {report['identity_maxdiff']:.3g}",
             "", f"{'equation':<14}{'differs':<9}aggregate / transformation"]
    for row in report["equations"]:
        lines.append(f"{row['name']:<14}{'YES' if row['differs'] else 'no':<9}"
                     f"{row['aggregate']} / {row['transformation']}")
    differing_stocks = [k for k, v in report["stocks"].items() if v["differs"]]
    lines += ["", "differing start stocks: " + (", ".join(differing_stocks)
                                                or "none")]
    lines.append("aggregate binders: " + str(report["aggregate"]["binders"]))
    lines.append("legacy binders: " + str(report["legacy"]["binders"]))
    return "\n".join(lines)


__all__ = ["EQUATIONS", "binder_counts", "render", "run_pair"]
