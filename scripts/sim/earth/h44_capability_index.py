"""H44/H49 — write or check the Civilizational Capability Index report.

    conda run -n myenv python scripts/sim/earth/h44_capability_index.py
    conda run -n myenv python scripts/sim/earth/h44_capability_index.py --check

Reads the held `data/country_accounts.db` and the vault fetch log; fetches
nothing. Writes `data/reports/capability_index.{json,md}` plus `.sha256`
sidecars. `--check` regenerates in memory and fails if bytes differ. The report
is a measurement, not a forecast; missing stays `UNAVAILABLE`.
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


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--baseline", type=int, default=None,
                    help="baseline year (default 1990, clamped to first common year)")
    ap.add_argument("--latest", type=int, default=None,
                    help="latest year (default: last common year of the inputs)")
    ap.add_argument("--outdir", default=None, help="report directory")
    ap.add_argument("--check", action="store_true",
                    help="fail if stored report bytes differ from regenerated ones")
    ap.add_argument("--json", action="store_true", help="print the JSON report")
    args = ap.parse_args()

    report = cci.build(baseline=args.baseline, latest=args.latest)
    validation = report["registry_validation"]
    if not validation["ok"]:
        print("H44 REGISTRY VALIDATION FAILED")
        for problem in validation["problems"]:
            print(f"  - {problem}")
        return 2
    if args.check:
        ok = rep.check(report, args.outdir)
        print(f"H44 CCI CHECK: {'OK' if ok else 'MISMATCH'}")
        return 0 if ok else 1

    paths = rep.write(report, args.outdir)
    if args.json:
        print(json.dumps(report, indent=1, sort_keys=True))
    ic, wc = report["ind"]["composite"], report["wld"]["composite"]
    print("H44/H49/H53 CIVILIZATIONAL CAPABILITY INDEX v1.1")
    print(f"window {report['ind']['baseline_year']} -> {report['ind']['latest_year']} "
          f"(measurement, not a forecast)")
    print(f"Scale Index IND: {ic.get('cci', 'NOT COMPUTED')} "
          f"(coverage {ic['coverage_fraction']:.1%}, {ic['pillars_used']} pillars)")
    print(f"Scale Index WLD: {wc.get('cci', 'NOT COMPUTED')} "
          f"(coverage {wc['coverage_fraction']:.1%}, {wc['pillars_used']} pillars)")
    for pid, pillar in report["ind"]["pillars"].items():
        print(f"  {pid:26s} ratio={pillar['ratio']} n={pillar['n_indicators']}")
    g = report["ind"]["guardrails"]
    print(f"guardrails: {g['status']} (assessed {g['assessed']}/3) "
          f"admissible={report['ind']['admissible']}")
    rc = report["ind"]["reality_check"]
    print(f"observed composite CAGR: {rc['observed_composite_cagr']} "
          f"over {rc['observed_years']} years (arithmetic only)")
    print(f"wrote {paths['json']} and {paths['md']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
