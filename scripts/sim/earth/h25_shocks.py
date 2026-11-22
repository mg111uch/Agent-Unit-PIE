"""H25 shock library report: episodes, stressed attainability, governors.

    conda run -n myenv python scripts/sim/earth/h25_shocks.py
    conda run -n myenv python scripts/sim/earth/h25_shocks.py --n 64 --skip-governors

Reads the H19 country accounts (offline), detects recession/crisis episodes on
the train country fold, writes the episode summary, then reruns the H18
dual-target sets (all-widened and hybrid) under `none`, `recession` and `global`
shock regimes. The governor harness is re-evaluated on shocked variants so the
friction baseline and each governor see the same crises.

Writes `data/reports/h25_episodes.json` and `data/reports/h25_shocks.json`.
`scripts/sim/engine/run_gates.py` then puts the shock-adjusted rows next to the
headline and scores G10.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import packs, registry  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import model_gaps  # noqa: E402
from modules.simulators.popula_dyn.ext.shocks import (library, schedule,  # noqa: E402
                                                     stress)

REPORTS = ROOT / "data" / "reports"
GAPS = REPORTS / "model_gaps.json"


def _write(name: str, payload: Dict[str, Any]) -> Path:
    path = REPORTS / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1, default=float) + "\n")
    return path


def _sourced() -> Dict[str, Any]:
    return {name: list(entry["source_range"])
            for name, entry in registry.parameters().items()
            if entry.get("source_range")}


def _gaps(doc: Dict[str, Any], stress_doc: Dict[str, Any]) -> list:
    rows = [
        model_gaps.entry(
            "shock_energy_price_unsourced", "shocks",
            library.UNSOURCED["energy_price"],
            {"classes": ["commodity", "energy_price"],
             "vault_sources_checked": 42}, status="blocked",
            source="H25 task 1",
            action="fetch an energy/commodity price panel before adding the "
                   "class"),
        model_gaps.entry(
            "shock_conflict_disaster_unsourced", "shocks",
            "conflict and disaster shocks are unsourced: no fetched series "
            "covers them, so they are absent from the library rather than "
            "invented",
            {"classes": ["conflict", "disaster"]}, status="blocked",
            source="H25 task 1"),
        model_gaps.entry(
            "shock_transmission_assumed", "shocks",
            "shock frequency, depth and duration are observed, but the share "
            "of the loss that reaches capital, productivity, demand, "
            "population and supply is a hypothesis",
            {"transmission": stress_doc["transmission"]}, status="documented",
            source="H25 task 2"),
    ]
    mortality = doc.get("mortality") or {}
    if not mortality.get("confirmed"):
        rows.append(model_gaps.entry(
            "shock_pandemic_mortality_missing", "shocks",
            "the pandemic class is identified from 2020-21 output co-movement "
            "only and the fetched death rate does not confirm a spike",
            {"pandemic_years": list(library.PANDEMIC_YEARS),
             "pandemic_episodes": doc["all"]["pandemic_episodes"],
             "mortality": mortality},
            status="documented", source="H25 task 1",
            action="add a mortality series to the accounts, then re-label"))
    return rows


def run(args: argparse.Namespace) -> int:
    doc = library.report()
    episodes = {k: v for k, v in doc.items() if k != "episode_rows"}
    episodes["episode_rows"] = doc["episode_rows"]
    path = _write("h25_episodes.json", episodes)
    print(f"episodes: {doc['episodes']} in {doc['countries']} countries "
          f"({doc['country_years']} country-years); global years "
          f"{doc['global_years']}")
    for income, row in doc["by_income"].items():
        print(f"  {income:24} episodes {row['episodes']:4} "
              f"rate {row['rate']:.3f} depth {row['depth']['median']:.3f}")
    print(f"stored: {path.relative_to(ROOT)}")

    config, _params = packs.build("urban")
    attr = stress.attainability(config, _sourced(),
                                calibration=doc["calibration"],
                                n=args.n, seed=args.seed)
    governor_doc: Dict[str, Any] = {}
    if not args.skip_governors:
        # the H15 harness base: the urban pack is what its variants and
        # friction baseline were built for, and both runs (no shock / shock)
        # use it so the delta is the shock effect, not a base change
        governor_cfg, _gp = packs.build("urban")
        governor_doc = stress.governors(
            governor_cfg, calibration=doc["calibration"],
            horizon=args.governor_horizon, seed=args.seed)
        governor_doc["base"] = "urban pack (H15 harness base)"
    stress_doc = {
        "version": library.VERSION,
        "label": "MECHANISTIC_SCENARIO",
        "generated_from": ["data/country_accounts.db",
                           "shocks.library (train fold)"],
        "base": "packs.build('urban') with H21 sourced defaults; the H18 "
                "headline used the pre-H21 defaults and is marked stale",
        "n": args.n, "seed": args.seed,
        "attainability": attr["sets"], "delta": attr["delta"],
        "sampled_parameters": attr["sampled_parameters"],
        "governors": governor_doc,
        "transmission": dict(schedule.TRANSMISSION),
        "note": attr["note"],
    }
    path = _write("h25_shocks.json", stress_doc)
    print(f"shock-adjusted attainability: {path.relative_to(ROOT)}")
    for label, rows in attr["sets"].items():
        print(f"  {label:12} " + " | ".join(
            f"{regime} dual100x {row['dual_pass_100x']:.1%} "
            f"dual1000x {row['dual_pass_1000x']:.1%}"
            for regime, row in rows.items()))
    gaps = model_gaps.write(_gaps(doc, stress_doc), GAPS,
                            derived=("shock_",))
    print(f"model gaps: {gaps['count']} rows ({gaps['status_counts']})")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n", type=int, default=320)
    ap.add_argument("--seed", type=int, default=23)
    ap.add_argument("--governor-horizon", type=int, default=50)
    ap.add_argument("--skip-governors", action="store_true")
    return run(ap.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
