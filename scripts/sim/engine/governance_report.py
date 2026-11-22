"""H15 governance report.

    conda run -n myenv python scripts/sim/engine/governance_report.py
    conda run -n myenv python scripts/sim/engine/governance_report.py --horizon 30 --json

Runs NullGovernor, the three rule archetypes, the optimizer and a constructed
exploiting governor; scores them on train/held-out variants; checks coordination
reachability; loads governance priors (or marks them unsourced); stores each
evaluation through `run_store` and writes `data/reports/governance.json`.
Everything is `MECHANISTIC_SCENARIO`, not policy advice.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import packs  # noqa: E402
from modules.simulators.popula_dyn.ext.governance import (  # noqa: E402
    AgentGovernorHook, ExploitGovernor, NullGovernor, OptimizerGovernor,
    RuleGovernor, action_space, coordination_reachability, evaluate)
from modules.simulators.popula_dyn.ext.governance import (  # noqa: E402
    actions as gov_actions, harness, priors)

OUT = ROOT / "data" / "reports" / "governance.json"


def _factories(mismatch: float) -> Dict[str, Any]:
    return {
        "null": lambda: NullGovernor(),
        "planner": lambda: RuleGovernor("planner"),
        "market": lambda: RuleGovernor("market"),
        "mixed": lambda: RuleGovernor("mixed"),
        "optimizer": lambda: OptimizerGovernor(mismatch=mismatch),
        "exploit": lambda: ExploitGovernor(),
        "agent_hook_disabled": lambda: AgentGovernorHook(enabled=False),
    }


def build(horizon: int, seed: int, mismatch: float) -> Dict[str, Any]:
    cfg = packs.build("urban")[0]
    evaluations = {}
    stored = {}
    for name, factory in _factories(mismatch).items():
        report = evaluate(factory, cfg, horizon=horizon, seed=seed)
        evaluations[name] = report
        stored[name] = harness.store_evaluation(report, seed=seed)
    return {
        "label": "MECHANISTIC_SCENARIO",
        "not_policy_advice": True,
        "horizon_years": int(horizon), "seed": int(seed),
        "envelope_fields": gov_actions.FIELD_NOTE,
        "action_space": action_space(),
        "evaluations": evaluations,
        "stored": stored,
        "coordination": coordination_reachability(cfg, n=32),
        "priors": priors.load(),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--horizon", type=int, default=30)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--mismatch", type=float, default=0.15)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = build(args.horizon, args.seed, args.mismatch)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, default=float) + "\n")
    if args.json:
        print(json.dumps(report, indent=1, default=float))
    else:
        print("GOVERNANCE (H15) — MECHANISTIC_SCENARIO; not policy advice")
        print(f"envelope: {report['envelope_fields']}")
        for name, ev in report["evaluations"].items():
            print(harness.render(ev))
        print()
        print(f"coordination reachable: {report['coordination']['reachable']}")
        print(priors.render(report["priors"]))
        print(f"\nwrote {out.relative_to(ROOT)}; stored {len(report['stored'])} runs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
