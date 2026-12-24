#!/usr/bin/env python3
"""Render a delegation prompt skeleton from a task spec.

    python scripts/dev/delegation_prompt.py --spec task.json

Spec: {title, context_files:[], owned_files:[], constraints:[],
       verify_cmds:[], end_marker, model_hint?}
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REQUIRED = ("title", "owned_files", "end_marker")


def render(spec: dict) -> str:
    lines = [f"# Task: {spec['title']}", ""]
    if spec.get("model_hint"):
        lines += [f"Model hint: {spec['model_hint']}", ""]
    lines += ["## Context (read first)"]
    lines += [f"- {p}" for p in spec.get("context_files") or []] or ["- (none)"]
    lines += ["", "## Owned files (ONLY these may be edited)"]
    lines += [f"- {p}" for p in spec["owned_files"]]
    lines += ["", "## Constraints"]
    lines += [f"- {c}" for c in spec.get("constraints") or []] or ["- (none)"]
    lines += ["", "## Verify (exact commands)"]
    if spec.get("verify_cmds"):
        lines += ["```bash", *spec["verify_cmds"], "```"]
    else:
        lines += ["- (none specified)"]
    lines += ["", "## Report format",
              "- List files changed, then paste each verification command and its verbatim output.",
              "- Report anything that could not be run and why.",
              "", str(spec["end_marker"])]
    return "\n".join(lines) + "\n"


def validate(spec) -> str | None:
    if not isinstance(spec, dict):
        return "spec must be a JSON object"
    missing = [key for key in REQUIRED if not spec.get(key)]
    if missing:
        return f"missing required field(s): {', '.join(missing)}"
    if not isinstance(spec["owned_files"], list) or not spec["owned_files"]:
        return "owned_files must be a non-empty list"
    return None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Render a delegation prompt skeleton.")
    parser.add_argument("--spec", required=True)
    args = parser.parse_args(argv)
    try:
        spec = json.loads(Path(args.spec).read_text())
    except (OSError, ValueError) as exc:
        print(f"error: bad spec: {exc}", file=sys.stderr)
        return 2
    problem = validate(spec)
    if problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    print(render(spec), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
