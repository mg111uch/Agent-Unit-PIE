#!/usr/bin/env python3
"""F-04 CLI: materialize or verify the capability knowledge graph.

    python scripts/kernel/capability_graph.py --write
    python scripts/kernel/capability_graph.py --check
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "codebase"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "codebase" / "modules"))

from kernel import capability_graph as cg  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true", help="project sources into kernel.db")
    g.add_argument("--check", action="store_true", help="verify projection freshness")
    g.add_argument("--dry-run", action="store_true", help="show projection size only")
    a = ap.parse_args()
    out = (cg.check() if a.check else
           cg.materialize(write=False) if a.dry_run else cg.materialize())
    print(json.dumps(out, indent=2))
    return 0 if (not a.check or out["ok"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
