#!/usr/bin/env python3
"""H59 orchestrator CLI: submit/list/status/logs/cancel/resume/purge/explain.

    conda run -n myenv python scripts/ops/orchestrator.py submit --type benchmark
    conda run -n myenv python scripts/ops/orchestrator.py worker --once
    conda run -n myenv python scripts/ops/orchestrator.py worker --loop

Worker execs sys.executable directly (never `conda run`).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))

from modules.orchestrator import jobs as orch_jobs  # noqa: E402
from modules.orchestrator import store, worker  # noqa: E402


def _params(pairs):
    out = {}
    for kv in pairs or []:
        k, _, v = kv.partition("=")
        out[k] = v
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", default=None, help="queue DB path (default data/orchestrator.db)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("submit")
    s.add_argument("--type", dest="job_type", default="")
    s.add_argument("--entrypoint", default="")
    s.add_argument("--arg", action="append", default=[])
    s.add_argument("--set", action="append", default=[], help="type param k=v (repeatable)")
    s.add_argument("--seed", default="")
    s.add_argument("--resource-class", default="light")
    s.add_argument("--timeout", type=int, default=600)
    s.add_argument("--force", action="store_true")
    s.add_argument("--depends-on", action="append", default=[])
    s.add_argument("--checkpoint", default="")
    s.add_argument("--git-hash", default="")
    for name in ("list", "purge"):
        p = sub.add_parser(name)
        if name == "list":
            p.add_argument("--state", default="")
    for name in ("status", "logs", "cancel", "resume", "explain"):
        p = sub.add_parser(name)
        p.add_argument("job_id")
    w = sub.add_parser("worker")
    w.add_argument("--once", action="store_true")
    w.add_argument("--loop", action="store_true")
    w.add_argument("--idle-limit", type=float, default=10.0)
    w.add_argument("--dry-run", action="store_true")
    sub.add_parser("accounting")
    a = ap.parse_args(argv)
    db = a.db

    if a.cmd == "submit":
        try:
            if a.job_type:
                spec = orch_jobs.build_spec(a.job_type, _params(a.set),
                                            seed=a.seed, depends_on=a.depends_on,
                                            checkpoint_path=a.checkpoint)
            elif a.entrypoint:
                spec = orch_jobs.build_raw_spec(
                    a.entrypoint, a.arg, seed=a.seed,
                    resource_class=a.resource_class, timeout_s=a.timeout,
                    depends_on=a.depends_on, checkpoint_path=a.checkpoint)
            else:
                ap.error("submit needs --type or --entrypoint")
        except orch_jobs.GuardError as e:
            print(f"guard: {e}")
            return 2
        if a.git_hash:
            spec["git_hash"] = a.git_hash
        if a.force:
            spec["force"] = True
        if a.job_type and a.timeout != 600:
            spec["timeout_s"] = a.timeout
        print(json.dumps(store.submit(spec, db), indent=1))
        return 0
    if a.cmd == "list":
        rows = store.list_jobs(a.state or None, db)
        print("\n".join(f"{r['id']} {r['state']:<10} {r['type']:<16} {r['created_at']}"
                        for r in rows) or "(empty)")
        return 0
    if a.cmd == "status":
        job = store.get(a.job_id, db)
        print(json.dumps(job, indent=1, default=str) if job else "no such job")
        return 0 if job else 1
    if a.cmd == "logs":
        job = store.get(a.job_id, db)
        if not job:
            print("no such job"); return 1
        log = Path(worker.LOGS_DIR / f"{a.job_id}.log")
        print(log.read_text(errors="ignore")[-4000:] if log.exists() else "(no log yet)")
        return 0
    if a.cmd == "cancel":
        print(json.dumps(store.cancel(a.job_id, db)))
        return 0
    if a.cmd == "resume":
        ok = store.requeue(a.job_id, db, note="resumed via CLI")
        print("requeued" if ok else "not resumable (state not stale/failed)")
        return 0 if ok else 1
    if a.cmd == "purge":
        print(f"purged {store.purge(db)} terminal jobs")
        return 0
    if a.cmd == "explain":
        print(json.dumps(store.explain(a.job_id, db), indent=1, default=str))
        return 0
    if a.cmd == "accounting":
        print(json.dumps(store.accounting(db), indent=1, default=str))
        return 0
    if a.cmd == "worker":
        if a.loop:
            return worker.run_loop(db, idle_limit_s=a.idle_limit)
        result = worker.run_once(db, dry_run=a.dry_run)
        print(json.dumps(result, default=str) if result else "no runnable job")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
