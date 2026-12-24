#!/usr/bin/env python3
"""Preflight a mechanical file split before writing anything.

    python scripts/dev/split_preflight.py --original F --parts a.js,b.js \
        [--check-cmd "node --check {file}"]

Asserts (a) non-blank line multiset of the original equals the union of the
parts, (b) no duplicate top-level function/const/let/var names across parts,
(c) optional per-part check command. rc 1 on any failure.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

DEF_RE = re.compile(r"^(?:function|const|let|var)\s+([A-Za-z_$][\w$]*)")


def _sig(path: Path) -> Counter:
    return Counter(line for line in path.read_text().splitlines() if line.strip())


def preflight(original: Path, parts: list[Path], check_cmd: str | None = None) -> dict:
    src = _sig(original)
    union: Counter = Counter()
    dup_names: list[str] = []
    seen: Counter = Counter()
    for part in parts:
        union.update(_sig(part))
        for line in part.read_text().splitlines():
            match = DEF_RE.match(line)
            if match:
                seen[match.group(1)] += 1
    dup_names = sorted(name for name, n in seen.items() if n > 1)
    missing = src - union
    extra = union - src
    checks = []
    if check_cmd:
        for part in parts:
            cmd = check_cmd.replace("{file}", str(part))
            proc = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            checks.append({"target": str(part), "status": "pass" if proc.returncode == 0 else "fail",
                           "detail": (proc.stderr or proc.stdout or "").strip().splitlines()[-3:]})
    ok = not missing and not extra and not dup_names and all(c["status"] == "pass" for c in checks)
    return {
        "ok": ok,
        "missing": sum(missing.values()),
        "extra": sum(extra.values()),
        "missing_first5": [line for line, _ in missing.most_common(5)],
        "extra_first5": [line for line, _ in extra.most_common(5)],
        "dup_names": dup_names,
        "checks": checks,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Preflight a mechanical file split.")
    parser.add_argument("--original", required=True)
    parser.add_argument("--parts", required=True, help="comma-separated part files")
    parser.add_argument("--check-cmd")
    args = parser.parse_args(argv)
    parts = [Path(p.strip()) for p in args.parts.split(",") if p.strip()]
    verdict = preflight(Path(args.original), parts, args.check_cmd)
    print(json.dumps(verdict, indent=2))
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
