"""Benchmark agent-step throughput for the H09 human core.

    conda run -n myenv python scripts/sim/humans/benchmark_agents.py
    conda run -n myenv python scripts/sim/humans/benchmark_agents.py --sizes 10000,100000
    conda run -n myenv python scripts/sim/humans/benchmark_agents.py --json --no-store

A "step" is one decision-propensity pass plus one belief-diffusion pass; tie
formation is timed separately because it is not a per-step cost. Results are
written to `system_devpt_reports/populaDyn_simu/ext/humans_benchmark.json`.
"""
from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.humans import decisions, social  # noqa: E402
from modules.simulators.popula_dyn.ext.humans.agents import (  # noqa: E402
    DEFAULT_TRAITS, AgentState)

DEFAULT_OUT = (ROOT / "system_devpt_reports" / "populaDyn_simu" / "ext"
               / "humans_benchmark.json")


def _step(state: AgentState, network: social.SparseNetwork,
          rng: np.random.Generator) -> None:
    decisions.propensities(state, rng=rng, rationality=0.9)
    state.beliefs[:, 0] = social.diffuse(network, state.beliefs[:, 0], rate=0.1)


def _state_bytes(state: AgentState) -> int:
    total = sum(a.nbytes for a in state.traits.values())
    for name in ("age", "sex", "household_id", "role", "needs", "welfare",
                 "beliefs", "memory", "neighbors", "tie_weight", "alive",
                 "weight"):
        total += getattr(state, name).nbytes
    return int(total)


def run_size(n: int, *, seed: int = 0, iterations: int = 3,
             warmup: int = 1, max_degree: int = 8) -> Dict[str, Any]:
    state = AgentState.create(int(n), seed=seed)
    start = time.perf_counter()
    network = social.build(state, seed=seed, max_degree=max_degree,
                           candidates=max(2 * max_degree, 16))
    build_seconds = time.perf_counter() - start
    rng = np.random.default_rng(seed)
    for _ in range(max(0, int(warmup))):
        _step(state, network, rng)
    start = time.perf_counter()
    for _ in range(max(1, int(iterations))):
        _step(state, network, rng)
    elapsed = time.perf_counter() - start
    steps = max(1, int(iterations))
    return {"agents": int(n), "iterations": steps,
            "seconds_per_step": round(elapsed / steps, 6),
            "steps_per_sec": round(steps / elapsed, 3) if elapsed > 0 else None,
            "build_seconds": round(build_seconds, 6),
            "mean_degree": round(float(network.degree().mean()), 3),
            "state_mb": round(_state_bytes(state) / 1e6, 3),
            "traits": list(DEFAULT_TRAITS)}


def run(sizes: List[int], *, seed: int = 0, iterations: int = 3) -> Dict[str, Any]:
    return {"params": {"sizes": [int(s) for s in sizes], "seed": int(seed),
                       "iterations": int(iterations),
                       "max_degree": 8,
                       "step": "decisions.propensities + social.diffuse"},
            "environment": {"python": platform.python_version(),
                            "numpy": np.__version__,
                            "platform": platform.platform(),
                            "processor": platform.processor() or "unknown"},
            "results": [run_size(int(n), seed=seed, iterations=iterations)
                        for n in sizes]}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sizes", default="10000,100000")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--iterations", type=int, default=3)
    ap.add_argument("--out", default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-store", action="store_true")
    args = ap.parse_args(argv)
    sizes = [int(s) for s in str(args.sizes).split(",") if s.strip()]
    report = run(sizes, seed=args.seed, iterations=args.iterations)
    if not args.no_store:
        target = Path(args.out) if args.out else DEFAULT_OUT
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(report, indent=1, sort_keys=True))
        tmp.replace(target)
        report["stored_at"] = str(target)
    print(json.dumps(report, indent=1) if args.json else _render(report))
    return 0


def _render(report: Dict[str, Any]) -> str:
    lines = ["H09 AGENT BENCHMARK",
             "step = decisions.propensities + social.diffuse",
             f"seed={report['params']['seed']} "
             f"iterations={report['params']['iterations']}"]
    for row in report["results"]:
        lines.append(f"  {row['agents']:>7} agents | "
                     f"{row['steps_per_sec']:>10} steps/s | "
                     f"{row['seconds_per_step']:>9} s/step | "
                     f"build {row['build_seconds']} s | "
                     f"{row['state_mb']} MB")
    if report.get("stored_at"):
        lines.append(f"stored: {report['stored_at']}")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
