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
import hashlib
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
    "tests/test_integration_contract.py", "tests/test_h55_rules_registry.py",
    "tests/test_h55_closures.py",
    "tests/test_h56_outbox_pilot.py", "tests/test_h56_outreach_approvals.py",
    "tests/test_h56_tiers_datause_claims.py", "tests/test_h56_mutations.py",
    "tests/test_h57_stamps.py", "tests/test_h58_units.py",
    "tests/test_h59_orchestrator.py", "tests/test_graph_editor.py",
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


CCI_INPUTS = ("scripts/sim/earth", "data/reports/capability_index.json",
              "data/reports/capability_vintage.json")
FAST_INPUTS = tuple(FAST_TESTS) + ("codebase/**/*.py", "pytest.ini")


def _input_paths(specs, root: Path = ROOT) -> list:
    out = []
    for s in specs or ():
        p = root / s
        if p.is_dir():
            out += [x for x in p.rglob("*") if x.is_file() and "__pycache__" not in x.parts]
        elif any(ch in s for ch in "*?["):
            out += [x for x in root.glob(s) if x.is_file()]
        elif p.is_file():
            out.append(p)
    return sorted(set(out))


def _fingerprint(paths, root: Path = ROOT) -> str:
    h = hashlib.sha256()
    for p in paths:
        h.update(p.relative_to(root).as_posix().encode())
        h.update(str(p.stat().st_size).encode())
        with p.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
    return h.hexdigest()[:32]


def _prev_steps():
    try:
        rec = json.loads(OUT.read_text())
    except (OSError, ValueError):
        return {}, None
    return {s["name"]: s for s in rec.get("steps") or []}, rec.get("generated_at")


def _step(name, cmd, env, inputs=None, prev=None, prev_at=None, root: Path = ROOT) -> dict:
    """Run a step, or reuse a previous pass when its input fingerprint is unchanged (H60 Imp 3)."""
    fp = _fingerprint(_input_paths(inputs, root), root) if inputs else None
    if fp and prev and not os.environ.get("PIE_CI_NO_CACHE"):
        old = prev.get(name) or {}
        try:
            age = (datetime.now(timezone.utc)
                   - datetime.fromisoformat(str(prev_at).replace("Z", "+00:00"))
                   ).total_seconds() / 86400
        except ValueError:
            age = 999.0
        max_age = float(os.environ.get("PIE_CI_CACHE_MAX_AGE_D", "7"))
        if old.get("status") == "pass" and old.get("fingerprint") == fp and age <= max_age:
            return {"name": name, "cmd": " ".join(str(c) for c in cmd[:4]), "rc": 0,
                    "status": "pass", "duration_s": 0.0,
                    "summary": f"cached fingerprint {fp} (record {prev_at})",
                    "fingerprint": fp, "cached": True}
    r = _run(name, cmd, env)
    r["fingerprint"] = fp
    return r


def check_fresh(max_age_h: float = 24.0, root: Path = ROOT, out=None) -> dict:
    """Imp 2: may the last CI record be reused as a handout baseline?

    Reusable means: record age <= max_age_h AND current fingerprints of every
    cacheable step match the recorded ones (inputs unchanged since that run).
    Recorded failures do not by themselves block reuse — a red baseline is
    still a baseline measurement; the caller records it honestly.
    """
    out = Path(out or OUT)
    try:
        rec = json.loads(out.read_text())
    except (OSError, ValueError):
        return {"reusable_as_baseline": False, "reasons": ["no CI record at " + str(out)]}
    try:
        age_h = (datetime.now(timezone.utc) - datetime.fromisoformat(
            str(rec.get("generated_at", "")).replace("Z", "+00:00"))).total_seconds() / 3600
    except ValueError:
        age_h = 9999.0
    prev = {s["name"]: s for s in rec.get("steps") or []}
    details, reasons = {}, []
    for name, inputs in (("CCI report + licence validation (H49 J2/J8)", CCI_INPUTS),
                         ("CCI v1.1 method + byte check (H53)", CCI_INPUTS),
                         ("fast tier (core sim guard suite)", FAST_INPUTS)):
        fp = _fingerprint(_input_paths(inputs, root), root)
        exp = prev.get(name) or {}
        match = exp.get("fingerprint") == fp
        details[name] = {"fingerprint_match": match,
                         "recorded_status": exp.get("status"),
                         "recorded_fingerprint": exp.get("fingerprint"),
                         "current_fingerprint": fp}
        if not exp.get("fingerprint"):
            reasons.append(f"{name}: record predates fingerprints (rerun CI once)")
        elif not match:
            reasons.append(f"{name}: inputs changed since record")
    if age_h > max_age_h:
        reasons.append(f"record age {age_h:.1f}h > {max_age_h}h")
    return {"reusable_as_baseline": not reasons, "reasons": reasons,
            "age_hours": round(age_h, 2), "max_age_hours": max_age_h,
            "generated_at": rec.get("generated_at"),
            "recorded_overall": rec.get("overall"),
            "recorded_failed": rec.get("failed") or [], "steps": details}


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


def run_all(tier: str = "fast") -> dict:
    """tier: smoke (guards only, seconds) | fast (smoke+CCI+fast tier, default,
    historical behaviour) | full (fast + full not-slow suite). Imp 1 (H60)."""
    env = dict(os.environ, PIE_DATA_ROOT=str(ROOT / "data"),
               PYTHONPATH=str(ROOT / "codebase"))
    prev, prev_at = _prev_steps()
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
    steps.append(_run("store coverage guard (H60)",
                      [PY, "scripts/ops/store_coverage.py", "--check"], env))
    steps.append(_run("durability self-test (H40 A2/A3/A4)",
                      [PY, "-m", "pytest", "-q", "tests/test_h40_durability.py"], env))
    steps.append(_run("doc parity gate (F-05)",
                      [PY, "scripts/dev/doc_parity_gate.py", "--check"], env))
    steps.append(_run("capability graph parity (F-04)",
                      [PY, "scripts/kernel/capability_graph.py", "--check"], env))
    if tier in ("fast", "full"):
        steps.append(_step("CCI report + licence validation (H49 J2/J8)",
                           [PY, "scripts/sim/earth/h44_capability_index.py", "--check"], env,
                           CCI_INPUTS, prev, prev_at))
        steps.append(_step("CCI v1.1 method + byte check (H53)",
                           [PY, "scripts/sim/earth/h53_capability_v11.py", "--check"], env,
                           CCI_INPUTS, prev, prev_at))
    steps.append(_run("rules registry + import contracts (H55)",
                      [PY, "scripts/dev/rules_registry.py", "--check"], env))
    if tier in ("fast", "full"):
        steps.append(_step("fast tier (core sim guard suite)",
                           [PY, "-m", "pytest", "-q", *FAST_TESTS], env,
                           FAST_INPUTS, prev, prev_at))
    if tier == "full":
        steps.append(_run("full not-slow suite",
                          [PY, "-m", "pytest", "-q", "-m", "not slow"], env))
    steps.append(_kernel_step(env))
    skipped = [{"name": "fireflow (jest + bun)",
                "reason": "external repo not on this host; the CI job runs the same two "
                          "commands when vars.FIREFLOW_CI=true"}]
    failed = [s["name"] for s in steps if s["status"] != "pass"]
    return {"schema": "ci_local/1", "tier": tier,
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "commit": _commit(), "host": os.uname().nodename,
            "overall": "fail" if failed else "pass",
            "failed": failed, "steps": steps, "skipped": skipped}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--no-cache", action="store_true",
                    help="ignore cached step fingerprints (Imp 3)")
    ap.add_argument("--check-fresh", action="store_true",
                    help="report whether the last CI record may be reused as baseline (Imp 2)")
    ap.add_argument("--max-age-hours", type=float,
                    default=float(os.environ.get("PIE_CI_BASELINE_MAX_AGE_H", "24")))
    ap.add_argument("--tier", choices=("smoke", "fast", "full"), default="fast",
                    help="smoke=guards only | fast=historical default | full=+not-slow suite (Imp 1)")
    a = ap.parse_args(argv)
    if a.no_cache:
        os.environ["PIE_CI_NO_CACHE"] = "1"
    if a.check_fresh:
        fresh = check_fresh(a.max_age_hours, out=Path(a.out))
        print(json.dumps(fresh, indent=1) if a.json else
              f"reusable={fresh['reusable_as_baseline']} age_h={fresh.get('age_hours')} "
              f"recorded_overall={fresh.get('recorded_overall')} reasons={fresh.get('reasons') or 'none'}")
        return 0 if fresh["reusable_as_baseline"] else 1
    record = run_all(a.tier)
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
