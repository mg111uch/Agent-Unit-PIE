#!/usr/bin/env python3
"""Compact initialize readiness packet: doctor + imports + handout/rules + CI."""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _run(args):
    return subprocess.run([sys.executable, *args], cwd=ROOT,
                          capture_output=True, text=True)


def _doctor():
    r = _run(["scripts/kernel/topic_ops.py", "doctor", "--json"])
    try:
        return json.loads(r.stdout)
    except Exception:
        return {}


def _handout():
    r = _run(["scripts/dev/handout_sm.py", "validate"])
    try:
        d = json.loads(r.stdout)
    except Exception:
        return {"valid": False, "nodes": 0, "errors": ["unparseable"]}
    return {"valid": bool(d.get("valid")), "nodes": d.get("nodes", 0),
            "errors": d.get("errors", [])}


def _rules():
    r = _run(["scripts/dev/rules_registry.py", "--check", "--no-imports"])
    lines = [ln for ln in (r.stdout + r.stderr).splitlines() if ln.strip()]
    return {"rc": r.returncode, "last": (lines[-1][:160] if lines else "")}


def _ci_by_tier():
    out = {}
    for tier, suffix in (("full", ""), ("fast", ".fast"), ("delta", ".delta")):
        p = ROOT / f"system_devpt_reports/sim_twn/ci_local_run{suffix}.json"
        if p.exists():
            try:
                d = json.loads(p.read_text())
                out[tier] = {"at": d.get("generated_at"),
                             "overall": d.get("overall"),
                             "failed": d.get("failed")}
            except Exception:
                pass
    return out


def _iteration():
    p = ROOT / "system_devpt_reports/04_iteration_log.md"
    if not p.exists():
        return None
    hits = re.findall(r"^## Iteration (\d+)", p.read_text(errors="ignore"), re.M)
    return int(hits[-1]) if hits else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--record", action="store_true",
                    help="record completion as generic_memory initialize_event")
    args = ap.parse_args()

    doctor = _doctor()
    pruned = None
    if (doctor.get("log_rows") or 0) > 200:
        before = doctor["log_rows"]
        _run(["scripts/kernel/prune_kernel_logs.py", "--keep", "200"])
        doctor = _doctor()
        pruned = f"{before}->{doctor.get('log_rows')}"
    actionable = doctor.get("actionable_issues", [])
    deferred = doctor.get("deferred_issues", [])
    imports = {}
    for name in ("mcp", "pint", "hypothesis", "importlinter"):
        try:
            imports[name] = importlib.util.find_spec(name) is not None
        except Exception:
            imports[name] = False
    handout = _handout()
    rules = _rules()
    iteration = _iteration()
    ok = (bool(imports) and all(imports.values()) and bool(handout.get("valid"))
          and rules["rc"] == 0 and not actionable)
    payload = {
        "ok": ok,
        "imports": imports,
        "handout": handout,
        "rules": rules,
        "doctor": {"log_rows": doctor.get("log_rows"),
                   "actionable": len(actionable), "deferred": len(deferred)},
        "due_jobs": doctor.get("due_jobs") or [],
        "iteration": iteration,
        "ci_by_tier": _ci_by_tier(),
    }
    if pruned is not None:
        payload["pruned"] = pruned
    if args.record:
        try:
            sys.path.insert(0, str(ROOT / "codebase"))
            from kernel.persistence.db import kernel_db
            kernel_db.save_generic_memory(
                memory_id=f"initialize_event:{int(time.time())}",
                memory_type="initialize_event",
                data={"ts": time.time(), "ok": ok,
                      "actionable": len(actionable),
                      "deferred": len(deferred), "iteration": iteration})
        except Exception:
            pass
    print(json.dumps(payload, separators=(",", ":")))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
