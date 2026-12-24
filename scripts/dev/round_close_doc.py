#!/usr/bin/env python3
"""Apply a validate-then-apply doc/close patch spec, then run regen commands.

    python scripts/dev/round_close_doc.py --spec close.json

Spec: {"patches": [{"file", "old", "new"}], "regen": [[cmd...], ...]}
Every patch target is validated (old occurs exactly once) BEFORE any write, so
a mismatch aborts with rc1 and leaves all files untouched.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def plan_patches(patches: list[dict]) -> tuple[list[dict], list[str]]:
    planned, errors = [], []
    for i, patch in enumerate(patches):
        path = Path(str(patch.get("file", "")))
        old = str(patch.get("old", ""))
        try:
            text = path.read_text()
        except OSError as exc:
            errors.append(f"patches[{i}] {path}: {type(exc).__name__}: {exc}")
            continue
        count = text.count(old)
        if count != 1:
            errors.append(f"patches[{i}] {path}: old string occurs {count}x (need exactly 1)")
            continue
        planned.append({"path": path, "old": old, "new": str(patch.get("new", ""))})
    return planned, errors


def apply_planned(planned: list[dict]) -> list[str]:
    touched = []
    for item in planned:
        text = item["path"].read_text()
        item["path"].write_text(text.replace(item["old"], item["new"], 1))
        touched.append(str(item["path"]))
    return touched


def close(spec: dict) -> dict:
    planned, errors = plan_patches(spec.get("patches") or [])
    if errors:
        return {"ok": False, "step": "patches", "errors": errors, "patched": [], "regen_rcs": []}
    patched = apply_planned(planned)
    regen_rcs = []
    for cmd in spec.get("regen") or []:
        proc = subprocess.run([str(x) for x in cmd], capture_output=True, text=True)
        regen_rcs.append(proc.returncode)
        if proc.returncode != 0:
            return {"ok": False, "step": f"regen: {' '.join(map(str, cmd))}",
                    "patched": patched, "regen_rcs": regen_rcs,
                    "detail": (proc.stderr or proc.stdout)[-400:]}
    return {"ok": True, "patched": patched, "regen_rcs": regen_rcs}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Validate-then-apply close patches + regen.")
    parser.add_argument("--spec", required=True)
    args = parser.parse_args(argv)
    try:
        spec = json.loads(Path(args.spec).read_text())
    except (OSError, ValueError) as exc:
        print(f"error: bad spec: {exc}", file=sys.stderr)
        return 2
    out = close(spec)
    print(json.dumps(out, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
