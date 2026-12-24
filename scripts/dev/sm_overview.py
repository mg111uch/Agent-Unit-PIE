#!/usr/bin/env python3
"""CLI wrapper for agent_core.tools.harness_tools5.sm_overview.

Prints the parsed JSON data payload (workflow state overview) or a JSON error.
    python scripts/dev/sm_overview.py --prefixes handout,council_cycle \
        --db-path data/kernel.db
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--prefixes", default="",
                    help="comma-separated workflow key prefixes (default: all known)")
    ap.add_argument("--db-path", default="data/kernel.db")
    a = ap.parse_args(argv)
    prefixes = [p.strip() for p in a.prefixes.split(",") if p.strip()]
    from agent_core.tools.harness_tools5 import sm_overview
    result = sm_overview({"prefixes": prefixes or None, "db_path": a.db_path})
    if not result.ok:
        print(json.dumps({"ok": False, "error": result.message,
                          "suggestion": result.suggestion}, indent=2))
        return 1
    data = json.loads(result.data) if isinstance(result.data, str) else result.data
    print(json.dumps(data, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
