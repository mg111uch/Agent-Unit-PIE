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
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OPS_DIR = Path(__file__).resolve().parent
if str(OPS_DIR) not in sys.path:
    sys.path.insert(0, str(OPS_DIR))
import test_gate  # noqa: E402
import test_ledger  # noqa: E402

OUT = ROOT / "system_devpt_reports" / "sim_twn" / "ci_local_run.json"
# Raw pytest output of the last fast/full run (incl. --durations lines);
# consumed by pie.test_profile for per-file suite-cost ranking.
DURATIONS_OUT = ROOT / "system_devpt_reports" / "sim_twn" / "ci_durations.txt"
PY = sys.executable
sys.path.insert(0, str(ROOT / "codebase"))

FAST_TESTS = [
    "tests/test_h21_foundation.py",     "tests/test_h17_integrity.py", "tests/test_bottleneck.py",
    "tests/test_human_core.py", "tests/test_h19_accounts.py",
    "tests/test_h18_sourcing.py", "tests/test_frozen_files.py",
    "tests/test_integration_contract.py", "tests/test_h55_rules_registry.py",
    "tests/test_h55_closures.py",
    "tests/test_h56_outbox_pilot.py", "tests/test_h56_outreach_approvals.py",
    "tests/test_h56_tiers_datause_claims.py",     "tests/test_h57_stamps.py", "tests/test_h58_units.py",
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
    counts = []
    for pat, label in ((r"(\d+) passed", "passed"), (r"(\d+) failed", "failed"),
                       (r"(\d+) skipped", "skipped"),
                       (r"(\d+) errors?", "errors")):
        m = re.search(pat, text)
        if m:
            counts.append(f"{m.group(1)} {label}")
    if counts:
        head = "; ".join(counts) + "; "
        return head + joined[-(600 - len(head)):]
    return joined[-600:]


def _run(name: str, cmd: list[str], env: dict, raw_out=None) -> dict:
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                           env=env, timeout=1800)
        rc, text = p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        rc, text = 124, "timeout after 1800s"
    except (OSError, subprocess.SubprocessError) as e:
        rc, text = 127, f"{type(e).__name__}: {e}"
    if raw_out is not None:
        try:
            raw_out = Path(raw_out)
            raw_out.parent.mkdir(parents=True, exist_ok=True)
            raw_out.write_text(text, encoding="utf-8")
        except OSError:
            pass
    return {"name": name, "cmd": " ".join(str(c) for c in cmd[:4]), "rc": rc,
            "status": "pass" if rc == 0 else "fail",
            "duration_s": round(time.time() - t0, 1), "summary": _summary(text)}


CCI_INPUTS = ("scripts/sim/earth", "data/reports/capability_index.json",
              "data/reports/capability_vintage.json")
FAST_INPUTS = tuple(FAST_TESTS) + ("codebase/**/*.py", "pytest.ini")
# H68 follow-up (CI speed): the full not-slow suite is fingerprint-cached
# like the fast tier (was an uncached _run re-executing ~200s every time).
FULL_INPUTS = ("tests/**/*.py", "codebase/**/*.py", "pytest.ini",
               "scripts/ops/ci_local.py")
DELTA_INPUTS = tuple(dict.fromkeys(FULL_INPUTS + ("scripts/**/*.py",)))


def _xdist_args() -> list:
    """pytest-xdist parallelism when installed (PIE_CI_XDIST=0 disables)."""
    if os.environ.get("PIE_CI_XDIST", "1") == "0":
        return []
    if importlib.util.find_spec("xdist") is None:
        return []
    return ["-n", "4", "--dist", "loadfile"]


def _affected_tests(changed, root: Path = ROOT) -> list:
    """Map changed paths to test files by content tokens (stem/basename/
    path parts). Over-inclusive by design; changed test files map to
    themselves. Used by the delta tier."""
    changed = [Path(c) for c in (changed or [])]
    if not changed:
        return []
    tokens = set()
    hits = set()
    _generic = {"paths", "backup", "data", "index", "main", "core", "store",
                "utils", "__init__", "ext", "gates", "popula_dyn", "simulators"}
    for p in changed:
        if p.stem not in _generic and len(p.stem) >= 4:
            tokens.add(p.stem)
        if p.name not in _generic:
            tokens.add(p.name)
        # Dotted tail (e.g. ext.gates.g5_backcast) matches import lines.
        if len(p.parts) >= 2:
            tokens.add(".".join(p.parts[-2:]).removesuffix(".py"))
        if len(p.parts) >= 3:
            tokens.add(".".join(p.parts[-3:-1]))
            tokens.add("/".join(p.parts[-3:-1]))
        if p.parts and p.parts[0] == "tests" and (root / p).is_file():
            hits.add(str(p))
    for tf in sorted((root / "tests").glob("test_*.py")):
        text = tf.read_text(encoding="utf-8", errors="ignore")
        if any(tok and tok in text for tok in tokens):
            hits.add(str(tf.relative_to(root)))
    return sorted(hits)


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


def _step_fingerprint(inputs, root: Path = ROOT, extra_key: str = "") -> str:
    fp = _fingerprint(_input_paths(inputs, root), root)
    if extra_key:
        fp = hashlib.sha256(f"{fp}|{extra_key}".encode()).hexdigest()[:32]
    return fp


def _step(name, cmd, env, inputs=None, prev=None, prev_at=None, root: Path = ROOT, durations_out=None,
          extra_key: str = "") -> dict:
    """Run a step, or reuse a previous pass when its input fingerprint is unchanged (H60 Imp 3)."""
    fp = _step_fingerprint(inputs, root, extra_key) if inputs else None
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
    # Conditional call keeps 3-arg _run fakes (tests) compatible.
    r = _run(name, cmd, env, durations_out) if durations_out is not None else _run(name, cmd, env)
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
                         ("fast tier (core sim guard suite)", FAST_INPUTS),
                         ("full not-slow suite", FULL_INPUTS)):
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


def _fireflow_step(env: dict) -> dict | None:
    """H66: FireFlow jest+bun when the single resolver finds the repo.

    Returns a step dict (pass/fail by rc with suite counts), or None when
    the repo is unresolved (caller records an explicit skip + reason).
    """
    import shutil
    from paths import fireflow
    root = fireflow()
    if root is None:
        return None
    backend = root / "backend"
    npm, bun = shutil.which("npm"), shutil.which("bun")
    if not npm or not bun:
        return {"name": "fireflow (jest + bun)", "cmd": "npm test + bun test tests/",
                "rc": 127, "status": "fail", "duration_s": 0.0,
                "summary": f"repo resolved at {root} but runtime missing "
                           f"(npm={npm} bun={bun})"}
    t0 = time.time()
    try:
        jest = subprocess.run([npm, "test"], cwd=str(backend), capture_output=True,
                              text=True, env=env, timeout=600)
        bunt = subprocess.run([bun, "test", "tests/"], cwd=str(backend),
                              capture_output=True, text=True, env=env, timeout=600)
    except (subprocess.TimeoutExpired, OSError) as e:
        return {"name": "fireflow (jest + bun)", "cmd": "npm test + bun test tests/",
                "rc": 124, "status": "fail",
                "duration_s": round(time.time() - t0, 1),
                "summary": f"{type(e).__name__}: {e}"}
    jtext, btext = (jest.stdout or "") + (jest.stderr or ""), \
        (bunt.stdout or "") + (bunt.stderr or "")
    jm = re.search(r"Tests:\s+(\d+) passed", jtext)
    js = re.search(r"Test Suites:\s+(\d+) passed", jtext)
    bm = re.search(r"(\d+) pass\b", btext)
    summary = (f"jest {jm.group(1) if jm else '?'} passed/"
               f"{js.group(1) if js else '?'} suites; "
               f"bun {bm.group(1) if bm else '?'} pass; "
               + _summary(jtext + "\n" + btext))
    rc = 0 if jest.returncode == 0 and bunt.returncode == 0 else 1
    return {"name": "fireflow (jest + bun)",
            "cmd": "npm test + bun test tests/ (backend)", "rc": rc,
            "status": "pass" if rc == 0 else "fail",
            "duration_s": round(time.time() - t0, 1), "summary": summary}


def run_all(tier: str = "fast", changed=(), record: bool = False,
            ledger_path=None) -> dict:
    """tier: smoke (guards only, seconds) | delta (smoke + affected tests for
    --changed paths + as-built check; the default per-handout gate) | fast
    (smoke+CCI+fast tier, historical default) | full (fast + full not-slow
    suite, fingerprint-cached). Imp 1 (H60); delta/xdist/cache (CI-speed).
    record=True persists per-test/JUnit and per-CI-step history to test_ledger."""
    env = dict(os.environ, PIE_DATA_ROOT=str(ROOT / "data"),
               PYTHONPATH=str(ROOT / "codebase"))
    prev, prev_at = _prev_steps()
    junit_dir = Path(tempfile.mkdtemp(prefix="pie_ci_junit_")) if record else None
    junit_jobs = []  # (path, tier_label, fingerprint)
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
    # -o addopts= : pytest.ini already sets -q; a second -q (from cmdline)
    # suppresses the "N passed" summary line the Brief parses (H65).
    steps.append(_run("durability self-test (H40 A2/A3/A4)",
                      [PY, "-m", "pytest", "-q", "-o", "addopts=",
                       "tests/test_h40_durability.py"], env))
    steps.append(_run("doc parity gate (F-05)",
                      [PY, "scripts/dev/doc_parity_gate.py", "--check",
                       "--min-pass", "10"], env))
    steps.append(_run("archived replay parity (D_006)",
                      [PY, "scripts/dev/replay_parity_check.py"], env))
    steps.append(_run("graph projection drift (ARCH-D07)",
                      [PY, "scripts/dev/graph_projection_check.py",
                       "--graph", "data/workflows/council_cycle.json"], env))
    steps.append(_run("ledger parity PLAN_STATE/kernel (ARCH-D01)",
                      [PY, "scripts/dev/ledger_parity_check.py", "--strict"], env))
    steps.append(_run("capability graph parity (F-04)",
                      [PY, "scripts/kernel/capability_graph.py", "--check"], env))
    steps.append(_run("deliverable existence audit (H85)",
                      [PY, "scripts/dev/check_deliverables.py", "--check"], env))
    steps.append(_run("privacy data-map guard (H86)",
                      [PY, "scripts/dev/check_privacy_map.py", "--check"], env))
    if tier in ("fast", "full"):
        steps.append(_step("CCI report + licence validation (H49 J2/J8)",
                           [PY, "scripts/sim/earth/h44_capability_index.py", "--check"], env,
                           CCI_INPUTS, prev, prev_at))
        steps.append(_step("CCI v1.1 method + byte check (H53)",
                           [PY, "scripts/sim/earth/h53_capability_v11.py", "--check"], env,
                           CCI_INPUTS, prev, prev_at))
    steps.append(_run("rules registry + import contracts (H55)",
                      [PY, "scripts/dev/rules_registry.py", "--check"], env))
    steps.append(_run("expectation pins (H74)",
                      [PY, "scripts/dev/expectation_pins.py", "--check"], env))
    if tier in ("fast", "full"):
        fast_cmd = [PY, "-m", "pytest", "-q", "-o", "addopts=",
                    *_xdist_args(), "-m", "not slow", "--durations=0",
                    *FAST_TESTS]
        fast_junit = None
        if record:
            fast_junit = junit_dir / "fast.xml"
            fast_cmd += ["--junitxml", str(fast_junit)]
        fast_step = _step("fast tier (core sim guard suite)", fast_cmd, env,
                          FAST_INPUTS, prev, prev_at, ROOT, DURATIONS_OUT)
        steps.append(fast_step)
        if fast_junit is not None and fast_junit.exists():
            junit_jobs.append((fast_junit, "fast", fast_step.get("fingerprint")))
    if tier == "full":
        full_cmd = [PY, "-m", "pytest", "-q", "-o", "addopts=",
                    *_xdist_args(), "-m", "not slow", "--durations=0"]
        full_junit = None
        if record:
            full_junit = junit_dir / "full.xml"
            full_cmd += ["--junitxml", str(full_junit)]
        full_step = _step("full not-slow suite", full_cmd, env,
                          FULL_INPUTS, prev, prev_at, ROOT, DURATIONS_OUT)
        steps.append(full_step)
        if full_junit is not None and full_junit.exists():
            junit_jobs.append((full_junit, "full", full_step.get("fingerprint")))
    if tier == "delta":
        steps.append(_run("architecture as-built check",
                          [PY, "scripts/dev/architecture_asbuilt.py",
                           "--check"], env))
        affected = _affected_tests(changed)
        if affected:
            extra = (test_gate.changed_fingerprint(changed, ROOT)
                     + "|" + "|".join(affected))
            test_fp = _step_fingerprint(DELTA_INPUTS, ROOT, extra)
            run_list, gate_skipped = affected, []
            if record and not os.environ.get("PIE_CI_NO_CACHE"):
                plan = test_gate.plan_tests(
                    affected, test_ledger.load(ledger_path or test_ledger.LEDGER),
                    run_fingerprint=lambda c: test_gate.dependency_fingerprint(
                        c, root=ROOT),
                    max_age_days=float(os.environ.get("PIE_CI_TEST_MAX_AGE_D", "7")))
                run_list, gate_skipped = plan["run"], plan["skipped"]
            if not run_list:
                steps.append({
                    "name": "delta affected tests", "cmd": "pytest (gated)",
                    "rc": 0, "status": "pass", "duration_s": 0.0,
                    "summary": (f"test_gate skipped {len(gate_skipped)} fresh-green "
                                f"affected file(s); fingerprint {test_fp}"),
                    "fingerprint": test_fp, "skipped_tests": gate_skipped})
            else:
                delta_cmd = [PY, "-m", "pytest", "-q", "-o", "addopts=",
                             *_xdist_args(), *run_list]
                delta_junit = None
                if record:
                    delta_junit = junit_dir / "delta.xml"
                    delta_cmd += ["--junitxml", str(delta_junit)]
                step_extra = extra + "|run=" + "|".join(run_list)
                delta_step = _step("delta affected tests", delta_cmd, env,
                                   DELTA_INPUTS, prev, prev_at, ROOT, None,
                                   step_extra)
                if gate_skipped:
                    delta_step["skipped_tests"] = gate_skipped
                steps.append(delta_step)
                if delta_junit is not None and delta_junit.exists():
                    junit_jobs.append((delta_junit, "delta", test_fp))
        else:
            steps.append({"name": "delta affected tests",
                          "cmd": "pytest (affected)", "rc": 0,
                          "status": "pass", "duration_s": 0.0,
                          "summary": f"no affected tests matched changed="
                                     f"{[str(c) for c in changed]}"})
    ff_step = None
    if tier in ("fast", "full", "delta"):
        ff_step = _fireflow_step(env)
        if ff_step is not None:
            steps.append(ff_step)
    steps.append(_kernel_step(env))
    if ff_step is not None:
        skipped = []
    else:
        from paths import fireflow_status
        skipped = [{"name": "fireflow (jest + bun)",
                    "reason": f"FireFlow unresolved: "
                              f"{fireflow_status()['reason']} (tier={tier}; "
                              "runs in fast/full/delta when the resolver finds FireFlow)"}]
    failed = [s["name"] for s in steps if s["status"] != "pass"]
    overall = "fail" if failed else "pass"
    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    commit = _commit()
    if record:
        ledger = test_ledger.load(ledger_path or test_ledger.LEDGER)
        for jp, tier_label, fp in junit_jobs:
            try:
                results = test_ledger.parse_junit(jp)
            except Exception:
                continue
            test_ledger.record_results(
                ledger, results, run_at=generated_at, tier=tier_label,
                commit=commit,
                input_fingerprint=lambda nodeid: test_gate.dependency_fingerprint(
                    nodeid, root=ROOT))
        test_ledger.record_ci(ledger, steps, tier=tier, run_at=generated_at,
                              commit=commit, overall=overall)
        test_ledger.save(ledger, ledger_path or test_ledger.LEDGER)
        if junit_dir is not None:
            shutil.rmtree(junit_dir, ignore_errors=True)
    return {"schema": "ci_local/1", "tier": tier,
            "generated_at": generated_at,
            "commit": commit, "host": os.uname().nodename,
            "overall": overall,
            "failed": failed, "steps": steps, "skipped": skipped}


def _out_path(tier: str, explicit: str | None) -> Path:
    """Per-tier record path (CI-speed): non-full tiers must not clobber the
    full-tier record the State Brief reads; explicit --out always wins."""
    if explicit:
        return Path(explicit)
    return OUT if tier == "full" else OUT.with_name(f"ci_local_run.{tier}.json")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-cache", action="store_true",
                    help="ignore cached step fingerprints (Imp 3)")
    ap.add_argument("--check-fresh", action="store_true",
                    help="report whether the last CI record may be reused as baseline (Imp 2)")
    ap.add_argument("--max-age-hours", type=float,
                    default=float(os.environ.get("PIE_CI_BASELINE_MAX_AGE_H", "24")))
    ap.add_argument("--tier", choices=("smoke", "fast", "full", "delta"),
                    default="fast",
                    help="smoke=guards only | delta=smoke+affected+as-built (default per-handout gate) | fast=historical default | full=+not-slow suite cached (Imp 1)")
    ap.add_argument("--changed", nargs="*", default=[],
                    help="changed paths for --tier delta affected-test mapping")
    ap.add_argument("--no-record", action="store_true",
                    help="do not update test_ledger.json (per-test/CI history)")
    ap.add_argument("--ledger", default=str(test_ledger.LEDGER),
                    help="test ledger JSON path")
    a = ap.parse_args(argv)
    if a.no_cache:
        os.environ["PIE_CI_NO_CACHE"] = "1"
    if a.check_fresh:
        fresh = check_fresh(a.max_age_hours, out=_out_path(a.tier, a.out))
        print(json.dumps(fresh, indent=1) if a.json else
              f"reusable={fresh['reusable_as_baseline']} age_h={fresh.get('age_hours')} "
              f"recorded_overall={fresh.get('recorded_overall')} reasons={fresh.get('reasons') or 'none'}")
        return 0 if fresh["reusable_as_baseline"] else 1
    record = run_all(a.tier, changed=a.changed, record=not a.no_record,
                     ledger_path=Path(a.ledger))
    out = _out_path(a.tier, a.out)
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
