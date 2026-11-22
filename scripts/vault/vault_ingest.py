"""Ingest the existing Delhi/Kanpur data into the vault (H02).

    conda run -n myenv python scripts/vault/vault_ingest.py
    conda run -n myenv python scripts/vault/vault_ingest.py --city delhi --root data/vault

Read-only over `data/twins/series/*` and the frozen city adapters. Re-running
is idempotent; raw snapshots are checksummed and never overwritten. No network.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.ingest import CITIES, ingest_all  # noqa: E402
from modules.data_vault.store import VAULT_VERSION, VaultStore  # noqa: E402


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default="", help="vault root (default data/vault)")
    ap.add_argument("--city", choices=sorted(CITIES) + ["all"], default="all")
    ap.add_argument("--version", default=VAULT_VERSION)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    store = VaultStore(args.root or None)
    store.ensure(args.version)
    cities = sorted(CITIES) if args.city == "all" else [args.city]
    result = ingest_all(store, cities)
    if args.json:
        print(json.dumps(result, indent=1))
    else:
        print(f"vault {store.root} · version {result['version']}")
        for name, row in result["cities"].items():
            cov = row["coverage"]
            print(f"{name:8} observed={cov['observed']} "
                  f"placeholder={cov['placeholder']} missing={cov['missing']} "
                  f"appended={len(row['appended'])} "
                  f"skipped={len(row['skipped'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
