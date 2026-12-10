#!/usr/bin/env python3
"""Run the CI fast-job locally and record per-step results (H46 G4).

Mirrors `.github/workflows/ci.yml` on this host. GitHub cannot run here, so this
record is the honest local substitute: every step is either run (rc + duration +
tail) or listed as skipped with a reason. A red step is recorded as failing,
never dropped.

    conda run -n myenv python scripts/ops/ci_local.py
    conda run -n myenv python scripts/ops/ci_local.py --json
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "system_devpt_reports" / "sim_twn" / "ci_local_run.json"
PY = sys.executable

FAST_TESTS = [
    "tests/test_h21_foundation.py", "tests/test_h20_gates.py",
    "tests/test_h17_integrity.py", "tests/test_bottleneck.py",
    "tests/test_human_core.py", "tests/test_h19_accounts.py",
    "tests/test_h18_sourcing.py", "tests/test_frozen_files.py",
]


def _commit() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() if out.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def _path_check() -> tuple[int, str]:
    """OPS-06: no personal absolute path in runtime code (agent_tools excluded)."""
    # Same semantics as the workflow's `grep -rn ... | grep -v agent_tools`:
    # the filter sees the `path:line:` prefix, so agent_tools files drop out.
    hits = []
    for path in (ROOT / "codebase").rglob("*.py"):
        try:
            for no, line in enumerate(path.read_text(errors="ignore").splitlines(), 1):
                record = f"{path.relative_to(ROOT)}:{no}:{line}"
                if "/home/manigupt" in line and "agent_tools" not in record:
                    hits.append(record)
        except OSError:
            continue
    return (1 if hits else 0), ("\n".join(hits[:20]) or "no personal paths")


def _summary(text: str) -> str:
    tail = [ln for ln in text.strip().splitlines() if ln.strip()][-6:]
    joined = " | ".join(tail)
    m = re.search(r"(\d+) passed", text)
    if m:
        joined = f"{m.group(1)} passed; " + joined
    return joined[-600:]


def _run(name: str, cmd: list[str], env: dict) -> dict:
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                           env=env, timeout=1800)
        rc, text = p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        rc, text = 124, "timeout after 1800s"
    except (OSError, subprocess.SubprocessError) as e:
        rc, text = 127, f"{type(e).__name__}: {e}"
    return {"name": name, "cmd": " ".join(str(c) for c in cmd[:4]), "rc": rc,
            "status": "pass" if rc == 0 else "fail",
            "duration_s": round(time.time() - t0, 1), "summary": _summary(text)}


def _kernel_step(env: dict) -> dict:
    """Seed a fresh checkout from the tracked topic exports, then smoke.

    The held `data/kernel.db` is gitignored, so a remote runner has no store
    until `backfill_topics.py` rebuilds it from `data/topics/**`. When a store
    is present (this host), the seed is skipped rather than duplicating rows.
    """
    t0 = time.time()
    seed_note = ""
    if not (Path(env["PIE_DATA_ROOT"]) / "kernel.db").exists():
        seed = _run("kernel store seed", [PY, "scripts/kernel/backfill_topics.py"], env)
        if seed["rc"] != 0:
            return {**seed, "name": "kernel smoke",
                    "duration_s": round(time.time() - t0, 1),
                    "summary": "seed failed: " + seed["summary"]}
        seed_note = "seeded kernel.db from tracked topic exports; "
    smoke = _run("kernel smoke", [PY, "scripts/kernel/smoke_kernel.py"], env)
    smoke["summary"] = seed_note + smoke["summary"]
    smoke["duration_s"] = round(time.time() - t0, 1)
    return smoke


def run_all() -> dict:
    env = dict(os.environ, PIE_DATA_ROOT=str(ROOT / "data"),
               PYTHONPATH=str(ROOT / "codebase"))
    steps = []
    steps.append(_run("secret scan (OPS-03)",
                      [PY, "scripts/ops/secret_scan.py"], env))
    steps.append(_run("containment guard (H45)",
                      [PY, "scripts/ops/commit_guard.py", "--tracked",
                       "--baseline", "scripts/ops/commit_guard_baseline.json"], env))
    rc, detail = _path_check()
    steps.append({"name": "path check (OPS-06)", "cmd": "python inline scan",
                  "rc": rc, "status": "pass" if rc == 0 else "fail",
                  "duration_s": 0.0, "summary": _summary(detail)})
    steps.append(_run("freeze check (STR-01)",
                      [PY, "scripts/ops/check_freeze.py"], env))
    steps.append(_run("db copy guard (H40 A7)",
                      [PY, "scripts/ops/check_db_copy.py", "--check"], env))
    steps.append(_run("durability self-test (H40 A2/A3/A4)",
                      [PY, "-m", "pytest", "-q", "tests/test_h40_durability.py"], env))
    steps.append(_run("doc parity gate (F-05)",
                      [PY, "scripts/dev/doc_parity_gate.py", "--check"], env))
    steps.append(_run("capability graph parity (F-04)",
                      [PY, "scripts/kernel/capability_graph.py", "--check"], env))
    steps.append(_run("CCI report + licence validation (H49 J2/J8)",
                      [PY, "scripts/sim/earth/h44_capability_index.py", "--check"], env))
    steps.append(_run("CCI v1.1 method + byte check (H53)",
                      [PY, "scripts/sim/earth/h53_capability_v11.py", "--check"], env))
    steps.append(_run("fast tier (core sim guard suite)",
                      [PY, "-m", "pytest", "-q", *FAST_TESTS], env))
    steps.append(_kernel_step(env))
    skipped = [{"name": "fireflow (jest + bun)",
                "reason": "external repo not on this host; the CI job runs the same two "
                          "commands when vars.FIREFLOW_CI=true"}]
    failed = [s["name"] for s in steps if s["status"] != "pass"]
    return {"schema": "ci_local/1",
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "commit": _commit(), "host": os.uname().nodename,
            "overall": "fail" if failed else "pass",
            "failed": failed, "steps": steps, "skipped": skipped}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    record = run_all()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1) + "\n")
    if a.json:
        print(json.dumps(record, indent=1))
    else:
        for s in record["steps"]:
            print(f"{s['status']:>4}  {s['name']}  ({s['duration_s']}s)")
        for s in record["skipped"]:
            print(f"skip  {s['name']}  — {s['reason']}")
        print(f"overall={record['overall']}  -> {out}")
    return 0 if record["overall"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
