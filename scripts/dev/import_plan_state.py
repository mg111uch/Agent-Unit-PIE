#!/usr/bin/env python3
"""Register PLAN_STATE.md handouts into the kernel `project_history` topic.

Each `## HNN ...` section becomes one node (kind `handout_log`) with its full
text in metadata.body, plus one thin `dev_change` timeline event. Idempotent by
node name; dry-run by default.

    conda run -n myenv python scripts/dev/import_plan_state.py --write
"""
from __future__ import annotations

import argparse
import json
import sys

import kernel_history as kh


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--last", type=int, default=None)
    a = ap.parse_args(argv)
    nodes = kh.parse_handouts()
    if a.last is not None:
        nodes = nodes[-a.last:]
    if not a.write:
        if a.json:
            print(json.dumps({"planned": len(nodes), "write": False,
                              "names": [n["name"] for n in nodes]}, indent=2))
        else:
            print(f"DRY RUN — {len(nodes)} handout node(s) for {kh.TOPIC}:")
            for n in nodes:
                print(f"  {n['name']}")
            print("Re-run with --write to persist.")
        return 0
    result = kh.write_nodes(nodes)
    print(json.dumps(result, indent=2) if a.json else
          f"added={result.get('added', 0)} skipped={result.get('skipped', 0)} "
          f"events={result.get('events', 0)} exit={result['returncode']}")
    return result["returncode"]


if __name__ == "__main__":
    sys.exit(main())
