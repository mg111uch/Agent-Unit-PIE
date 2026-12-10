#!/usr/bin/env python3
"""Record one iteration directly into kernel `project_history` (active source).

Spec JSON (file via --spec):
  {iteration, date, tag?, goal, outcome, changes:[[file, note]], tests:[...],
   register_changes:[...], open:[...]}

Writes one node + one thin dev_change timeline event, then regenerates the
derived `04_iteration_log.md` markdown view.

    conda run -n myenv python scripts/dev/record_iteration.py --spec iter.json --write
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import kernel_history as kh


def build_node(spec: dict) -> dict:
    number, date = int(spec["iteration"]), spec["date"]
    tag = spec.get("tag", "")
    goal, outcome = spec.get("goal", ""), spec.get("outcome", "")
    body = [f"**Goal:** {goal}", f"**Outcome:** {outcome}", ""]
    for title, rows in (("Changes", spec.get("changes", [])),
                        ("Tests", spec.get("tests", []))):
        if not rows:
            continue
        body += [f"### {title}", "| Item | Detail |", "|---|---|"]
        for row in rows:
            a, b = (row + [""])[:2] if isinstance(row, list) else (str(row), "")
            body.append(f"| {a} | {b} |")
        body.append("")
    for title, key in (("Register changes", "register_changes"),
                       ("Open at iteration end", "open")):
        rows = spec.get(key, [])
        if rows:
            body += [f"### {title}"] + [f"- {r}" for r in rows] + [""]
    labels = [str(x) for row in spec.get("changes", [])
              for x in (row if isinstance(row, list) else [row])]
    ids = []
    for value in [tag, " ".join(labels), " ".join(spec.get("register_changes", []))]:
        for hit in kh.ID_RE.findall(value):
            if hit not in ids:
                ids.append(hit)
    return {
        "name": f"Iteration {number} — {date}" + (f" ({tag})" if tag else ""),
        "side": "argument", "type": "argument",
        "premise": f"Goal: {goal} Outcome: {outcome}"[:500], "confidence": 1.0,
        "sources": [f"system_devpt_reports/04_iteration_log.md#iteration-{number}"],
        "metadata": {"kind": "iteration_log", "iteration": number, "date": date,
                     "tag": tag, "outcome_summary": outcome[:200],
                     "loopholes": ids[:20], "body": "\n".join(body).strip()},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", type=Path, required=True)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--render", action="store_true",
                    help="regenerate the derived markdown after write")
    a = ap.parse_args(argv)
    spec = json.loads(a.spec.read_text(encoding="utf-8"))
    node = build_node(spec)
    if not a.write:
        print(json.dumps({"node": node, "write": False}, indent=2))
        return 0
    result = kh.write_nodes([node])
    print(json.dumps(result, indent=2))
    if a.render and result.get("returncode") == 0:
        from render_iteration_log import render
        render(write=True)
    return result["returncode"]


if __name__ == "__main__":
    sys.exit(main())
