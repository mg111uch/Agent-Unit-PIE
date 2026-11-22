"""Range policy: source-based vs widened ranges (H14).

Registry sources are checked honestly: at this date no parameter has a fetched
document plus retrieval, so the source-based run is the baseline-pinned case
(unsourced parameters held at their config values) and the widened run uses the
H03/H10 envelope. The report labels both and never presents the widened result
as source-backed.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, Mapping

import numpy as np

from modules.simulators.popula_dyn.ext import registry, scenarios
from modules.simulators.popula_dyn.ext.analysis import sensitivity


def _run(config: Mapping[str, Any], ranges: Mapping[str, Any], n: int,
         seed: int) -> Dict[str, Any]:
    cfg = copy.deepcopy(dict(config))
    cfg["ranges"] = dict(ranges)
    cfg["sampling"] = {"n": int(n), "method": "sobol", "seed": int(seed)}
    return scenarios.run_sweep(cfg, n=n, method="sobol", seed=seed)


def _share(results: Mapping[str, Any], key: str) -> float:
    return round(float(np.mean(np.asarray(results[key], dtype=bool))), 4)


def _summary(results: Mapping[str, Any], label: str,
             sampled: list) -> Dict[str, Any]:
    return {
        "label": label,
        "n": int(results["n"]),
        "sampled_parameters": sorted(sampled),
        "reach_100x": _share(results, "reach_100x"),
        "reach_1000x": _share(results, "reach_1000x"),
        "dual_pass_100x": _share(results, "dual_pass_100x"),
        "dual_pass_1000x": _share(results, "dual_pass_1000x"),
        "median_multiple": round(float(np.median(results["final_multiple"])), 4),
    }


def attainability(config: Mapping[str, Any], *, n: int = 256,
                  seed: int = 7) -> Dict[str, Any]:
    widened = dict(config.get("ranges") or {})
    sourced = registry.source_ranges()
    sourced_here = {k: v for k, v in sourced.items() if k in widened}
    wide = _run(config, widened, n, seed)
    narrow = _run(config, sourced_here, n if sourced_here else 1, seed)
    meta = registry.report()
    return {
        "sourced_parameters": sorted(sourced_here),
        "unsourced_share": meta["share_unsourced"],
        "source_based": _summary(narrow, "source-based" if sourced_here
                                 else "baseline-pinned (no sourced ranges)",
                                 sorted(sourced_here)),
        "widened": _summary(wide, "widened H03/H10 envelope", sorted(widened)),
        "verdict": ("no parameter has a fetched source; the 1000x result "
                    "rests entirely on unsourced ranges")
        if not sourced_here else "source-based subset measured",
    }


def unsourced_variance_share(config: Mapping[str, Any], *, n_base: int = 64,
                             seed: int = 11) -> Dict[str, Any]:
    report = sensitivity.run_sensitivity(config, "final_multiple",
                                         n_base=n_base, seed=seed)
    indices = report["indices"]
    keys = [k for k in indices if not indices[k]["never_matters"]]
    total = sum(indices[k]["total"] for k in keys) or 1.0
    unsourced = set(registry.unsourced())
    share = sum(indices[k]["total"] for k in keys if k in unsourced) / total
    return {"share": round(float(share), 4),
            "drivers": report["ranking"][:10],
            "dropped": report["dropped"],
            "indices": {k: indices[k] for k in report["ranking"]}}


def render(report: Mapping[str, Any]) -> str:
    lines = ["RANGE POLICY (H14)",
             f"unsourced parameters: {report['unsourced_share']:.0%}",
             f"verdict: {report['verdict']}", ""]
    for key in ("source_based", "widened"):
        row = report[key]
        lines.append(f"{key}: n={row['n']} sampled={len(row['sampled_parameters'])} "
                     f"100x={row['reach_100x']:.1%} 1000x={row['reach_1000x']:.1%} "
                     f"dual100={row['dual_pass_100x']:.1%} "
                     f"dual1000={row['dual_pass_1000x']:.1%}")
    var = report.get("unsourced_variance") or {}
    if var:
        lines += ["", f"Sobol total-order share from unsourced parameters: "
                      f"{var['share']:.1%}",
                  "top drivers: " + ", ".join(var["drivers"][:5])]
    return "\n".join(lines)


__all__ = ["attainability", "unsourced_variance_share", "render"]
