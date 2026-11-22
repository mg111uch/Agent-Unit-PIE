"""Legacy-to-futuristic transformation path for a city (H04).

    conda run -n myenv python scripts/sim/engine/run_transformation.py --city model
    conda run -n myenv python scripts/sim/engine/run_transformation.py --city delhi --policy fast

Starting population comes from the H02 vault when present, otherwise from the
model-city hypothesis config. Capital stocks are scaled placeholders, never
observed data. Results are MECHANISTIC_SCENARIO.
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
from modules.simulators.popula_dyn.ext import packs, transformation  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import transformation_report  # noqa: E402


def _rows(results: dict, every: int) -> list:
    names = list(results["binder_names"])
    binders = results["binder_sequence"][0]
    out = []
    for t in range(0, len(binders), max(1, every)):
        out.append({
            "year": t,
            "multiple": float(results["multiple_trajectory"][0, t]),
            "binder": names[int(binders[t])],
            "population": float(results["population_trajectory"][0, t]),
            "adoption": float(results["adoption_trajectory"][0, t]),
            "unemployment_rate": float(
                results["unemployment_rate_trajectory"][0, t]),
            "stranded_assets": float(results["stranded_assets_trajectory"][0, t]),
            "transition_debt": float(
                results["transition_debt_trajectory"][0, t]),
        })
    return out


def render(results: dict, rows: list, runtime: float, run_id: str = "") -> str:
    start = results.get("city_start") or {}
    lines = [
        "TRANSFORMATION PATH (H04, MECHANISTIC_SCENARIO)",
        f"city={start.get('city')} population={start.get('population'):,.0f} "
        f"({start.get('population_truth')}, {start.get('population_source')})",
        f"policy={(results.get('policy') or {}).get('name')} "
        f"runtime={runtime:.2f}s",
        "",
        f"{'year':>4} {'multiple':>10} {'binder':>12} {'population':>12} "
        f"{'adoption':>8} {'unemp':>7} {'stranded':>10} {'debt':>10}",
        "-" * 90,
    ]
    for r in rows:
        lines.append(
            f"{r['year']:>4} {r['multiple']:>10.1f} {r['binder']:>12} "
            f"{r['population']:>12,.0f} {r['adoption']:>7.1%} "
            f"{r['unemployment_rate']:>6.1%} {r['stranded_assets']:>10.0f} "
            f"{r['transition_debt']:>10.0f}")
    if run_id:
        lines.append(f"\nstored run: {run_id}")
    return "\n".join(lines)


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--city", default="model",
                    help="model, delhi, kanpur, or a vault city id")
    ap.add_argument("--policy", default="balanced")
    ap.add_argument("--horizon", type=int, default=0)
    ap.add_argument("--every", type=int, default=5)
    ap.add_argument("--no-store", action="store_true")
    ap.add_argument("--welfare", action="store_true",
                    help="add per-dimension welfare and graded claims")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    config, _ = packs.build("urban")
    if args.horizon:
        config["horizon_years"] = int(args.horizon)
    state = transformation.city_start_state(args.city, config)
    started = time.perf_counter()
    results = transformation.TransformationModel(
        config, policy=args.policy, city_state=state).run()
    runtime = time.perf_counter() - started
    rows = _rows(results, args.every)
    summary = {
        "pack": "transformation", "city": args.city,
        "policy": results["policy"]["name"], "city_start": state,
        "rows": rows,
        "final_multiple": float(results["final_multiple"][0]),
        "final_population": float(results["final_population"][0]),
        "final_adoption": float(results["final_adoption"][0]),
        "final_unemployment_rate": float(results["final_unemployment_rate"][0]),
        "final_stranded_assets": float(results["final_stranded_assets"][0]),
        "final_transition_debt": float(results["final_transition_debt"][0]),
        "sustainable": bool(results["sustainable"][0]),
        "dual_pass_100x": bool(results["dual_pass_100x"][0]),
        "dual_pass_1000x": bool(results["dual_pass_1000x"][0]),
    }

    welfare_report = None
    if args.welfare:
        welfare_report = transformation_report.city_report(
            args.city, args.policy,
            horizon=int(config.get("horizon_years") or args.horizon or 50),
            config=config)
        summary["welfare"] = {
            "population_truth": welfare_report["population_truth"],
            "priors": welfare_report["priors"],
            "dimensions": welfare_report["welfare_summary"],
            "claims": welfare_report["claims"],
            "claim_strength": welfare_report["claim_strength"],
            "note": welfare_report["welfare_note"],
        }

    run_id = ""
    if not args.no_store:
        run = run_store.start_run(
            {"handout": "H04", "model": "transformation",
             "city": args.city, "policy": results["policy"],
             "config": config}, seed=0, note="deterministic policy path")
        run_store.finish_run(run, {
            "summary": summary, "runtime_seconds": round(runtime, 3)})
        run_id = run.run_id

    if args.json:
        print(json.dumps({"summary": summary,
                          "runtime_seconds": round(runtime, 3),
                          "run_id": run_id}, indent=1))
    else:
        print(render(results, rows, runtime, run_id))
        if welfare_report is not None:
            print()
            print(transformation_report.render(welfare_report, every=args.every))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
