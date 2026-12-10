"""H53 — write or check the Capability Index v1.1 report.

    conda run -n myenv python scripts/sim/earth/h53_capability_v11.py
    conda run -n myenv python scripts/sim/earth/h53_capability_v11.py --check
    conda run -n myenv python scripts/sim/earth/h53_capability_v11.py --json

Reads the held `data/country_accounts.db` and vault log; fetches nothing. The
report is a measurement, not a forecast. `--check` fails if stored bytes differ.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.earth import (  # noqa: E402
    capability_index as cci, capability_report as rep)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--baseline", type=int, default=None)
    ap.add_argument("--latest", type=int, default=None)
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    report = cci.build(baseline=args.baseline, latest=args.latest)
    validation = report["registry_validation"]
    if not validation["ok"]:
        print("H53 REGISTRY VALIDATION FAILED")
        for problem in validation["problems"]:
            print(f"  - {problem}")
        return 2
    if args.check:
        ok = rep.check(report, args.outdir)
        print(f"H53 CCI CHECK: {'OK' if ok else 'MISMATCH'}")
        return 0 if ok else 1
    paths = rep.write(report, args.outdir)
    if args.json:
        print(json.dumps(report, indent=1, sort_keys=True))
    ic, wc = report["ind"]["composite"], report["wld"]["composite"]
    print("H53 CIVILIZATIONAL CAPABILITY INDEX v1.1")
    print(f"window {report['ind']['baseline_year']} -> {report['ind']['latest_year']} "
          f"(measurement, not a forecast)")
    print(f"Scale Index IND: {ic.get('cci')} (coverage {ic['coverage_fraction']:.1%}, "
          f"{ic['pillars_used']} pillars)")
    print(f"Scale Index WLD: {wc.get('cci')} (coverage {wc['coverage_fraction']:.1%}, "
          f"{wc['pillars_used']} pillars)")
    print(f"v1 all-pillar reference: IND {report['ind']['v1_composite'].get('cci')} / "
          f"WLD {report['wld']['v1_composite'].get('cci')} "
          f"(coverage {report['ind']['v1_composite']['coverage_fraction']:.1%})")
    g = report["ind"]["guardrails"]
    print(f"guardrails: {g['status']} (assessed {g['assessed']}/3, effective breaches "
          f"{g['effective_breaches']}, within noise {g['noise_breaches']}) "
          f"admissible={report['ind']['admissible']}")
    p = report["ind"]["pace"]
    if p.get("computed"):
        print(f"pace: median {p['median']:.2%} range {p['min']:.2%}–{p['max']:.2%} "
              f"({p['windows']} windows)")
    print(f"wrote {paths['json']} and {paths['md']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
