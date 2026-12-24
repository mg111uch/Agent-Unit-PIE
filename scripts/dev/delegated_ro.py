#!/usr/bin/env python3
"""Read-only delegated bridge for a small allowlist of pie capabilities.

    python scripts/dev/delegated_ro.py tree_hash --json-args '{"path":"..."}'
    python scripts/dev/delegated_ro.py structured_read --json-args '{...}'

Subcommands: packet_probe, structured_read, artifact_digest, tree_hash,
db_logical_hash, sm_overview. Prints the raw JSON result and exits with the
underlying return code.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))

SUBCOMMANDS = ("packet_probe", "structured_read", "artifact_digest",
               "tree_hash", "db_logical_hash", "sm_overview")


def _flag(key: str) -> str:
    return "--" + key.replace("_", "-")


def _cli_args(data) -> list[str]:
    """Convert a JSON dict/list into CLI argv for a script subcommand."""
    if isinstance(data, list):
        return [str(x) for x in data]
    if not isinstance(data, dict):
        raise ValueError("json-args must be a JSON object or list")
    out: list[str] = []
    for key, val in data.items():
        if val is None:
            continue
        flag = _flag(key)
        if isinstance(val, bool):
            if val:
                out.append(flag)
        elif key == "prefixes" and isinstance(val, list):
            out.extend([flag, ",".join(str(x) for x in val)])
        elif isinstance(val, list):
            for item in val:
                out.extend([flag, str(item)])
        else:
            out.extend([flag, str(val)])
    return out


def _run_cli(script: Path, args: list[str]) -> int:
    cp = subprocess.run([sys.executable, str(script), *args],
                        cwd=ROOT, capture_output=True, shell=False)
    if cp.stdout:
        sys.stdout.write(cp.stdout.decode("utf-8", errors="replace"))
    if cp.stderr:
        sys.stderr.write(cp.stderr.decode("utf-8", errors="replace"))
    return cp.returncode


def _run_import(name: str, data) -> int:
    from agent_core.tools import (artifact_digest, db_logical_hash,
                                  structured_read)
    funcs = {"structured_read": structured_read,
             "artifact_digest": artifact_digest,
             "db_logical_hash": db_logical_hash}
    result = funcs[name](data if isinstance(data, dict) else {})
    if getattr(result, "ok", False):
        body = result.data if result.data else "{}"
        try:
            json.loads(body)
        except ValueError:
            body = json.dumps({"data": body})
        print(body)
        return 0
    print(json.dumps({"ok": False, "error_type": getattr(result, "error_type", ""),
                      "message": getattr(result, "message", ""),
                      "suggestion": getattr(result, "suggestion", "")}))
    return 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("subcommand", choices=SUBCOMMANDS)
    ap.add_argument("--json-args", default="{}",
                    help="JSON object (or list) passed to the implementation")
    a = ap.parse_args(argv)
    try:
        data = json.loads(a.json_args) if a.json_args else {}
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": f"invalid --json-args: {exc}"}))
        return 1
    try:
        if a.subcommand == "packet_probe":
            return _run_cli(ROOT / "scripts/dev/packet_probe.py", _cli_args(data))
        if a.subcommand == "tree_hash":
            return _run_cli(ROOT / "scripts/dev/tree_hash.py", _cli_args(data))
        if a.subcommand == "sm_overview":
            return _run_cli(ROOT / "scripts/dev/sm_overview.py", _cli_args(data))
        return _run_import(a.subcommand, data)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
