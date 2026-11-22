"""Adoption sweep over the futuristic pack (H04).

    conda run -n myenv python scripts/sim/engine/run_futuristic_sweep.py --points 41
    conda run -n myenv python scripts/sim/engine/run_futuristic_sweep.py --json --no-store

Detects phase transitions in the final binder or in annualized growth. Results
are a MECHANISTIC_SCENARIO envelope, not empirical estimates.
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
from modules.simulators.popula_dyn.ext import adoption  # noqa: E402


def render(summary: dict, runtime: float, run_id: str = "") -> str:
    lines = [
        "FUTURISTIC ADOPTION SWEEP (H04, MECHANISTIC_SCENARIO)",
        f"points={summary['points']} runtime={runtime:.2f}s",
        "",
        f"{'adoption':>8} {'multiple':>11} {'growth':>8} "
        f"{'binder':>12} {'sust':>5} {'100x':>5} {'1000x':>6}",
        "-" * 64,
    ]
    for i, a in enumerate(summary["adoption"]):
        lines.append(
            f"{a:>8.2f} {summary['final_multiple'][i]:>11.1f} "
            f"{summary['annual_growth'][i]:>7.1%} "
            f"{summary['final_binder'][i]:>12} "
            f"{'yes' if summary['sustainable'][i] else 'no':>5} "
            f"{'yes' if summary['dual_pass_100x'][i] else 'no':>5} "
            f"{'yes' if summary['dual_pass_1000x'][i] else 'no':>6}")
    lines.append("")
    if summary["transitions"]:
        lines.append("phase transitions:")
        for t in summary["transitions"]:
            lines.append(
                f"  {t['from_adoption']:.2f}->{t['to_adoption']:.2f} "
                f"{','.join(t['kinds'])}: {t['binder_before']}->"
                f"{t['binder_after']} growth {t['growth_before']:.1%}->"
                f"{t['growth_after']:.1%}")
    else:
        lines.append("phase transitions: none at this threshold")
    if run_id:
        lines.append(f"\nstored run: {run_id}")
    return "\n".join(lines)


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--points", type=int, default=41)
    ap.add_argument("--threshold", type=float, default=0.01,
                    help="annualized growth jump that counts as a transition")
    ap.add_argument("--no-store", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    started = time.perf_counter()
    results = adoption.run_sweep(points=args.points, threshold=args.threshold)
    summary = adoption.summary(results)
    runtime = time.perf_counter() - started

    run_id = ""
    if not args.no_store:
        run = run_store.start_run(
            {"handout": "H04", "model": "futuristic_adoption_sweep",
             "pack": "futuristic", "points": args.points,
             "threshold": args.threshold},
            seed=0, note="deterministic adoption grid")
        run_store.finish_run(run, {
            "summary": summary, "runtime_seconds": round(runtime, 3)})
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
