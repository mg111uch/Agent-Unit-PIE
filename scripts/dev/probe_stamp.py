#!/usr/bin/env python3
"""Probe stamping for run-dir artifacts (NOV-D02).

    python scripts/dev/probe_stamp.py --run-dir <dir> --stamp
    python scripts/dev/probe_stamp.py --run-dir <dir> --check

--stamp runs packet_probe.py against H88_CANONICAL.md for every filled
*.md artifact in the run dir and records {artifact: {sha16, rc, cmd, ts}}
in <run-dir>/.probe_stamp.json. --check fails if any current filled artifact
is unstamped, stale (sha16 changed), or recorded a non-zero probe rc.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CANONICAL = ROOT / "batch_authoring/H88_CANONICAL.md"
STAMP_NAME = ".probe_stamp.json"


def _load_turn_init():
    spec = importlib.util.spec_from_file_location(
        "council_turn_init_stamp", ROOT / "scripts/dev/council_turn_init.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _resolve(path: str | Path) -> Path:
    p = Path(path)
    if p.is_absolute():
        return p
    cand = ROOT / p
    return cand if cand.exists() else p


def _sha16(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _artifacts(run_dir: Path, is_blank) -> list[Path]:
    out = []
    if not run_dir.exists():
        return out
    for p in sorted(run_dir.glob("*.md")):
        if is_blank(p):
            continue
        out.append(p)
    return out


def _ts() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def stamp_run(run_dir: Path) -> dict:
    run_dir = _resolve(run_dir)
    turn = _load_turn_init()
    stamps: dict[str, dict] = {}
    failed = []
    for p in _artifacts(run_dir, turn.is_blank):
        cmd = [sys.executable, str(ROOT / "scripts/dev/packet_probe.py"),
               "--artifact", str(p), "--canonical", str(CANONICAL)]
        cp = subprocess.run(cmd, cwd=ROOT, capture_output=True, shell=False)
        rc = cp.returncode
        stamps[p.name] = {
            "sha16": _sha16(p), "rc": rc,
            "cmd": " ".join(cmd), "ts": _ts(),
        }
        if rc != 0:
            failed.append(p.name)
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / STAMP_NAME).write_text(
        json.dumps(stamps, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    return {"ok": not failed, "run_dir": str(run_dir),
            "stamped": len(stamps), "failed": failed,
            "stamp_file": str(run_dir / STAMP_NAME)}


def check_run(run_dir: Path) -> dict:
    run_dir = _resolve(run_dir)
    turn = _load_turn_init()
    stamp_path = run_dir / STAMP_NAME
    if not stamp_path.exists():
        arts = [p.name for p in _artifacts(run_dir, turn.is_blank)]
        return {"ok": False, "run_dir": str(run_dir),
                "error": f"missing {STAMP_NAME}", "stale": [],
                "unstamped": arts, "failed": []}
    try:
        stamps = json.loads(stamp_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"ok": False, "run_dir": str(run_dir),
                "error": f"unreadable {STAMP_NAME}: {exc}", "stale": [],
                "unstamped": [], "failed": []}
    stale, unstamped, failed = [], [], []
    for p in _artifacts(run_dir, turn.is_blank):
        entry = stamps.get(p.name)
        if not isinstance(entry, dict):
            unstamped.append(p.name)
            continue
        if entry.get("sha16") != _sha16(p):
            stale.append(p.name)
        elif int(entry.get("rc", 1)) != 0:
            failed.append(p.name)
    ok = not (stale or unstamped or failed)
    return {"ok": ok, "run_dir": str(run_dir), "stale": stale,
            "unstamped": unstamped, "failed": failed}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-dir", required=True)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--stamp", action="store_true")
    mode.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    result = stamp_run(Path(a.run_dir)) if a.stamp else check_run(Path(a.run_dir))
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
