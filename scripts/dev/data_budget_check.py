#!/usr/bin/env python3
"""Metadata-only data budget flags (ARCH-D06 increment).

Reuses `scripts/dev/data_inventory.py` to walk only top-level `data/` entries
and apply hardcoded warning budgets:
  - `backups` warns above 1 GiB
  - other `cache` entries warn above 500 MiB
  - authoritative entries never warn
Flags only: no files are moved or deleted.

Prints JSON `{ok, entries:[{name,kind,owner,bytes,flag}]}`; exit 1 if any
entry is flagged.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_ROOT = ROOT / "data"
DEFAULT_REGISTRY = ROOT / "scripts/ops/store_registry.json"
MIB = 1024 ** 2
GIB = 1024 ** 3
BUDGETS = {
    "backups": 1 * GIB,
    "cache": 500 * MIB,
}


def _inventory_module():
    path = Path(__file__).resolve().with_name("data_inventory.py")
    spec = importlib.util.spec_from_file_location("pie_data_inventory", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_entries(data_root: Path | str, registry_path: Path | str):
    """Return inventory entries via data_inventory metadata-only walk."""
    inv = _inventory_module()
    return inv.build_inventory(Path(data_root), registry_path)


def threshold_for(name: str, kind: str,
                  budgets: dict | None = None) -> int | None:
    table = BUDGETS if budgets is None else budgets
    if name in table:
        return table[name]
    if kind in table:
        return table[kind]
    return None


def flag_for(name: str, kind: str, nbytes: int,
             budgets: dict | None = None) -> bool:
    limit = threshold_for(name, kind, budgets)
    return bool(limit is not None and nbytes > limit)


def build_report(entries: list[dict],
                 budgets: dict | None = None) -> dict:
    out = []
    for entry in sorted(entries, key=lambda e: str(e.get("name", ""))):
        name = str(entry.get("name", ""))
        kind = str(entry.get("kind", ""))
        owner = str(entry.get("owner", ""))
        nbytes = int(entry.get("bytes_sum", entry.get("bytes", 0)) or 0)
        out.append({
            "name": name,
            "kind": kind,
            "owner": owner,
            "bytes": nbytes,
            "flag": flag_for(name, kind, nbytes, budgets),
        })
    return {"ok": not any(e["flag"] for e in out), "entries": out}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-root", default=str(DEFAULT_DATA_ROOT),
                    help="data directory (top-level entries only)")
    ap.add_argument("--registry", default=str(DEFAULT_REGISTRY),
                    help="store_registry.json for owner lookup")
    a = ap.parse_args(argv)
    try:
        entries, _skipped = load_entries(a.data_root, a.registry)
        report = build_report(entries)
    except Exception as exc:
        report = {"ok": False, "entries": [],
                  "error": f"{type(exc).__name__}: {exc}"}
        print(json.dumps(report, sort_keys=True))
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
