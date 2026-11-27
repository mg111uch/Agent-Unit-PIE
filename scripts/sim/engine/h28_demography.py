"""H28 age-structured demography report.

    conda run -n myenv python scripts/sim/engine/h28_demography.py
    conda run -n myenv python scripts/sim/engine/h28_demography.py --no-write

Reads the WPP manual drop, fits and tests fertility mechanisms on held-out
countries, derives sustainability thresholds from the observed distribution and
answers the decline question with four cohort scenarios. No gate is rerun here.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.analysis import model_gaps  # noqa: E402
from modules.simulators.popula_dyn.ext.demography import (  # noqa: E402
    data, fertility, scenarios, sustainability)
from modules.simulators.popula_dyn.ext.gates import data as gdata  # noqa: E402

REPORTS = ROOT / "data" / "reports"


def _write(name: str, doc: dict, no_write: bool) -> None:
    path = REPORTS / name
    if not no_write:
        REPORTS.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, indent=1, default=float) + "\n")
    print(f"[h28] {name}: {len(json.dumps(doc))} bytes"
          + (" (dry run)" if no_write else ""))


def build() -> dict:
    raw = data.panel()
    parts = data.split_panel(raw, years=data.FIT_WINDOW)
    train = fertility.enrich(parts["train"])
    test = fertility.enrich(parts["test"])
    fitted = fertility.fit(train, test)
    selected = fertility.select(fitted)
    bounds = sustainability.observed_bounds(raw)
    collapse = sustainability.collapse_case()
    grid = scenarios.run_grid(selected["active"])
    return {
        "coverage": data.coverage(raw),
        "availability": data.availability(raw),
        "windows": {"fit": list(data.FIT_WINDOW), "gate": data.GATE_YEAR},
        "split": {"by": "country_hash", "salt": "h21",
                  "train": len(train), "test": len(test)},
        "fertility": fitted, "selection": selected,
        "sustainability": {"bounds": bounds, "collapse_case": collapse},
        "scenarios": grid,
    }


def gaps(doc: dict) -> list:
    unavailable = doc["availability"]["blocked"]
    return [
        model_gaps.entry(
            "h28_age_shares", "demography",
            "WPP compact drop has no age/sex table; G11 scores median age and "
            "reports dependency as a derived proxy",
            {"coverage": doc["coverage"], "gap": "h27_wpp_age_structure"},
            status="blocked", source="H28 task 2",
            action="supply a WPP age/sex table through the manual drop"),
        model_gaps.entry(
            "h28_fertility_sources", "demography",
            "female labour participation, education and age-share WDI series "
            "are not in the vault; transition mechanisms use income, urban "
            "share and density only",
            {"blocked": unavailable}, status="blocked", source="H28 task 2",
            action="fetch and checksum the missing WDI indicators before "
                   "widening the transition model"),
        model_gaps.entry(
            "h28_social_withdrawal", "demography",
            "social withdrawal has no observed country counterpart and stays "
            "inactive; Calhoun role scarcity is disputed",
            {"selection": doc["selection"]}, status="documented",
            source="H28 task 3",
            action="keep as a hypothesis; do not promote to a fitted effect"),
        model_gaps.entry(
            "h28_population_growth", "demography",
            "population backcast and G3 remain failed; cohort mode is a "
            "scenario, not a re-fit of the scalar birth/death parameters",
            {"decline_scenarios": doc["scenarios"]["decline_scenarios"]},
            status="open", source="H28 task 6",
            action="a real age-structure source is needed before re-aiming "
                   "the population gate"),
    ]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--gaps", action="store_true",
                    help="merge H28 gap rows into model_gaps.json")
    args = ap.parse_args(argv)
    doc = build()
    _write("h28_demography.json", doc, args.no_write)
    _write("h28_fertility.json", {
        "windows": doc["windows"], "split": doc["split"],
        "fit": doc["fertility"], "selection": doc["selection"]},
        args.no_write)
    _write("h28_sustainability.json", doc["sustainability"], args.no_write)
    _write("h28_scenarios.json", doc["scenarios"], args.no_write)
    if args.gaps and not args.no_write:
        model_gaps.write(gaps(doc), REPORTS / "model_gaps.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
