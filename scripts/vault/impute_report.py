"""Print (and optionally write) the H06 imputation report.

    conda run -n myenv python scripts/vault/impute_report.py
    conda run -n myenv python scripts/vault/impute_report.py --write
    conda run -n myenv python scripts/vault/impute_report.py --json

Without `--write` nothing enters the vault: it is a dry run over the same
deterministic LOO validation. `--write` appends accepted `imputed` rows with
intervals and writes `data/vault/imputation_report.json`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault import impute  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402


def render(report: Dict[str, Any]) -> str:
    lines = [f"IMPUTATION REPORT ({report['version']})",
             f"features: {', '.join(report['features'])} | "
             f"lambda={report['lambda']} | min donors={report['min_donors']} | "
             f"accept MAPE <= {report['max_mape']:.0%} and coverage >= "
             f"{report['min_coverage']:.0%}", "",
             f"{'field':30} {'donors':>6} {'MAPE':>8} {'cover':>7} "
             f"{'status':>10} {'filled':>7}"]
    lines.append("-" * 76)
    for field, row in sorted(report["fields"].items()):
        loo = row.get("loo") or {}
        lines.append(
            f"{field:30} {row.get('donors', 0):>6} "
            f"{_pct(loo.get('mape')):>8} {_pct(loo.get('coverage')):>7} "
            f"{row.get('status', '?'):>10} {len(row.get('filled') or []):>7}")
    accepted = [f for f, r in report["fields"].items() if r.get("status") == "accepted"]
    rejected = [(f, r.get("reason")) for f, r in report["fields"].items()
                if r.get("status") == "rejected"]
    lines += ["", f"accepted: {', '.join(sorted(accepted)) or 'none'}",
              f"ineligible: {', '.join(sorted(f for f, r in report['fields'].items() if r.get('status') == 'ineligible')) or 'none'}"]
    for field, reason in sorted(rejected):
        lines.append(f"rejected: {field} — {reason}")
    lines += ["", "PER-TIER LOO"]
    for field in sorted(accepted):
        tiers = report["fields"][field].get("loo_by_tier") or {}
        lines.append(f"  {field}: " + ", ".join(
            f"{tier} n={row['n']} MAPE={row['mape']:.0%}" for tier, row in tiers.items()))
    lines += ["", "FILLED VALUES (imputed; not anchors)"]
    fills = [(field, fill) for field, row in sorted(report["fields"].items())
             for fill in (row.get("filled") or [])]
    for field, fill in fills:
        low, high = fill["interval"]
        lines.append(f"  {fill['city_id']:16} {field:28} {fill['value']:>10.4f} "
                     f"[{low:.4f}, {high:.4f}] {fill['tier']}")
    back = report.get("kanpur_backmap") or {}
    lines += ["", f"KANPUR BACKMAP: {back.get('status')}"]
    for field in ("road_km", "power_supply_hours"):
        row = back.get(field) or {}
        lines.append(f"  {field}: single-donor={row.get('kanpur_single_donor_scaled')} "
                     f"pooled={row.get('pooled_tier')} — {row.get('validation')}")
    lines.append(f"  decision: {back.get('decision')}")
    return "\n".join(lines)


def _pct(value: Optional[float]) -> str:
    return "—" if value is None else f"{value:.0%}"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default="")
    ap.add_argument("--staging", default="/tmp/opencode/vault_fetch")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    store = VaultStore(args.root or None)
    report = impute.run(store, write=args.write, staging=args.staging)
    print(json.dumps(report, indent=1) if args.json else render(report))
    if args.write:
        print(f"\nwritten: {store.root / 'imputation_report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
