#!/usr/bin/env python3
"""F-07 CLI: derive/seed city-twin relations into the kernel retriever.

    python scripts/kernel/city_relations.py --summary
    python scripts/kernel/city_relations.py --write
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase" / "modules"))

from modules.digital_twins import city_relations as cr  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true", help="seed eligible facts and typed edges")
    g.add_argument("--summary", action="store_true", help="show the derived projection only")
    a = ap.parse_args()
    states = cr.load_states()
    out = {}
    for city_id, state in states.items():
        out[city_id] = (cr.seed(state) if a.write else cr.derive(state))
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
