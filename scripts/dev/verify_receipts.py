#!/usr/bin/env python3
"""NOV-3: receipt sampler/verifier for probe_stamp run-dir receipts.

Reads the format probe_stamp.py writes (``.probe_stamp.json``:
``{artifact: {sha16, rc, cmd, ts}}``), recomputes each artifact's sha256[:16]
and deterministically samples ONE receipt. With ``--rerun-sample`` it re-runs
that receipt's stored ``cmd`` (shlex-split argv, no shell) and compares rc.

    python scripts/dev/verify_receipts.py --stamp RUN_DIR [--sample-seed 0] [--rerun-sample]

Hash-only mode applies when the stamp has no sha16/cmd fields. rc 1 on any
mismatch or sampled rerun rc difference.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAMP_NAME = ".probe_stamp.json"


def resolve_stamp(path: str | Path) -> Path:
    p = Path(path)
    return p / STAMP_NAME if p.is_dir() else p


def sha16(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def load_receipts(stamp_path: Path) -> dict:
    data = json.loads(stamp_path.read_text())
    if not isinstance(data, dict):
        raise ValueError(f"{stamp_path} is not a receipt mapping")
    return data


def pick_sample(names, stamp_path: Path, seed: int):
    """Deterministic pick: seed + stamp path hash, over sorted artifact names."""
    if not names:
        return None
    rng = random.Random(f"{seed}:{stamp_path.resolve()}")
    return rng.choice(sorted(names))


def rerun(cmd: str) -> int:
    argv = shlex.split(cmd)
    if not argv:
        raise ValueError("empty command")
    return subprocess.run(argv, cwd=str(ROOT), capture_output=True, shell=False).returncode


def verify(stamp_path: Path, sample_seed: int = 0, rerun_sample: bool = False) -> dict:
    receipts = load_receipts(stamp_path)
    base = stamp_path.parent
    mismatches = []
    checked = 0
    for name in sorted(receipts):
        entry = receipts[name]
        checked += 1
        if not isinstance(entry, dict) or "sha16" not in entry:
            mismatches.append({"artifact": name, "reason": "receipt has no sha16 (hash-only gap)"})
            continue
        artifact = base / name
        if not artifact.exists():
            mismatches.append({"artifact": name, "reason": "artifact missing"})
        elif sha16(artifact) != entry["sha16"]:
            mismatches.append({"artifact": name, "reason": "sha16 mismatch"})

    sampled_name = pick_sample(receipts.keys(), stamp_path, sample_seed)
    sampled = {"id": sampled_name, "cmd": None, "rc": None, "expected_rc": None, "ran": False}
    if sampled_name:
        entry = receipts[sampled_name]
        sampled["cmd"] = entry.get("cmd")
        sampled["expected_rc"] = entry.get("rc")
        if rerun_sample and entry.get("cmd"):
            sampled["rc"] = rerun(entry["cmd"])
            sampled["ran"] = True
    mode = "hash+rerun" if sampled["ran"] else "hash-only"
    ok = not mismatches and (not sampled["ran"] or sampled["rc"] == sampled["expected_rc"])
    return {"ok": ok, "checked": checked, "mismatches": mismatches,
            "sampled": sampled, "mode": mode}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Verify/sample probe_stamp receipts.")
    parser.add_argument("--stamp", required=True, help=".probe_stamp.json file or run dir")
    parser.add_argument("--sample-seed", type=int, default=0)
    parser.add_argument("--rerun-sample", action="store_true")
    args = parser.parse_args(argv)
    stamp_path = resolve_stamp(args.stamp)
    if not stamp_path.is_file():
        print(f"error: stamp not found: {stamp_path}", file=sys.stderr)
        return 2
    try:
        result = verify(stamp_path, args.sample_seed, args.rerun_sample)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
