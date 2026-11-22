"""Regimes, necessary conditions and ablations over an aggregate sweep (H10).

    conda run -n myenv python scripts/sim/engine/run_regimes.py --n 512
    conda run -n myenv python scripts/sim/engine/run_regimes.py --n 512 --sensitivity
    conda run -n myenv python scripts/sim/engine/run_regimes.py --n 256 --ablations --json

The sweep is the H03 engine. Regime clustering is seeded and reproducible. The
"what must be true" section reports necessary conditions inside the sampled
envelope, and says so explicitly when a target is never reached. Nothing here is
causal or empirical: results are `MECHANISTIC_SCENARIO`.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common import run_store  # noqa: E402
from modules.simulators.popula_dyn.ext import scenarios  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import (  # noqa: E402
    ablations, must_be_true, regimes, sensitivity)

DEFAULT_CONFIG = (ROOT / "codebase" / "modules" / "simulators" / "popula_dyn"
                  / "ext" / "params" / "model_city.json")
LABEL = "MECHANISTIC_SCENARIO"


def build_report(config: Mapping[str, Any], *, n: int = 256, seed: int = 0,
                 k: int = 4, targets: Sequence[int] = (100, 1000),
                 sens: bool = False, n_base: int = 256,
                 abl: bool = False) -> Dict[str, Any]:
    started = time.perf_counter()
    results = scenarios.run_sweep(config, n=n, seed=seed)
    records = scenarios.scenario_records(results)
    regime = regimes.analyse(records, k=k, seed=seed,
                            targets=tuple(targets))
    conditions = must_be_true.analyse(records, targets=tuple(targets),
                                    labels=regime["assignments"])
    report: Dict[str, Any] = {
        "label": LABEL, "seed": int(seed), "n": int(n),
        "summary": scenarios.summary(results),
        "regimes": regime,
        "what_must_be_true": conditions,
        "runtime_seconds": round(time.perf_counter() - started, 3),
    }
    if sens:
        report["sensitivity"] = sensitivity.run_sensitivity(
            config, "final_multiple", n_base=n_base, seed=seed)
    if abl:
        report["ablations"] = ablations.run_variants(config, n=n, seed=seed)
    report["runtime_seconds"] = round(time.perf_counter() - started, 3)
    return report


def render(report: Mapping[str, Any]) -> str:
    parts = [regimes.render(report["regimes"]), "",
             must_be_true.render(report["what_must_be_true"])]
    if report.get("sensitivity"):
        parts += ["", sensitivity.render(report["sensitivity"])]
    if report.get("ablations"):
        parts += ["", ablations.render(report["ablations"])]
    shifted = report["summary"]
    parts += ["", f"scenarios={shifted['n']} "
                  f"sustainable={shifted['share_sustainable']:.1%} "
                  f"runtime={report['runtime_seconds']}s"]
    return "\n".join(parts)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    ap.add_argument("--n", type=int, default=256)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--targets", default="100,1000")
    ap.add_argument("--sensitivity", action="store_true")
    ap.add_argument("--sensitivity-n", type=int, default=256)
    ap.add_argument("--ablations", action="store_true")
    ap.add_argument("--no-store", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    config = scenarios.load_config(args.config)
    targets = tuple(int(t) for t in str(args.targets).split(",") if t.strip())
    report = build_report(config, n=args.n, seed=args.seed, k=args.k,
                          targets=targets, sens=args.sensitivity,
                          n_base=args.sensitivity_n, abl=args.ablations)
    run_id = ""
    if not args.no_store:
        run = run_store.start_run(
            {"handout": "H10", "model": "aggregate_regimes",
             "config_path": args.config, "config": config},
            seed=args.seed, note="regimes + conditions + optional ablations")
        run_store.finish_run(run, report)
        run_id = run.run_id
        report["run_id"] = run_id

    if args.json:
        print(json.dumps(report, indent=1, default=str))
    else:
        print(render(report))
        if run_id:
            print(f"\nstored run: {run_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
