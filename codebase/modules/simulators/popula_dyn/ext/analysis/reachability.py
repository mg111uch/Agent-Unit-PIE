"""Binder reachability audit (H14).

For every constraint we search for parameter settings where it is the binder
for a stated share of scenario-years. Two searches are combined:

1. a Latin-hypercube sweep over the registry's widened ranges (the same
   envelope the H03 results use);
2. coordinate local search on structural levers (own need/stock/service,
   competitors' need/stock) started from the best LHS witness.

A constraint that never reaches the target share is reported as `unreachable`
and listed as a structural gap. That is a finding about the engine, not an
error: no witness is invented.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import aggregate, registry, scenarios

DEFAULT_TARGET = 0.25
OWN_NEED = (1.0, 2.0, 5.0, 20.0, 100.0, 1000.0, 10000.0)
OWN_STOCK = (1.0, 0.5, 0.2, 0.05, 0.01)
OWN_SERVICE = (1.0, 0.6, 0.3, 0.1)
OTHER_NEED = (1.0, 0.6, 0.3, 0.1)
OTHER_STOCK = (1.0, 2.0, 10.0, 50.0)
DEMAND_LEVERS = ("identity", "engel")


def _run(config: Mapping[str, Any], params: Optional[Mapping[str, Any]] = None):
    cfg = copy.deepcopy(dict(config))
    cfg["scenarios"] = 1
    cfg.pop("ranges", None)
    return aggregate.AggregateModel(cfg, params).run()


def _counts(result: Mapping[str, Any]) -> Dict[str, float]:
    names = list(result["binder_names"])
    seq = np.asarray(result["binder_sequence"])
    total = max(int(seq.size), 1)
    counts = np.bincount(seq.ravel(), minlength=len(names))
    return {name: float(counts[i]) / total for i, name in enumerate(names)}


def _lever_ranges(config: Mapping[str, Any]) -> Dict[str, list]:
    """Registry ranges restricted to knobs that appear in the config."""
    loose = registry.widened_ranges()
    allowed = set(config.get("params") or {}) | set(config.get("population") or {})
    allowed |= {f"need_{n}" for n in config.get("constraints") or {}}
    allowed |= {f"{n}_service_rate" for n in config.get("constraints") or {}}
    return {k: v for k, v in loose.items()
            if k in allowed and v and v[0] is not None and v[1] is not None}


def lhs_search(config: Mapping[str, Any], *, n: int = 128, seed: int = 7
               ) -> Dict[str, Any]:
    """LHS over widened ranges; return the best witness per constraint."""
    ranges = _lever_ranges(config)
    sampled = scenarios.sample(ranges, n, "lhs", seed)
    params = {**dict(config.get("params") or {}), **sampled}
    result = _run(config, params)
    names = list(result["binder_names"])
    seq = np.asarray(result["binder_sequence"]).reshape(n, -1)
    best: Dict[str, Any] = {name: {"share": 0.0, "index": None}
                            for name in names}
    for i, name in enumerate(names):
        shares = (seq == i).mean(axis=1)
        j = int(np.argmax(shares))
        best[name] = {"share": float(shares[j]), "index": j}
    return {"n": n, "seed": seed, "ranges": ranges,
            "best": {k: {"share": round(v["share"], 4),
                         "witness": {p: float(sampled[p][v["index"]])
                                     for p in sorted(sampled)}}
                     for k, v in best.items()}}


def _state(config: Mapping[str, Any], choice: Mapping[str, Any],
           name: str, others: Sequence[str]):
    cfg = copy.deepcopy(dict(config))
    params = dict(cfg.get("params") or {})
    for lever, value in choice.items():
        if lever == "own_need":
            params[f"need_{name}"] = float(cfg["constraints"][name]["need"]) * value
        elif lever == "own_stock":
            cfg["constraints"][name]["stock"] = (
                float(cfg["constraints"][name].get("stock", 0.0)) * value)
        elif lever == "own_service":
            params[f"{name}_service_rate"] = value
        elif lever == "other_need":
            for other in others:
                params[f"need_{other}"] = (
                    float(cfg["constraints"][other]["need"]) * value)
        elif lever == "other_stock":
            for other in others:
                cfg["constraints"][other]["stock"] = (
                    float(cfg["constraints"][other].get("stock", 0.0)) * value)
        elif lever == "demand_closure":
            params["demand_closure"] = value
    return cfg, params


def _need_factors(config: Mapping[str, Any], name: str,
                  envelope: bool) -> tuple:
    """Own-need factors, optionally restricted to the registry envelope."""
    if not envelope:
        return OWN_NEED
    entry = registry.parameters().get(f"need_{name}") or {}
    bounds = entry.get("range")
    if not bounds:
        return OWN_NEED
    base = float((config["constraints"][name] or {}).get("need", 1.0))
    kept = tuple(v for v in OWN_NEED if bounds[0] <= base * v <= bounds[1])
    return kept or (1.0,)


def local_search(config: Mapping[str, Any], name: str, *, target: float,
                 passes: int = 2, envelope: bool = True) -> Dict[str, Any]:
    """Coordinate ascent on structural levers for one constraint."""
    names = sorted(config.get("constraints") or {})
    others = [x for x in names if x != name]
    levers: List[tuple] = [("own_need", _need_factors(config, name, envelope)),
                           ("own_stock", OWN_STOCK),
                           ("own_service", OWN_SERVICE),
                           ("other_need", OTHER_NEED),
                           ("other_stock", OTHER_STOCK)]
    if name == "demand":
        levers.append(("demand_closure", DEMAND_LEVERS))
    choice: Dict[str, Any] = {}
    cfg, params = _state(config, choice, name, others)
    best = _counts(_run(cfg, params)).get(name, 0.0)
    best_choice = dict(choice)
    for _ in range(max(1, passes)):
        for lever, values in levers:
            if lever == "own_stock" and name in ("labor", "demand"):
                continue
            if lever == "own_service" and name in ("labor", "demand",
                                                   "finance", "coordination"):
                continue
            trial_best, trial_choice = best, dict(choice)
            for value in values:
                trial = dict(choice)
                trial[lever] = value
                cfg, params = _state(config, trial, name, others)
                try:
                    share = _counts(_run(cfg, params)).get(name, 0.0)
                except Exception:
                    share = 0.0
                if share > trial_best + 1e-9:
                    trial_best, trial_choice = share, trial
            best, choice = trial_best, trial_choice
            best_choice = dict(choice)
        if best >= target:
            break
    return {"share": round(float(best), 4), "levers": dict(best_choice),
            "envelope": bool(envelope),
            "stopped_at_target": bool(best >= target)}


def audit(config: Mapping[str, Any], *, n: int = 128, seed: int = 7,
          target: float = DEFAULT_TARGET) -> Dict[str, Any]:
    names = sorted(config.get("constraints") or {})
    lhs = lhs_search(config, n=n, seed=seed)
    rows: Dict[str, Any] = {}
    for name in names:
        base_share = lhs["best"][name]["share"]
        local = local_search(config, name, target=target, envelope=True)
        best = max(base_share, local["share"])
        row: Dict[str, Any] = {
            "lhs_share": base_share, "local_share": local["share"],
            "best_share": round(best, 4),
            "reachable": bool(best >= target),
        }
        if local["share"] >= base_share:
            row["witness"] = {"search": "local", "levers": local["levers"],
                              "envelope": True}
        else:
            row["witness"] = {"search": "lhs",
                              "params": lhs["best"][name]["witness"],
                              "envelope": True}
        row["within_registry_envelope"] = True
        if not row["reachable"]:
            extreme = local_search(config, name, target=target, envelope=False)
            if extreme["share"] >= target:
                row.update({"reachable": True, "best_share": extreme["share"],
                            "local_share": extreme["share"],
                            "within_registry_envelope": False,
                            "witness": {"search": "local",
                                        "levers": extreme["levers"],
                                        "envelope": False}})
                base_need = float((config["constraints"][name] or {}).get(
                    "need", 1.0))
                factor = float(extreme["levers"].get("own_need", 1.0))
                row["gap"] = (f"reachable only at need_{name}="
                              f"{base_need * factor:g}, outside the registry "
                              f"envelope: units mismatch")
            else:
                row["witness"] = None
                row["gap"] = "no setting reached the target binder share"
        rows[name] = row
    unreachable = [k for k, v in rows.items() if not v["reachable"]]
    structural = [k for k, v in rows.items()
                  if not v["reachable"] or not v.get("within_registry_envelope",
                                                     True)]
    return {"target_share": target, "lhs": {"n": lhs["n"], "seed": lhs["seed"]},
            "constraints": rows, "unreachable": unreachable,
            "structural_gaps": structural}


def render(report: Mapping[str, Any]) -> str:
    lines = [f"BINDER REACHABILITY (target share {report['target_share']:.0%})", ""]
    for name, row in report["constraints"].items():
        flag = "reachable" if row["reachable"] else "UNREACHABLE"
        lines.append(f"{name:<13} {flag:<11} best={row['best_share']:.1%} "
                     f"lhs={row['lhs_share']:.1%} local={row['local_share']:.1%}")
    if report["structural_gaps"]:
        lines += ["", "structural gaps: " + ", ".join(report["structural_gaps"])]
        for name in report["structural_gaps"]:
            gap = report["constraints"][name].get("gap")
            if gap:
                lines.append(f"  {name}: {gap}")
    return "\n".join(lines)


__all__ = ["DEFAULT_TARGET", "lhs_search", "local_search", "audit", "render"]
