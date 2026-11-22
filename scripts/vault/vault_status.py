"""Vault coverage report per city (H02).

    conda run -n myenv python scripts/vault/vault_status.py
    conda run -n myenv python scripts/vault/vault_status.py --all-fields
    conda run -n myenv python scripts/vault/vault_status.py --json

Defaults to the ten TWN fields, so the table is directly comparable with
`scripts/sim/twins/twin_coverage.py`. Missing fields are listed by name; they are never
counted as zero.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault import api  # noqa: E402
from modules.data_vault.field_registry import TWN_FIELDS  # noqa: E402
from modules.data_vault.ingest import CITIES  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402


def report(root: str, all_fields: bool) -> dict:
    store = VaultStore(root or None)
    fields = api.fields(root=store.root) if all_fields else list(TWN_FIELDS)
    return {"root": str(store.root), "version": store.manifest_version(),
            "fields": fields,
            "cities": {name: api.coverage(city_id, fields, root=store.root)
                       for name, city_id in CITIES.items()}}


def render(payload: dict) -> str:
    lines = [f"VAULT COVERAGE ({len(payload['fields'])} fields) "
             f"version={payload['version']}", "",
             f"{'city':8} {'observed':>8} {'placeholder':>11} "
             f"{'missing':>7} {'coverage':>9}", "-" * 50]
    for name, row in payload["cities"].items():
        lines.append(f"{name:8} {row['observed']:>8} "
                     f"{row['placeholder']:>11} {row['missing']:>7} "
                     f"{row['coverage']:>9.1%}")
    for name, row in payload["cities"].items():
        gaps = [k for k, v in row["by_field"].items() if v == "missing"]
        if gaps:
            lines.append(f"  {name} missing: {', '.join(gaps)}")
    return "\n".join(lines)


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default="")
    ap.add_argument("--all-fields", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    payload = report(args.root, args.all_fields)
    print(json.dumps(payload, indent=1) if args.json else render(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
