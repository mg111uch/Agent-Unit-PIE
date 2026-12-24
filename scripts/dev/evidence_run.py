#!/usr/bin/env python3
"""Capture one command as an immutable evidence bundle (NOV-D01).

    python scripts/dev/evidence_run.py --out-dir <dir> --label <name> \
        [--script <runner.py>] [--input <file> ...] [--output <file> ...] \
        -- <argv...>

Runs argv with subprocess (cwd=workspace root, never shell=True), copies the
optional runner script into <out-dir>/runners/, hashes inputs/outputs, and
writes <out-dir>/<label>.json. Prints compact JSON; exits with the child rc
(or 1 on infrastructure error).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _resolve(path: str | Path) -> Path:
    p = Path(path)
    return p if p.is_absolute() else ROOT / p


def _sha16(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def run_evidence(out_dir: Path, label: str, argv: list[str],
                 script: Path | None = None,
                 inputs: list[str] | None = None,
                 outputs: list[str] | None = None) -> dict:
    """Execute argv and write the JSON evidence record; return it."""
    out_dir = _resolve(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    input_hashes: dict[str, str] = {}
    for raw in inputs or []:
        p = _resolve(raw)
        if not p.is_file():
            raise FileNotFoundError(f"input missing: {raw}")
        input_hashes[str(raw)] = _sha16(p) or ""
    runner_copy = None
    if script is not None:
        sp = _resolve(script)
        if not sp.is_file():
            raise FileNotFoundError(f"script missing: {script}")
        runners = out_dir / "runners"
        runners.mkdir(parents=True, exist_ok=True)
        dest = runners / sp.name
        shutil.copy2(sp, dest)
        runner_copy = {"path": str(dest), "sha16": _sha16(dest) or ""}
    start = time.monotonic()
    proc = subprocess.run(argv, cwd=ROOT, capture_output=True, shell=False)
    seconds = round(time.monotonic() - start, 4)
    out_hashes = {str(raw): _sha16(_resolve(raw)) for raw in (outputs or [])}
    record = {
        "label": label,
        "argv": list(argv),
        "rc": proc.returncode,
        "seconds": seconds,
        "stdout_sha16": hashlib.sha256(proc.stdout).hexdigest()[:16],
        "stderr_sha16": hashlib.sha256(proc.stderr).hexdigest()[:16],
        "stdout_tail": proc.stdout.decode("utf-8", errors="replace")[-2000:],
        "inputs": input_hashes,
        "outputs": out_hashes,
        "runner_copy": runner_copy,
    }
    (out_dir / f"{label}.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    return record


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--script")
    ap.add_argument("--input", action="append", default=[], metavar="FILE")
    ap.add_argument("--output", action="append", default=[], metavar="FILE")
    ap.add_argument("cmd", nargs=argparse.REMAINDER,
                    help="command argv after --")
    a = ap.parse_args(argv)
    cmd = list(a.cmd)
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        print(json.dumps({"ok": False, "error": "missing command after --"}))
        return 1
    try:
        rec = run_evidence(Path(a.out_dir), a.label, cmd,
                           script=Path(a.script) if a.script else None,
                           inputs=a.input, outputs=a.output)
    except Exception as exc:  # infra failure -> rc 1
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 1
    print(json.dumps(rec, ensure_ascii=False))
    return rec["rc"]


if __name__ == "__main__":
    raise SystemExit(main())
