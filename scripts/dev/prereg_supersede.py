#!/usr/bin/env python3
"""Supersede a hash-locked preregistration safely, or diff two preregs.

    python scripts/dev/prereg_supersede.py --prereg research/pattern_prereg.json --reason "hash scope"
    python scripts/dev/prereg_supersede.py --diff old.json new.json

Copy -> sha verify -> delete original. Refuses if the superseded copy exists.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import date
from pathlib import Path


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def superseded_path(path: Path, today: date | None = None) -> Path:
    stamp = (today or date.today()).strftime("%Y%m%d")
    return path.with_name(f"{path.stem}_superseded_{stamp}{path.suffix}")


def supersede(path: Path, reason: str = "", today: date | None = None) -> dict:
    if not path.exists():
        raise SystemExit(f"prereg not found: {path}")
    dest = superseded_path(path, today)
    if dest.exists():
        raise SystemExit(f"refusing: superseded copy already exists: {dest}")
    old_sha = _sha(path)
    shutil.copy2(path, dest)
    if _sha(dest) != old_sha:
        raise SystemExit("copy verification failed (sha mismatch) — original kept")
    path.unlink()
    return {"old_sha": old_sha, "copied_to": str(dest), "reason": reason}


def diff_preregs(a: Path, b: Path) -> dict:
    left = json.loads(a.read_text())
    right = json.loads(b.read_text())
    out = {}
    for key in sorted(set(left) | set(right)):
        if left.get(key) != right.get(key):
            out[key] = {"a": left.get(key), "b": right.get(key)}
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Supersede/diff preregistration files.")
    parser.add_argument("--prereg")
    parser.add_argument("--reason", default="")
    parser.add_argument("--diff", nargs=2, metavar=("A", "B"))
    args = parser.parse_args(argv)
    if args.diff:
        print(json.dumps(diff_preregs(Path(args.diff[0]), Path(args.diff[1])), indent=2, sort_keys=True))
        return 0
    if not args.prereg:
        parser.error("need --prereg PATH or --diff A B")
    print(json.dumps(supersede(Path(args.prereg), args.reason), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
