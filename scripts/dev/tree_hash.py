#!/usr/bin/env python3
"""CLI wrapper for PIE tree_hash (sorted-file sha256 manifest hash).

Uses agent_core.tools.tree_hash when importable; otherwise replicates its
exact algorithm from agent_core/tools/harness_tools3.py (relpath + NUL +
per-file sha256 hex + newline in sorted order, skipping __pycache__ and
capping at 5000 files).
    python scripts/dev/tree_hash.py --path <dir> [--glob '*.py']
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))


def _fallback_tree_hash(path: str, pattern: str) -> dict:
    root = ROOT / str(path)
    if not root.is_dir():
        raise ValueError(f"not a directory: {root}")
    h = hashlib.sha256()
    n = 0
    for f in sorted(root.rglob(pattern)):
        if "__pycache__" in f.parts or n >= 5000:
            continue
        h.update(str(f.relative_to(root)).encode() + b"\0"
                 + hashlib.sha256(f.read_bytes()).hexdigest().encode() + b"\n")
        n += 1
    try:
        shown = str(root.relative_to(ROOT))
    except ValueError:
        shown = str(root)
    return {"path": shown, "glob": pattern, "files": n, "sha256": h.hexdigest()}


def compute(path: str, pattern: str = "*.py") -> dict:
    """Call PIE tree_hash if importable; else exact fallback replication."""
    try:
        from agent_core.tools import tree_hash as pie_tree_hash
        result = pie_tree_hash({"path": str(path), "glob": pattern})
        if getattr(result, "ok", False):
            return json.loads(result.data)
        raise ValueError(getattr(result, "message", "tree_hash failed"))
    except Exception:
        return _fallback_tree_hash(str(path), pattern)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--path", required=True)
    ap.add_argument("--glob", default="*.py")
    a = ap.parse_args(argv)
    try:
        data = compute(a.path, a.glob)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        return 1
    print(json.dumps(data, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
