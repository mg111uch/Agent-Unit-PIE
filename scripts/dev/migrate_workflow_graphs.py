#!/usr/bin/env python3
"""Idempotent workflow graph migration: start/end boundaries + Agent_graph links.

Run: python scripts/dev/migrate_workflow_graphs.py [--check]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GE = ROOT / "codebase" / "modules" / "graph_editor"
if str(GE) not in sys.path:
    sys.path.insert(0, str(GE))
from workflow_index import (build_graph_index, migrate_workflows,  # noqa: E402
                            validate_graph_index)
WORKFLOWS = ROOT / "data" / "workflows"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="report without writing")
    args = ap.parse_args(argv)
    if not args.check:
        summary = migrate_workflows(str(WORKFLOWS), write=True)
        print(json.dumps({"migrated": summary["changed"]}, indent=2))
    index = build_graph_index(str(WORKFLOWS))
    report = validate_graph_index(index, str(WORKFLOWS))
    print(json.dumps({"graphs": len(index["graphs"]), "links": len(index["links"]),
                      "unlinked": index["unlinked"], "validation": report}, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
