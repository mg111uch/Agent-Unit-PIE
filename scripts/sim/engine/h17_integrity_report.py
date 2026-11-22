"""H17 model-integrity report.

    conda run -n myenv python scripts/sim/engine/h17_integrity_report.py
    conda run -n myenv python scripts/sim/engine/h17_integrity_report.py --horizon 20

Writes `data/reports/h17_integrity.json`. Covers the legacy pins, the engine
diff, growth-plausibility flags, unit dimensions and the normalized reachability
audit, population decomposition with clamp on/off, the fair governor baseline,
welfare correlations and the vault start-state attribution. Everything is
`MECHANISTIC_SCENARIO`; nothing here is policy advice.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import (  # noqa: E402
    aggregate, engine, packs, scenarios, transformation, units)
from modules.simulators.popula_dyn.ext.analysis import (  # noqa: E402
    engine_diff, growth_plausibility, model_gaps, start_attribution,
    welfare_independence)
from modules.simulators.popula_dyn.ext.governance import (  # noqa: E402
    ExploitGovernor, NullGovernor, OptimizerGovernor, RuleGovernor,
    governed_run, harness)

OUT = ROOT / "data" / "reports" / "h17_integrity.json"
GAPS = ROOT / "data" / "reports" / "model_gaps.json"
CONFIG = ROOT / "codebase/modules/simulators/popula_dyn/ext/params/model_city.json"


def legacy_pins() -> dict:
    sweep = scenarios.run_sweep(scenarios.load_config(CONFIG), n=4, seed=7)
    null20 = governed_run(NullGovernor(), packs.build("urban")[0], horizon=20)
    return {
        "h03_sobol_seed7": [float(x) for x in sweep["final_multiple"][:2]],
        "h03_expected": [270.28917866, 93.97555717],
        "h03_ok": bool(np.allclose(sweep["final_multiple"][:2],
                                   [270.28917866, 93.97555717], rtol=1e-6)),
        "h15_null_20y": round(float(null20["final_multiple"][0]), 4),
        "h15_null_20y_expected": 609.71644254,
        "h15_ok": bool(np.isclose(float(null20["final_multiple"][0]),
                                  609.71644254, rtol=1e-6)),
        "h15_null_flagged_implausible": bool(null20["implausible_growth"][0]),
    }


def clamp_comparison(horizon: int) -> dict:
    base = packs.build("urban")[0]
    rows = {}
    for mode in ("off", "on"):
        cfg = dict(base)
        cfg["population"] = {**dict(cfg["population"]), "population_clamp": mode}
        cfg["horizon_years"] = int(horizon)
        result = aggregate.AggregateModel(cfg).run()
        decomp = result["population_decomposition"]
        rows[mode] = {
            "final_population": float(result["final_population"][0]),
            "births": float(decomp["births"][0]),
            "deaths": float(decomp["deaths"][0]),
            "net_migration": decomp["net_migration"],
            "clamp_contribution": float(decomp["clamp_contribution"][0]),
            "clamped": bool(decomp["clamped"]),
            "sustainable_v2": bool(result["sustainable_v2"][0]),
            "fertility_index": round(float(result["fertility_index"][0]), 4),
            "final_multiple": round(float(result["final_multiple"][0]), 4),
        }
    return rows


def fair_table(horizon: int, seed: int) -> dict:
    cfg = packs.build("urban")[0]
    factories = {
        "planner": lambda: RuleGovernor("planner"),
        "market": lambda: RuleGovernor("market"),
        "mixed": lambda: RuleGovernor("mixed"),
        "optimizer": lambda: OptimizerGovernor(),
        "optimizer_continuous": lambda: OptimizerGovernor(
            search="continuous", n_samples=12),
        "exploit": lambda: ExploitGovernor(),
    }
    rows = {}
    for name, factory in factories.items():
        report = harness.evaluate(factory, cfg, horizon=horizon, seed=seed)
        rows[name] = {
            "fair_baseline": report["fair_baseline"],
            "exploit_flags": report["exploit_flags"],
            "train_dual": report["train"]["dual"],
            "holdout_dual": report["holdout"]["dual"],
        }
    return rows


def build(horizon: int, seed: int) -> dict:
    cfg = packs.build("urban")[0]
    cfg20 = dict(cfg)
    cfg20["horizon_years"] = 20
    diff = engine_diff.run_pair(cfg20, horizon=20)
    units_audit = units.audit()
    reach = units.reachability_summary(cfg20, n=8, target=0.25)
    reach.pop("report", None)
    return {
        "label": "MECHANISTIC_SCENARIO",
        "not_policy_advice": True,
        "legacy_pins": legacy_pins(),
        "engine_diff": diff,
        "growth": {
            "h14": growth_plausibility.scenario_set(n=64, seed=7),
            "h15": growth_plausibility.governance_set(cfg, horizon=horizon,
                                                      seed=seed),
        },
        "units": {"audit": units_audit, "normalized_reachability": reach},
        "population": {"clamp_on_off": clamp_comparison(horizon),
                       "pins": {"legacy_on": "population_clamp: on",
                                "new_runs_default": "population_clamp: off",
                                "sustainable_v2": "always computed clamp-off"}},
        "fair_governor_baseline": fair_table(horizon, seed),
        "welfare": welfare_independence.analyse(
            cities=("model", "delhi", "kanpur"),
            policies=("slow", "balanced", "fast"), horizon=horizon),
        "start_state": start_attribution.analyse(horizon=horizon),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--horizon", type=int, default=20)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = build(args.horizon, args.seed)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, default=float) + "\n")
    gaps = model_gaps.write(model_gaps.h17(report), GAPS)
    if args.json:
        print(json.dumps(report, indent=1, default=float))
        return 0
    pins = report["legacy_pins"]
    diff = report["engine_diff"]
    print("H17 MODEL INTEGRITY — MECHANISTIC_SCENARIO; not policy advice")
    print(f"legacy pins: H03 {pins['h03_ok']} {pins['h03_sobol_seed7']}; "
          f"H15 null 20y {pins['h15_null_20y']} (flagged "
          f"{pins['h15_null_flagged_implausible']})")
    print(engine_diff.render(diff))
    print()
    print(growth_plausibility.render(report["growth"]["h14"]))
    print(growth_plausibility.render(report["growth"]["h15"]))
    print()
    print(units.render(report["units"]["audit"]))
    print("normalized reachability: " + str({
        k: (v["reachable"], v["best_share"])
        for k, v in report["units"]["normalized_reachability"]["focus"].items()}))
    print()
    print("population clamp on/off:")
    for mode, row in report["population"]["clamp_on_off"].items():
        print(f"  {mode}: final={row['final_population']:,.0f} "
              f"clamp={row['clamp_contribution']:,.1f} "
              f"births={row['births']:,.0f} deaths={row['deaths']:,.0f} "
              f"sustainable_v2={row['sustainable_v2']}")
    print()
    print("fair governor baseline (null_with_friction):")
    for name, row in report["fair_governor_baseline"].items():
        fair = row["fair_baseline"]
        print(f"  {name:<20} train dual {row['train_dual']:.2f} vs fair "
              f"{fair['mean_fair_dual']:.2f} advantage "
              f"{fair['fair_advantage']:+.2f} flags {row['exploit_flags']}")
    print()
    welfare = report["welfare"]
    print("welfare: circular " + (", ".join(welfare["circular"]) or "none")
          + f" (threshold {welfare['threshold']})")
    for name, row in welfare["dimensions"].items():
        print(f"  {name:<18} max|r|={row['max_abs_within_run']}")
    print()
    print(start_attribution.render(report["start_state"]))
    print()
    print(model_gaps.render(gaps))
    print(f"\nwrote {out.relative_to(ROOT)} and {GAPS.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
