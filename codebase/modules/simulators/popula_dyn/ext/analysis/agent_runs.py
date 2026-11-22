"""Agent-level runs of aggregate scenarios and the adoption=0 equivalence check.

Two jobs (H10):

1. Take a few aggregate sweep scenarios, rerun each deterministically, and drive
   the H09 agent demography on the same output path. In expectation mode the
   agent population must match the aggregate; the residual is reported rather
   than hidden. Person mode is allowed to diverge because births and deaths are
   sampled; that divergence is also reported.
2. Check that `futuristic(adoption=0)` and the urban pack give the same results
   at agent level and at aggregate level, within a stated tolerance.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import packs
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
from modules.simulators.popula_dyn.ext.humans import (agents, demography, fidelity,
                                                        welfare)


def _labor_need(model: AggregateModel) -> float:
    if "need_labor" in model.params:
        return float(np.asarray(model.params["need_labor"]).reshape(-1)[0])
    if "labor" in model.constraints:
        return float(model.constraints["labor"].need)
    return 0.0


def _population_config(config: Mapping[str, Any]) -> Mapping[str, Any]:
    return dict(config.get("population") or {})


def _agent_profile(config: Mapping[str, Any], params: Mapping[str, Any], *,
                   seed: int = 0, n_agents: int = 2000,
                   stochastic: bool = False, tolerance: float = 1e-6,
                   horizon: Optional[int] = None) -> Dict[str, Any]:
    cfg = {**dict(config), "scenarios": 1}
    if horizon:
        cfg["horizon_years"] = int(horizon)
        cfg["record_every_years"] = 1
    model = AggregateModel(cfg, params)
    report = model.run()
    population = _population_config(cfg)
    merged_params = {**dict(cfg.get("params") or {}), **dict(params or {})}
    state = agents.AgentState.create(int(n_agents), seed=seed)
    check = demography.consistency_check(
        report, state,
        birth_rate=float(population.get("birth_rate", 0.018)),
        death_rate=float(population.get("death_rate", 0.007)),
        area_km2=float(population.get("area_km2", 1.0)),
        mechanisms=tuple(population.get("mechanisms") or ()),
        params=merged_params, labor_need=_labor_need(model),
        tolerance=float(tolerance))
    if stochastic:
        demo = demography.Demography(
            agents.AgentState.create(int(n_agents), seed=seed),
            demography.DemographyConfig(
                birth_rate=float(population.get("birth_rate", 0.018)),
                death_rate=float(population.get("death_rate", 0.007)),
                area_km2=float(population.get("area_km2", 1.0)),
                mechanisms=tuple(population.get("mechanisms") or ()),
                params=merged_params, labor_need=_labor_need(model),
                stochastic=True, seed=seed,
                initial_population=float(check["aggregate_population"][0])))
        initial_output = float(np.asarray(report["initial_output"]).reshape(-1)[0])
        outputs = np.asarray(report["multiple_trajectory"])[0] * initial_output
        demo.simulate(check["years"], outputs=outputs[:check["years"]])
        check["agent_population"] = ([demo.config.initial_population]
                                     + [row["population"] for row in demo.history])
        check["mode"] = "stochastic"
        check["passed"] = False
    aggregate = np.asarray(check["aggregate_population"], dtype=float)
    agent = np.asarray(check["agent_population"], dtype=float)
    relative = np.abs(agent - aggregate) / np.maximum(np.abs(aggregate), 1e-12)
    return {
        "check": check,
        "report": report,
        "aggregate_population": aggregate.tolist(),
        "agent_population": agent.tolist(),
        "max_relative_error": float(relative.max()) if len(relative) else 0.0,
        "final_relative_gap": float(relative[-1]) if len(relative) else 0.0,
        "state_summary": state.summary(),
        "welfare": welfare.summarize(state.welfare_dims()),
        "fidelity": fidelity.FidelityModel(state).summary(),
    }


def pick(records: Sequence[Mapping[str, Any]], k: int = 3) -> List[int]:
    """Choose low / median / high final-multiple scenarios deterministically."""
    if not records:
        raise ValueError("no scenario records to select from")
    order = sorted(range(len(records)),
                   key=lambda i: (records[i]["final_multiple"], i))
    if int(k) >= len(order):
        return order
    wanted = 1 if int(k) == 1 else int(k)
    positions = [int(round(p)) for p in np.linspace(0, len(order) - 1, wanted)]
    out: List[int] = []
    for position in positions:
        index = order[position]
        if index not in out:
            out.append(index)
    return out


def run_scenario(record: Mapping[str, Any], config: Mapping[str, Any], *,
                 base_params: Optional[Mapping[str, Any]] = None,
                 seed: int = 0, n_agents: int = 2000,
                 stochastic: bool = False, tolerance: float = 1e-6,
                 horizon: Optional[int] = None) -> Dict[str, Any]:
    """Rerun one sweep record and compare agent demography with the aggregate."""
    params = {**dict(base_params or {}), **dict(record.get("params") or {})}
    profile = _agent_profile(config, params, seed=seed, n_agents=n_agents,
                             stochastic=stochastic, tolerance=tolerance,
                             horizon=horizon)
    profile.update({
        "scenario": {key: record.get(key) for key in
                     ("final_multiple", "final_population", "sustainable",
                      "binder_sequence", "params")},
        "mode": profile["check"]["mode"],
        "matched": bool(profile["max_relative_error"] <= float(tolerance)),
        "label": "MECHANISTIC_SCENARIO",
    })
    return profile


def run_selected(records: Sequence[Mapping[str, Any]],
                 config: Mapping[str, Any], *, k: int = 3,
                 base_params: Optional[Mapping[str, Any]] = None,
                 seed: int = 0, n_agents: int = 2000,
                 stochastic: bool = False, tolerance: float = 1e-6,
                 horizon: Optional[int] = None) -> Dict[str, Any]:
    indices = pick(records, k)
    runs = []
    for index in indices:
        run = run_scenario(records[index], config, base_params=base_params,
                           seed=seed, n_agents=n_agents,
                           stochastic=stochastic, tolerance=tolerance,
                           horizon=horizon)
        run["index"] = int(index)
        runs.append(run)
    worst = max((r["max_relative_error"] for r in runs), default=0.0)
    return {"n": len(runs), "indices": indices, "seed": int(seed),
            "mode": "stochastic" if stochastic else "expectation",
            "tolerance": float(tolerance), "worst_relative_error": worst,
            "all_matched": all(r["matched"] for r in runs), "runs": runs}


def _max_abs_diff(a: Any, b: Any) -> float:
    left = np.asarray(a, dtype=float)
    right = np.asarray(b, dtype=float)
    if left.shape != right.shape:
        return float("inf")
    if left.size == 0:
        return 0.0
    return float(np.max(np.abs(left - right)))


def equivalence_check(*, seed: int = 0, n_agents: int = 1000,
                      tolerance: float = 1e-9,
                      horizon: Optional[int] = None) -> Dict[str, Any]:
    """Compare urban with futuristic(adoption=0) on shared statistics."""
    urban_config, urban_params = packs.build("urban")
    future_config, future_params = packs.build("futuristic", 0.0)
    urban = _agent_profile(urban_config, urban_params, seed=seed,
                           n_agents=n_agents, tolerance=tolerance,
                           horizon=horizon)
    future = _agent_profile(future_config, future_params, seed=seed,
                            n_agents=n_agents, tolerance=tolerance,
                            horizon=horizon)
    aggregate = {
        "multiple": _max_abs_diff(urban["report"]["multiple_trajectory"],
                                  future["report"]["multiple_trajectory"]),
        "population": _max_abs_diff(urban["report"]["population_trajectory"],
                                    future["report"]["population_trajectory"]),
        "final_multiple": _max_abs_diff(urban["report"]["final_multiple"],
                                        future["report"]["final_multiple"]),
        "final_population": _max_abs_diff(urban["report"]["final_population"],
                                          future["report"]["final_population"]),
    }
    agent = {
        "population": _max_abs_diff(urban["agent_population"],
                                    future["agent_population"]),
        "welfare_mean": max(abs(float(urban["welfare"][name]["mean"])
                                - float(future["welfare"][name]["mean"]))
                            for name in welfare.DIMENSIONS),
    }
    worst = max([*aggregate.values(), *agent.values()])
    return {
        "tolerance": float(tolerance), "seed": int(seed),
        "n_agents": int(n_agents),
        "urban_pack": urban_config.get("meta", {}).get("pack"),
        "future_pack": future_config.get("meta", {}).get("pack"),
        "adoption": 0.0,
        "aggregate_max_abs_diff": aggregate,
        "agent_max_abs_diff": agent,
        "worst_abs_diff": worst,
        "passed": bool(worst <= float(tolerance)),
        "label": "MECHANISTIC_SCENARIO",
        "note": ("adoption=0 removes every futuristic override, so equality is "
                 "expected exactly; a failure means an unexpected code path"),
    }


def futuristic_differs(*, adoption: float = 1.0, seed: int = 0,
                       n_agents: int = 500) -> Dict[str, Any]:
    """Sanity guard: a positive adoption level must change the result."""
    urban_config, urban_params = packs.build("urban")
    cfg, params = packs.build("futuristic", adoption)
    urban = _agent_profile(urban_config, urban_params, seed=seed,
                           n_agents=n_agents)
    future = _agent_profile(cfg, params, seed=seed, n_agents=n_agents)
    diff = _max_abs_diff(urban["report"]["final_multiple"],
                         future["report"]["final_multiple"])
    return {"adoption": float(adoption), "final_multiple_diff": diff,
            "differs": bool(diff > 1e-6)}


def render(report: Mapping[str, Any]) -> str:
    if "runs" in report:
        lines = [f"AGENT RUNS — {report['n']} scenarios, mode="
                 f"{report['mode']}, seed={report['seed']}",
                 f"{'idx':>4} {'final x':>10} {'agg pop':>12} {'agent pop':>12} "
                 f"{'max rel':>10} {'matched':>8}"]
        for run in report["runs"]:
            lines.append(
                f"{run['index']:>4} {run['scenario']['final_multiple']:>10.1f} "
                f"{run['aggregate_population'][-1]:>12,.0f} "
                f"{run['agent_population'][-1]:>12,.0f} "
                f"{run['max_relative_error']:>10.2e} "
                f"{'yes' if run['matched'] else 'no':>8}")
        return "\n".join(lines)
    lines = [f"ADOPTION=0 EQUIVALENCE — tolerance {report['tolerance']:.0e}",
             f"aggregate max abs diff: {report['aggregate_max_abs_diff']}",
             f"agent max abs diff: {report['agent_max_abs_diff']}",
             f"worst {report['worst_abs_diff']:.3e} -> "
             f"{'PASSED' if report['passed'] else 'FAILED'}"]
    return "\n".join(lines)


__all__ = ["pick", "run_scenario", "run_selected", "equivalence_check",
           "futuristic_differs", "render"]
