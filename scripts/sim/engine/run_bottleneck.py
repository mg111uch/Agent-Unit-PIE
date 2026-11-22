"""Run an H03 bottleneck sweep and print a first "what must be true" report.

    conda run -n myenv python scripts/sim/engine/run_bottleneck.py
    conda run -n myenv python scripts/sim/engine/run_bottleneck.py --scenarios 5000
    conda run -n myenv python scripts/sim/engine/run_bottleneck.py --no-store --json

The config is a hypothesis file, not data. Every run stores its config, seed,
git state and data-manifest version through `modules.common.run_store`.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common import run_store  # noqa: E402
from modules.simulators.popula_dyn.ext import scenarios  # noqa: E402

DEFAULT_CONFIG = (ROOT / "codebase" / "modules" / "simulators" / "popula_dyn"
                  / "ext" / "params" / "model_city.json")


def render(summary: dict, runtime: float, run_id: str = "") -> str:
    lines = [
        "BOTTLENECK SWEEP (H03, hypothesis config)",
        f"scenarios={summary['n']} method={summary.get('method')} "
        f"seed={summary.get('seed')} runtime={runtime:.1f}s",
        f"sustainable={summary['share_sustainable']:.1%}",
    ]
    for target in summary["targets"]:
        lines.append(f"reach {target}x={summary[f'share_reach_{target}x']:.1%} "
                     f"dual_pass={summary[f'share_dual_pass_{target}x']:.1%}")
    lines += ["", "binder frequency (all years):"]
    for name, count in sorted(summary["binder_frequency"].items(),
                              key=lambda kv: -kv[1]):
        lines.append(f"  {name:14} {count}")
    env = summary.get("dual_parameter_envelope") or {}
    lines.append("")
    if env and any(v["n"] for v in env.values()):
        lines.append(f"parameter envelope of dual-pass runs "
                     f"(target {summary.get('dual_target')}x):")
        for name, row in env.items():
            if row["n"]:
                lines.append(f"  {name:32} {row['min']:.4g} / "
                             f"{row['median']:.4g} / {row['max']:.4g}")
    else:
        lines.append("no dual-pass run: no parameter envelope to report")
    if run_id:
        lines.append(f"\nstored run: {run_id}")
    return "\n".join(lines)


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    ap.add_argument("--scenarios", type=int, default=0,
                    help="override sampling.n")
    ap.add_argument("--method", choices=scenarios.SAMPLERS, default="")
    ap.add_argument("--seed", type=int, default=-1)
    ap.add_argument("--horizon", type=int, default=0)
    ap.add_argument("--no-store", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    config = scenarios.load_config(args.config)
    if args.horizon:
        config["horizon_years"] = int(args.horizon)
    n = args.scenarios or int((config.get("sampling") or {}).get("n", 200))
    method = args.method or None
    seed = None if args.seed < 0 else args.seed
    started = time.perf_counter()
    results = scenarios.run_sweep(config, n=n, method=method, seed=seed)
    summary = scenarios.summary(results)
    runtime = time.perf_counter() - started

    run_id = ""
    if not args.no_store:
        seed_used = int(results["seed"])
        run = run_store.start_run(
            {"handout": "H03", "model": "aggregate_bottleneck",
             "config": config, "scenarios": n,
             "method": results["method"], "seed": seed_used},
            seed=seed_used)
        run_store.finish_run(run, {
            "summary": summary,
            "scenarios": scenarios.scenario_records(results),
            "runtime_seconds": round(runtime, 3)})
        run_id = run.run_id

    if args.json:
        print(json.dumps({"summary": summary,
                          "runtime_seconds": round(runtime, 3),
                          "run_id": run_id}, indent=1))
    else:
        print(render(summary, runtime, run_id))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
