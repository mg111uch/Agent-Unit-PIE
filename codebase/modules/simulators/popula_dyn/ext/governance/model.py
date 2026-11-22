"""Closed-loop governance runs and coordination coupling (H15).

A `GovernanceModel` observes the transformation path with delay/noise, asks a
governor for proposal envelopes, applies the funded/approved policy, and lets
the governance state drive the H03 `coordination` constraint. `NullGovernor`
skips the overlay so it is byte-for-byte the H14 baseline control.

Every result is `MECHANISTIC_SCENARIO`; reports describe model behaviour, never
real-world policy advice.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import packs, transformation
from modules.simulators.popula_dyn.ext.analysis import reachability
from modules.simulators.popula_dyn.ext.governance import actions
from modules.simulators.popula_dyn.ext.governance import config as gov_config
from modules.simulators.popula_dyn.ext.governance.state import (
    GovernanceState, inequality_proxy)

LABEL = "MECHANISTIC_SCENARIO"


def _welfare(result: Mapping[str, Any], cfg: Mapping[str, Any],
             year: int) -> Dict[str, float]:
    multiple = np.asarray(result["multiple_trajectory"], dtype=float)[0]
    output = np.asarray(result["output_trajectory"], dtype=float)[0]
    population = np.asarray(result["population_trajectory"], dtype=float)[0]
    unemployment = np.asarray(result["unemployment_rate_trajectory"],
                              dtype=float)[0]
    adoption = np.asarray(result["adoption_trajectory"], dtype=float)[0]
    stranded = np.asarray(result["stranded_assets_trajectory"], dtype=float)[0]
    area = float((cfg.get("population") or {}).get("area_km2", 1.0))
    idx = min(max(int(year), 0), len(multiple) - 1)
    from modules.simulators.popula_dyn.ext.analysis import welfare_map
    consumption = welfare_map.consumption_per_capita(output, population)
    health_index = 1.0 + 4.0 * adoption
    dims = welfare_map.decoupled_dimensions(
        multiple, unemployment, adoption, population / max(area, 1e-12),
        stranded, consumption_index=consumption, health_index=health_index)
    return {k: round(float(v[idx]), 4) for k, v in dims.items()}


def observation_at(result: Mapping[str, Any], year: int,
                   cfg: Mapping[str, Any], state: GovernanceState) -> Dict[str, Any]:
    multiple = np.asarray(result["multiple_trajectory"], dtype=float)[0]
    output = np.asarray(result["output_trajectory"], dtype=float)[0]
    population = np.asarray(result["population_trajectory"], dtype=float)[0]
    unemployment = np.asarray(result["unemployment_rate_trajectory"],
                              dtype=float)[0]
    binder = str(result["binder_names"][int(
        np.asarray(result["binder_sequence"])[0, min(year, len(multiple) - 1)])])
    idx = min(max(int(year), 0), len(multiple) - 1)
    welfare = _welfare(result, cfg, idx)
    return {"year": int(idx), "output": float(output[idx]),
            "multiple": float(multiple[idx]),
            "population": float(population[idx]),
            "unemployment_rate": float(unemployment[idx]),
            "welfare": welfare,
            "inequality": inequality_proxy(unemployment[idx]),
            "fiscal_capacity": state.fiscal_capacity,
            "legitimacy": state.legitimacy,
            "implementation_gap": state.implementation_gap,
            "institutional_capacity": state.institutional_capacity,
            "binder": binder}


def _apply_action(action: Mapping[str, Any], state: GovernanceState,
                  cfg: Mapping[str, Any], output: float,
                  approval: Optional[Any]) -> Dict[str, Any]:
    check = actions.validate_action(action)
    policy = actions.policy_from_action(action)
    budget = float(action.get("budget_paise", 0.0) or 0.0)
    limit = state.max_budget_paise(output, years=1)
    over_budget = budget > max(limit, 1.0)
    gate = {"required": False, "approved": True, "reason": "no gate"}
    if approval is not None:
        gate = approval.check(action, state.fiscal_capacity, output)
    return {"valid": bool(check["ok"]), "errors": check["errors"],
            "policy": policy, "budget_paise": budget,
            "budget_limit_paise": limit, "budget_violation": over_budget,
            "approval": gate,
            "applied": bool(check["ok"] and gate["approved"]
                            and not over_budget and policy)}


def governed_run(governor: Any, config: Optional[Mapping[str, Any]] = None, *,
                 horizon: int = 50, policy: Any = "balanced",
                 city_state: Optional[Mapping[str, Any]] = None,
                 gov_config: Optional[Mapping[str, Any]] = None,
                 seed: int = 0,
                 decision_years: Sequence[int] = (0,),
                 approval: Optional[Any] = None) -> Dict[str, Any]:
    """Run one governor loop and return the final path plus a governance log."""
    cfg = dict(config) if config is not None else packs.build("urban")[0]
    cfg["horizon_years"] = int(horizon)
    cfg["record_every_years"] = 1
    state = GovernanceState.from_config(
        gov_config if gov_config is not None else cfg.get("governance"))
    start = dict(city_state or transformation.city_start_state("model", cfg))
    current = transformation.make_policy(policy)
    decisions: list = []

    for year in sorted({int(y) for y in decision_years}):
        run_cfg = state.coordination_overlay(cfg) if governor.active else dict(cfg)
        result = transformation.TransformationModel(
            run_cfg, policy=current, city_state=start).run()
        obs = observation_at(result, year, cfg, state)
        state.update_legitimacy(obs["welfare"], obs["inequality"])
        state.fiscal(obs["output"])
        obs.update({"fiscal_capacity": state.fiscal_capacity,
                    "legitimacy": state.legitimacy,
                    "implementation_gap": state.implementation_gap,
                    "institutional_capacity": state.institutional_capacity})
        observed = governor.observe(obs)
        raw_actions = governor.act(observed, governor.rng) or []
        applied, records = [], []
        for action in raw_actions:
            record = _apply_action(action, state, cfg, obs["output"], approval)
            records.append(record)
            if record["applied"]:
                current = {**current, **record["policy"]}
                applied.append(action)
        state.update_implementation(float(current.get("investment_share", 0.0)))
        train = float(current.get("retraining_share", 0.0))
        state.advance_institutions(train, 0.5 * train)
        state.record(year, obs, raw_actions)
        decisions.append({"year": year, "actions": len(raw_actions),
                          "applied": len(applied), "records": records,
                          "policy": dict(current),
                          "state_after": state.compact()})

    final_cfg = state.coordination_overlay(cfg) if governor.active else dict(cfg)
    final = transformation.TransformationModel(
        final_cfg, policy=current, city_state=start).run()
    final["governance"] = {
        "governor": getattr(governor, "name", type(governor).__name__),
        "active": bool(governor.active),
        "config": dict(state.cfg),
        "state": state.compact(),
        "history": state.history,
        "decisions": decisions,
        "coordination_form": state.cfg["coordination_form"],
        "coordination_factor": state.coordination_factor(),
        "fiscal_capacity": state.fiscal_capacity,
        "implementation_gap": state.implementation_gap,
        "policy": dict(current),
        "decision_years": list(decision_years),
        "seed": int(seed),
        "label": LABEL,
    }
    return final


def coordination_reachability(config: Optional[Mapping[str, Any]] = None, *,
                              gov_config: Optional[Mapping[str, Any]] = None,
                              n: int = 64, target: float = 0.25) -> Dict[str, Any]:
    """Rerun the H14 reachability audit on the governed coordination overlay."""
    cfg = dict(config) if config is not None else packs.build("urban")[0]
    state = GovernanceState.from_config(gov_config)
    state.institutional_capacity = 0.1
    state.implementation_gap = 0.55
    governed = state.coordination_overlay(cfg)
    report = reachability.audit(governed, n=n, target=target)
    row = report["constraints"]["coordination"]
    return {"coordination": row, "reachable": bool(row["reachable"]),
            "state": state.compact(), "target_share": target,
            "structural_gaps": report["structural_gaps"],
            "label": LABEL}


__all__ = ["LABEL", "observation_at", "governed_run",
           "coordination_reachability"]
