"""'What must be true' conditions for dual-pass targets (H10).

Given a sweep table, find small conjunctions of parameter bounds that every
successful scenario satisfies (`>=` the passing minimum or `<=` the passing
maximum). Conditions are **necessary within the sampled envelope**, never causal
claims, and if no scenario reaches a target the honest answer is `reachable:
false` rather than an invented recipe.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence

import numpy as np


def _numeric_keys(records: Sequence[Mapping[str, Any]]) -> List[str]:
    keys = None
    for record in records:
        current = {k for k, v in (record.get("params") or {}).items()
                   if isinstance(v, (int, float, np.number))}
        keys = current if keys is None else keys & current
    return sorted(keys or [])


def target_report(records: Sequence[Mapping[str, Any]], target: int = 100, *,
                  max_conditions: int = 3,
                  key: Optional[str] = None) -> Dict[str, Any]:
    if not records:
        raise ValueError("condition analysis needs at least one record")
    flag = key or f"dual_pass_{int(target)}x"
    passed = np.asarray([bool(record.get(flag)) for record in records])
    n = len(records)
    n_pass = int(passed.sum())
    base = {"target": flag, "n": n, "n_pass": n_pass,
            "share_pass": round(n_pass / n, 4)}
    if n_pass == 0:
        return {**base, "reachable": False,
                "reason": (f"no sampled scenario reaches {flag} within the "
                           f"sampled envelope"),
                "conditions": [], "sufficient": False,
                "remaining_failures": n}
    if n_pass == n:
        return {**base, "reachable": True, "conditions": [], "sufficient": True,
                "remaining_failures": 0,
                "note": "every sampled scenario passes; conditions are vacuous"}

    keys = _numeric_keys(records)
    X = np.asarray([[float(r["params"][k]) for k in keys] for r in records])
    remaining = ~passed
    total_fail = int(remaining.sum())
    conditions: List[Dict[str, Any]] = []
    for _ in range(max(0, int(max_conditions))):
        if not remaining.any():
            break
        best = None
        for j, feature in enumerate(keys):
            values = X[:, j]
            passing = values[passed]
            low, high = float(np.min(passing)), float(np.max(passing))
            for operator, threshold in ((">=", low), ("<=", high)):
                violated = values < threshold if operator == ">=" else values > threshold
                removed = int(np.sum(violated & remaining))
                if removed == 0:
                    continue
                candidate = (removed, -float(np.median(values)), feature,
                             operator, threshold, violated)
                if best is None or candidate[:3] > best[:3]:
                    best = candidate
        if best is None:
            break
        removed, _, feature, operator, threshold, violated = best
        index = keys.index(feature)
        fails = X[~passed, index]
        conditions.append({
            "parameter": feature, "operator": operator,
            "value": round(float(threshold), 6),
            "removed_failures": int(removed),
            "pass_range": [round(float(X[passed, index].min()), 6),
                           round(float(X[passed, index].max()), 6)],
            "fail_range": ([round(float(fails.min()), 6),
                            round(float(fails.max()), 6)]
                           if len(fails) else None),
            "sampled_range": [round(float(X[:, index].min()), 6),
                              round(float(X[:, index].max()), 6)]})
        remaining &= ~violated

    excluded = total_fail - int(remaining.sum())
    return {**base, "reachable": True, "conditions": conditions,
            "sufficient": bool(not remaining.any()),
            "remaining_failures": int(remaining.sum()),
            "fail_excluded_fraction": round(excluded / max(1, total_fail), 4),
            "note": ("necessary conditions inside the sampled envelope; "
                     "sufficiency is reported separately and is not causality")}


def analyse(records: Sequence[Mapping[str, Any]], *,
            targets: Sequence[int] = (100, 1000),
            labels: Optional[Sequence[Any]] = None) -> Dict[str, Any]:
    report: Dict[str, Any] = {
        "n": len(records),
        "targets": {str(int(t)): target_report(records, int(t))
                    for t in targets}}
    if labels is not None:
        labels = [str(label) for label in labels]
        groups: Dict[str, List[Mapping[str, Any]]] = {}
        for label, record in zip(labels, records):
            groups.setdefault(label, []).append(record)
        report["by_regime"] = {
            name: {str(int(t)): target_report(rows, int(t))
                   for t in targets}
            for name, rows in sorted(groups.items())}
    return report


def render(report: Mapping[str, Any]) -> str:
    lines = ["WHAT MUST BE TRUE (necessary conditions, sampled envelope)"]
    for target, row in report["targets"].items():
        lines.append("")
        lines.append(f"{target}x dual pass: {row['n_pass']}/{row['n']} "
                     f"({row['share_pass']:.1%})")
        if not row.get("reachable"):
            lines.append(f"  NOT REACHED — {row['reason']}")
            continue
        if not row["conditions"]:
            lines.append("  no restrictive condition (all scenarios pass)")
            continue
        for cond in row["conditions"]:
            lines.append(f"  {cond['parameter']} {cond['operator']} "
                         f"{cond['value']:.6g}  "
                         f"(pass range {cond['pass_range']}, "
                         f"sampled {cond['sampled_range']})")
        lines.append(f"  sufficient: {row['sufficient']} | "
                     f"failures excluded: "
                     f"{row['fail_excluded_fraction']:.0%}")
    if report.get("by_regime"):
        lines.append("")
        lines.append("PER REGIME")
        for name, rows in report["by_regime"].items():
            parts = [f"{t}x {v['n_pass']}/{v['n']}" for t, v in rows.items()]
            lines.append(f"  {name}: " + ", ".join(parts))
    return "\n".join(lines)


__all__ = ["target_report", "analyse", "render"]
