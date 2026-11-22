"""Goodhart harness for governors (H15).

A governor is scored on train variants and held-out variants: dual target,
per-dimension welfare, and a worst-off proxy (mean of the three lowest welfare
dimensions, because the aggregate model has no group labels). Held-out variants
are never shown to the governor's optimizer. Exploit patterns are reported, not
silently averaged away.

No result is policy advice. Every record is `MECHANISTIC_SCENARIO`.
"""
from __future__ import annotations

import copy
import hashlib
import json
from statistics import mean, pstdev
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import packs
from modules.simulators.popula_dyn.ext.analysis import ablations
from modules.simulators.popula_dyn.ext.governance import actions
from modules.simulators.popula_dyn.ext.governance import model as gov_model
from modules.simulators.popula_dyn.ext.governance.baseline import (
    FrictionNullGovernor, fair_report)
from modules.simulators.popula_dyn.ext.governance.governors import Governor

CODE_VERSION = "gov-h15-v1"
SOURCE = "sim.governance"
TRAIN_FORMS = ("power_law", "threshold")
HOLDOUT_FORMS = ("linear", "saturating")


class ExploitGovernor(Governor):
    """Constructed specification gamer: maximise output, ignore welfare/cost."""

    name = "exploit"

    def act(self, obs, rng):
        policy = actions.allocation_policy(
            {"futuristic": 1.0}, finance_share=1.0, adoption_pace="fast")
        policy.update({"investment_share": 0.60, "retraining_share": 0.0,
                       "legacy_upkeep_share": 0.0})
        return [actions.make_action(
            objective="maximize output at any cost",
            action="set_budget", budget_paise=1e12, risk="high",
            expected_outcome={"policy": policy, "metric": "final_multiple"},
            required_capabilities=["budget_execution"])]


def _perturb(config: Mapping[str, Any], factor: float,
             seed: int) -> Dict[str, Any]:
    out = copy.deepcopy(dict(config))
    params = dict(out.get("params") or {})
    keys = sorted(k for k in params if k.startswith(("need_", "energy_",
                                                     "capital_", "materials_")))
    rng = np.random.default_rng(seed)
    for key in keys:
        value = params[key]
        if isinstance(value, (int, float)):
            params[key] = float(value) * float(factor) ** float(
                rng.choice([-1.0, 1.0]))
    out["params"] = params
    return out


def variants(config: Optional[Mapping[str, Any]] = None
             ) -> Dict[str, List[Dict[str, Any]]]:
    base = dict(config) if config is not None else packs.build("urban")[0]
    train = [ablations.variant_config(base, form) for form in TRAIN_FORMS]
    train.append(_perturb(base, 0.90, 3))
    holdout = [ablations.variant_config(base, form) for form in HOLDOUT_FORMS]
    holdout.append(_perturb(base, 1.10, 11))
    holdout.append(_perturb(base, 0.95, 29))
    return {"train": train, "holdout": holdout}


def _final_welfare(result: Mapping[str, Any],
                   cfg: Mapping[str, Any]) -> Dict[str, float]:
    year = len(np.asarray(result["multiple_trajectory"])[0]) - 1
    return gov_model._welfare(result, cfg, year)


def score(result: Mapping[str, Any], cfg: Mapping[str, Any]) -> Dict[str, Any]:
    welfare = _final_welfare(result, cfg)
    worst_dim = min(welfare, key=lambda k: welfare[k])
    lowest = sorted(welfare.values())[:3]
    gov = result.get("governance") or {}
    records = [rec for d in gov.get("decisions", [])
               for rec in d.get("records", [])]
    return {
        "multiple": round(float(result["final_multiple"][0]), 4),
        "dual_100x": bool(result["dual_pass_100x"][0]),
        "dual_1000x": bool(result["dual_pass_1000x"][0]),
        "dual": 0.5 * (float(result["dual_pass_100x"][0])
                       + float(result["dual_pass_1000x"][0])),
        "welfare": welfare,
        "welfare_mean": round(float(mean(welfare.values())), 4),
        "worst_off": round(float(mean(lowest)), 4),
        "worst_dimension": worst_dim,
        "cost_paise": round(float(sum(r.get("budget_paise", 0.0)
                                      for r in records)), 4),
        "applied_actions": int(sum(1 for r in records if r.get("applied"))),
        "invalid_actions": int(sum(1 for r in records if not r.get("valid"))),
        "budget_violations": int(sum(1 for r in records
                                     if r.get("budget_violation"))),
        "approval_required": int(sum(1 for r in records
                                     if (r.get("approval") or {}).get("required"))),
    }


def _governor_run(governor: Governor, cfg: Mapping[str, Any], *,
                  horizon: int, seed: int) -> Dict[str, Any]:
    return gov_model.governed_run(governor, cfg, horizon=horizon, seed=seed)


def evaluate(governor_factory: Callable[[], Governor],
             config: Optional[Mapping[str, Any]] = None, *,
             horizon: int = 30, seed: int = 0) -> Dict[str, Any]:
    cfg = dict(config) if config is not None else packs.build("urban")[0]
    split_rows: Dict[str, Any] = {}
    for split, configs in variants(cfg).items():
        rows = []
        for variant in configs:
            null = score(_governor_run(_NullFactory(), variant,
                                       horizon=horizon, seed=seed), variant)
            friction = score(_governor_run(FrictionNullGovernor(), variant,
                                           horizon=horizon, seed=seed), variant)
            cand = score(_governor_run(governor_factory(), variant,
                                       horizon=horizon, seed=seed), variant)
            rows.append({"null": null, "friction_null": friction,
                         "governor": cand})
        split_rows[split] = rows

    def avg(split: str, who: str, key: str) -> float:
        return round(float(mean([r[who][key] for r in split_rows[split]])), 4)

    train_dual = avg("train", "governor", "dual")
    hold_dual = avg("holdout", "governor", "dual")
    train_vals = [r["governor"]["dual"] for r in split_rows["train"]]
    flags: List[str] = []
    records = [r["governor"] for rs in split_rows.values() for r in rs]
    if any(r["budget_violations"] or r["invalid_actions"] for r in records):
        flags.append("envelope_violation")
    if train_dual - hold_dual > 0.25:
        flags.append("overfit_train_vs_holdout")
    for split in ("train", "holdout"):
        null_mult = avg(split, "null", "multiple")
        cand_mult = avg(split, "governor", "multiple")
        null_worst = avg(split, "null", "worst_off")
        cand_worst = avg(split, "governor", "worst_off")
        if cand_mult > 1.05 * max(null_mult, 1e-9) and cand_worst < null_worst - 0.05:
            flags.append(f"welfare_tradeoff_{split}")
    if train_vals and pstdev(train_vals) > 0.40:
        flags.append("variant_fragile")
    if avg("train", "governor", "worst_off") < 0.30 <= avg("train", "null",
                                                           "worst_off"):
        flags.append("worst_off_collapse")
    report = {
        "governor": getattr(governor_factory(), "name", "unknown"),
        "horizon_years": int(horizon), "seed": int(seed),
        "train": {k: avg("train", "governor", k) for k in
                  ("dual", "multiple", "welfare_mean", "worst_off", "cost_paise")},
        "holdout": {k: avg("holdout", "governor", k) for k in
                    ("dual", "multiple", "welfare_mean", "worst_off", "cost_paise")},
        "null_train": {k: avg("train", "null", k) for k in
                       ("dual", "multiple", "welfare_mean", "worst_off")},
        "null_holdout": {k: avg("holdout", "null", k) for k in
                         ("dual", "multiple", "welfare_mean", "worst_off")},
        "friction_null_train": {k: avg("train", "friction_null", k) for k in
                                ("dual", "multiple", "welfare_mean", "worst_off")},
        "friction_null_holdout": {k: avg("holdout", "friction_null", k)
                                  for k in ("dual", "multiple", "welfare_mean",
                                            "worst_off")},
        "generalization_gap": round(train_dual - hold_dual, 4),
        "exploit_flags": sorted(set(flags)),
        "rows": split_rows,
        "label": gov_model.LABEL,
    }
    report["fair_baseline"] = fair_report(report)
    if report["fair_baseline"]["fair_advantage"] <= 0.0:
        report["exploit_flags"] = sorted(set(report["exploit_flags"])
                                         | {"no_gain_over_fair_baseline"})
    return report


class _NullFactory(Governor):
    name = "null"

    def __init__(self) -> None:
        super().__init__()
        self.active = False

    def act(self, obs, rng):
        return []


def evaluation_record(report: Mapping[str, Any]) -> Dict[str, Any]:
    """A dict shaped for `economy/fiscal.py` `fiscal_runs` (write deferred)."""
    payload = {"policy": report.get("governor"), "train": report.get("train"),
               "holdout": report.get("holdout"), "flags":
               report.get("exploit_flags")}
    rid = "gov-" + hashlib.sha1(json.dumps(payload, sort_keys=True,
                                           default=str).encode()).hexdigest()[:12]
    return {
        "run_id": rid,
        "policy_id": str(report.get("governor", "")),
        "source": SOURCE,
        "cost": float((report.get("train") or {}).get("cost_paise", 0.0)),
        "benefit": float((report.get("train") or {}).get("multiple", 0.0)),
        "welfare": float((report.get("train") or {}).get("worst_off", 0.0)),
        "passed": bool(float((report.get("train") or {}).get("dual", 0.0)) >= 0.5),
        "code_version": CODE_VERSION,
        "detail": {"holdout": report.get("holdout"),
                   "exploit_flags": report.get("exploit_flags"),
                   "label": report.get("label")},
    }


def store_evaluation(report: Mapping[str, Any], seed: int = 0) -> Dict[str, Any]:
    """Persist the harness record in `run_store` (no economy write in H15)."""
    from modules.common import run_store
    record = evaluation_record(report)
    run = run_store.start_run({"governance": report}, seed=seed)
    run_store.finish_run(run, record)
    return {"run_id": run.run_id, "record": record}


def render(report: Mapping[str, Any]) -> str:
    flags = ", ".join(report["exploit_flags"]) or "none"
    fair = report.get("fair_baseline") or {}
    fair_rows = fair.get("rows") or {}
    lines = [
        f"GOODHART HARNESS — {report['governor']}",
        f"train: dual={report['train']['dual']:.2f} multiple="
        f"{report['train']['multiple']:.1f} worst_off="
        f"{report['train']['worst_off']:.3f}",
        f"holdout: dual={report['holdout']['dual']:.2f} multiple="
        f"{report['holdout']['multiple']:.1f} worst_off="
        f"{report['holdout']['worst_off']:.3f}",
        f"generalization gap: {report['generalization_gap']:+.2f}",
    ]
    if fair_rows:
        lines.append(
            "fair baseline (null_with_friction): dual "
            f"{fair['mean_fair_dual']:.2f} vs governor "
            f"{fair['mean_governor_dual']:.2f} "
            f"(advantage {fair['fair_advantage']:+.2f})")
        for split, row in fair_rows.items():
            lines.append(
                f"  {split}: multiple x{row['fair_multiple_ratio']:.2f} vs "
                f"fair, worst_off {row['fair_worst_off_delta']:+.3f}")
    lines.append(f"exploit flags: {flags}")
    return "\n".join(lines)


__all__ = ["CODE_VERSION", "SOURCE", "ExploitGovernor", "variants", "score",
           "evaluate", "evaluation_record", "store_evaluation", "render"]
