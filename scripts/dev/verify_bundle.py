#!/usr/bin/env python3
"""Declarative verification bundle -> one hash-stamped JSON receipt.

    python scripts/dev/verify_bundle.py --spec verify.json [--out receipt.json]

Spec: {"node_check": [...], "grep_counts": [{"pattern","path","expect"?}],
       "pytest": [...], "live_cmd": [...]?}
Stdlib only (node/pytest via subprocess).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

TIMEOUT = 120


def _tail(text: str, n: int = 3) -> str:
    return "\n".join((text or "").strip().splitlines()[-n:])


def _check(kind: str, target: str, ok: bool, detail: str) -> dict:
    return {"kind": kind, "target": target, "status": "pass" if ok else "fail", "detail": detail}


def run_spec(spec: dict) -> list[dict]:
    checks = []
    for path in spec.get("node_check") or []:
        proc = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
        checks.append(_check("node_check", str(path), proc.returncode == 0,
                             _tail(proc.stderr or proc.stdout) or "ok"))
    for item in spec.get("grep_counts") or []:
        pattern, path = str(item.get("pattern", "")), Path(str(item.get("path", "")))
        expect = item.get("expect")
        try:
            count = sum(1 for line in path.read_text(errors="replace").splitlines()
                        if re.search(pattern, line))
            ok = expect is None or count == int(expect)
            detail = f"count={count}" + (f" expect={expect}" if expect is not None else "")
        except OSError as exc:
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        checks.append(_check("grep_counts", f"{pattern} @ {path}", ok, detail))
    pytest_paths = spec.get("pytest") or []
    if pytest_paths:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-o", "addopts=", *map(str, pytest_paths)],
            capture_output=True, text=True)
        checks.append(_check("pytest", ",".join(map(str, pytest_paths)), proc.returncode == 0,
                             _tail(proc.stdout or proc.stderr)))
    live = spec.get("live_cmd")
    if live:
        try:
            proc = subprocess.run([str(x) for x in live], capture_output=True, text=True,
                                  timeout=TIMEOUT)
            checks.append(_check("live_cmd", " ".join(map(str, live)), proc.returncode == 0,
                                 _tail(proc.stdout or proc.stderr)))
        except subprocess.TimeoutExpired:
            checks.append(_check("live_cmd", " ".join(map(str, live)), False, f"timeout {TIMEOUT}s"))
    return checks


def build_receipt(spec: dict) -> dict:
    checks = run_spec(spec)
    canonical = json.dumps(spec, sort_keys=True, separators=(",", ":"))
    return {
        "ok": all(c["status"] == "pass" for c in checks),
        "checks": checks,
        "sha256_of_spec": hashlib.sha256(canonical.encode()).hexdigest(),
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Run a declarative verify spec.")
    parser.add_argument("--spec", required=True)
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    try:
        spec = json.loads(Path(args.spec).read_text())
    except (OSError, ValueError) as exc:
        print(f"error: bad spec: {exc}", file=sys.stderr)
        return 2
    receipt = build_receipt(spec)
    text = json.dumps(receipt, indent=2)
    print(text)
    if args.out:
        Path(args.out).write_text(text)
    return 0 if receipt["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
