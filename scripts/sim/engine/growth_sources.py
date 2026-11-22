"""Growth-source attribution for G1 (H26 task A, diagnostic only).

    conda run -n myenv python scripts/sim/engine/growth_sources.py

Writes `data/reports/growth_sources.json` and prints the counterfactual table.
No default is changed and no gate is re-scored; the report exists so the G1
repair can be scoped from evidence instead of from a tuning loop.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.analysis import (  # noqa: E402
    growth_sources, model_gaps)

REPORT = ROOT / "data" / "reports" / "growth_sources.json"
GAPS = ROOT / "data" / "reports" / "model_gaps.json"


def _gap(doc: dict) -> list:
    return [model_gaps.entry(
        "growth_structure_ak", "gates",
        "G1 fails high because the production function is homogeneous in a "
        "capacity basket: energy and materials demand are defined as a "
        "fraction of output, so those factors follow output and cannot limit "
        "it. With every H22 TFP mechanism off the pack still reaches "
        f"{doc['core_without_tfp_mechanisms']['20']['multiple']:.1f}x at 20 "
        "years against a 1.22-3.28x held-out band; doubling initial capital "
        "lowers the 20-year multiple (elasticity "
        f"{doc['capital_elasticity']['20']:.2f}); and substitution_sigma 0.01 "
        "vs 0.05 flips the 50-year multiple from "
        f"{doc['sigma_sweep']['0.01']:.2f}x to {doc['sigma_sweep']['0.05']:.1f}x",
        {"core_multiples": {h: row["multiple"] for h, row in
                            doc["core_without_tfp_mechanisms"].items()},
         "baseline_multiples": {h: row["multiple"] for h, row in
                                doc["baseline"].items()},
         "capital_elasticity": doc["capital_elasticity"],
         "binder_share": doc["potentials"]["binder_share"],
         "sigma_sweep": doc["sigma_sweep"],
         "growth_controls": doc["growth_controls"]},
        status="open", source="H26 task A",
        action=("choose the production structure (hard Leontief, or CES with a "
                "scarce non-reproducible factor, and energy demand on realised "
                "use) before changing any default; no default changed here"))]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args(argv)
    doc = growth_sources.attribute()
    if not args.no_write:
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(json.dumps(doc, indent=1, default=float) + "\n")
        gaps = model_gaps.write(_gap(doc), GAPS, derived=("growth_",))
        print("model gaps:", gaps["count"], gaps["status_counts"])
    print("horizon  engine  core(no TFP)  band            inside")
    for horizon, band in doc["bands"].items():
        row = doc["baseline"][horizon]
        core = doc["core_without_tfp_mechanisms"][horizon]
        print(f"{horizon:>7}  {row['multiple']:6.2f}  {core['multiple']:12.2f}"
              f"  {band['p10']:.2f}-{band['p90']:<8.2f}"
              f"  {band['inside']} / core {band['core_inside']}")
    print("capital elasticity (dln multiple / dln capital):",
          doc["capital_elasticity"])
    print("binder share:", doc["potentials"]["binder_share"])
    print("sigma sweep (50y):", doc["sigma_sweep"])
    print("written:", REPORT.relative_to(ROOT) if not args.no_write else "no")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
