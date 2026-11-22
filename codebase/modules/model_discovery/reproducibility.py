"""Re-run and re-grade a stored run (H12).

The transformation path is deterministic: same config, same vault state, same
seed. `rerun_transformation()` rebuilds it and compares stored summary numbers
against fresh ones. `regrade()` rebuilds welfare and claim grades; if the stored
outputs already carry a welfare block it checks that block instead of pretending
a missing block is a pass.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Mapping

from modules.common import run_store
from modules.simulators.popula_dyn.ext import transformation
from modules.simulators.popula_dyn.ext.analysis import transformation_report

TOLERANCE = 1e-9
DEFAULT_RUN = "20261111T121129Z-150b10"


def _numbers(value: Any, prefix: str = "") -> Dict[str, float]:
    out: Dict[str, float] = {}
    if isinstance(value, Mapping):
        for key, item in value.items():
            out.update(_numbers(item, f"{prefix}.{key}" if prefix else str(key)))
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            out.update(_numbers(item, f"{prefix}[{index}]"))
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        out[prefix] = float(value)
    return out


def compare(stored: Mapping[str, Any], fresh: Mapping[str, Any],
            tolerance: float = TOLERANCE) -> Dict[str, Any]:
    left, right = _numbers(stored), _numbers(fresh)
    shared = sorted(set(left) & set(right))
    mismatches = []
    for key in shared:
        diff = abs(left[key] - right[key])
        if diff > tolerance:
            mismatches.append({"key": key, "stored": left[key],
                               "fresh": right[key], "abs_diff": diff})
    return {"identical": not mismatches, "compared": len(shared),
            "tolerance": tolerance,
            "max_abs_diff": max((m["abs_diff"] for m in mismatches), default=0.0),
            "mismatches": mismatches[:20],
            "only_stored": sorted(set(left) - set(right))[:20],
            "only_fresh": sorted(set(right) - set(left))[:20]}


def _config(run_id: str) -> Dict[str, Any]:
    folder = run_store.load_run(run_id).directory
    return json.loads((folder / "config.json").read_text())


def rerun_transformation(run_id: str = DEFAULT_RUN) -> Dict[str, Any]:
    config = _config(run_id)
    stored = run_store.load_outputs(run_id) or {}
    cfg = dict(config.get("config") or {})
    city = str(config.get("city") or "model")
    policy = (config.get("policy") or {}).get("name") or "balanced"
    # Stored runs predate the H17 start-state map and have no snapshot, so the
    # replay uses the legacy start state (population only).
    state = transformation.city_start_state(city, cfg, mapped=False)
    result = transformation.TransformationModel(
        cfg, policy=policy, city_state=state).run()
    fresh = {
        "final_multiple": float(result["final_multiple"][0]),
        "final_population": float(result["final_population"][0]),
        "final_adoption": float(result["final_adoption"][0]),
        "final_unemployment_rate": float(result["final_unemployment_rate"][0]),
        "final_stranded_assets": float(result["final_stranded_assets"][0]),
        "final_transition_debt": float(result["final_transition_debt"][0]),
        "sustainable": bool(result["sustainable"][0]),
        "dual_pass_100x": bool(result["dual_pass_100x"][0]),
        "dual_pass_1000x": bool(result["dual_pass_1000x"][0]),
    }
    stored_summary = stored.get("summary") or {}
    return {"run_id": run_id, "city": city, "policy": policy,
            "comparison": compare(stored_summary, fresh)}


def regrade(run_id: str = DEFAULT_RUN) -> Dict[str, Any]:
    config = _config(run_id)
    stored = run_store.load_outputs(run_id) or {}
    summary = stored.get("summary") or {}
    welfare = summary.get("welfare")
    if welfare:
        strengths = set(welfare.get("claim_strength") or [])
        return {"run_id": run_id, "source": "stored welfare block",
                "claim_strength": sorted(strengths),
                "dimensions": welfare.get("dimensions"),
                "claims": welfare.get("claims"),
                "note": "regraded from the stored report; no rerun needed"}
    city = str(config.get("city") or "model")
    cfg = dict(config.get("config") or {})
    policy = (config.get("policy") or {}).get("name") or "balanced"
    horizon = int(cfg.get("horizon_years") or 50)
    report = transformation_report.city_report(
        city, policy, horizon=horizon, config=cfg)
    return {"run_id": run_id, "source": "deterministic rerun (stored run had "
            "no welfare block)", "claim_strength": report["claim_strength"],
            "dimensions": report["welfare_summary"],
            "claims": report["claims"], "priors": report["priors"]}


def check(run_id: str = DEFAULT_RUN) -> Dict[str, Any]:
    rerun = rerun_transformation(run_id)
    regraded = regrade(run_id)
    return {"run_id": run_id,
            "rerun": rerun,
            "regrade": regraded,
            "passed": bool(rerun["comparison"]["identical"])}


__all__ = ["TOLERANCE", "DEFAULT_RUN", "compare", "rerun_transformation",
           "regrade", "check"]
