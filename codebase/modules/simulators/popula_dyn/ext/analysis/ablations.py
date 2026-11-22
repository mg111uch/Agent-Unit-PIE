"""Structural ablations over registry forms (H10).

Rerun the same sweep with every population-mechanism form switched to each
alternative in `forms.FORM_NAMES`, then keep only conclusions whose direction is
stable across all variants. A target that passes in one form family and fails in
another is reported as `variant_dependent`, not as a result.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Mapping, Optional, Sequence

from modules.simulators.popula_dyn.ext import forms, scenarios

FORM_KEYS = ("density_form", "transition_form", "role_form")
METRICS = ("share_sustainable", "share_reach_100x", "share_reach_1000x",
           "share_dual_pass_100x", "share_dual_pass_1000x")
MAGNITUDE_TOLERANCE = 0.10


def variant_config(config: Mapping[str, Any], form: str,
                   keys: Sequence[str] = FORM_KEYS) -> Dict[str, Any]:
    if form not in forms.FORM_NAMES:
        raise ValueError(f"unknown form {form!r}; choose {forms.FORM_NAMES}")
    out = copy.deepcopy(dict(config))
    params = dict(out.get("params") or {})
    changed = [key for key in keys if key in params]
    for key in changed:
        params[key] = form
    out["params"] = params
    out["ablation"] = {"form": form, "keys": changed}
    return out


def _metrics(result: Mapping[str, Any]) -> Dict[str, Optional[float]]:
    summary = scenarios.summary(result)
    return {name: summary.get(name) for name in METRICS}


def conclude(rows: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    conclusions: Dict[str, Any] = {}
    for metric in METRICS:
        values = [float((row.get("metrics") or {}).get(metric) or 0.0)
                  for row in rows]
        if not values:
            continue
        if all(v > 0 for v in values):
            verdict = "robust_positive"
        elif all(v == 0 for v in values):
            verdict = "robust_absent"
        else:
            verdict = "variant_dependent"
        spread = max(values) - min(values)
        conclusions[metric] = {
            "verdict": verdict, "min": round(min(values), 6),
            "max": round(max(values), 6), "spread": round(spread, 6),
            "magnitude_stable": bool(spread <= MAGNITUDE_TOLERANCE),
            "values": {row["form"]: round(v, 6) for row, v in zip(rows, values)}}
    return conclusions


def run_variants(config: Mapping[str, Any], *, n: int = 128, seed: int = 0,
                 method: Optional[str] = None,
                 variants: Sequence[str] = forms.FORM_NAMES,
                 keys: Sequence[str] = FORM_KEYS) -> Dict[str, Any]:
    rows: List[Dict[str, Any]] = []
    for form in variants:
        cfg = variant_config(config, form, keys)
        result = scenarios.run_sweep(cfg, n=n, method=method, seed=seed)
        rows.append({"form": form,
                     "changed_keys": cfg["ablation"]["keys"],
                     "metrics": _metrics(result)})
    conclusions = conclude(rows)
    robust = [name for name, row in conclusions.items()
              if row["verdict"] in ("robust_positive", "robust_absent")]
    return {"n": int(n), "seed": int(seed), "forms": list(variants),
            "variants": rows, "conclusions": conclusions,
            "robust_conclusions": robust,
            "table": {name: {row["form"]: row["metrics"].get(name) for row in rows}
                      for name in METRICS}}


def render(report: Mapping[str, Any]) -> str:
    forms_ = report["forms"]
    lines = [f"ABLATIONS — n={report['n']} seed={report['seed']} "
             f"forms={', '.join(forms_)}", ""]
    header = f"{'metric':26}" + "".join(f"{form:>12}" for form in forms_)
    lines += [header, "-" * len(header)]
    for metric in METRICS:
        row = report["table"].get(metric) or {}
        cells = "".join(f"{(row.get(form) or 0.0):>12.4f}" for form in forms_)
        lines.append(f"{metric:26}{cells}")
    lines += ["", "ROBUST CONCLUSIONS"]
    for name in report["robust_conclusions"]:
        row = report["conclusions"][name]
        lines.append(f"  {name}: {row['verdict']} "
                     f"(min {row['min']}, max {row['max']}) "
                     f"magnitude_stable={row.get('magnitude_stable')}")
    dependent = [name for name, row in report["conclusions"].items()
                 if row["verdict"] == "variant_dependent"]
    if dependent:
        lines.append("  variant-dependent (not kept): " + ", ".join(dependent))
    unstable = [name for name, row in report["conclusions"].items()
                if row["verdict"] != "variant_dependent"
                and not row.get("magnitude_stable", True)]
    if unstable:
        lines.append("  direction robust, magnitude sensitive: "
                     + ", ".join(unstable))
    return "\n".join(lines)


__all__ = ["FORM_KEYS", "METRICS", "MAGNITUDE_TOLERANCE", "variant_config",
           "conclude", "run_variants", "render"]
