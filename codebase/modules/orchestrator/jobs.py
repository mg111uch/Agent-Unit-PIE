"""Initial job types (wrappers only) + entrypoint safety guard (H59).

Types are fixed argv templates — user parameters cannot inject arbitrary
commands. Raw entrypoints are restricted to research-script roots; revenue/
outreach/money entrypoints are structurally unreachable here (T9 guard).
argv[0] "@PY@" resolves to sys.executable in the worker (direct interpreter,
never `conda run` — recon Q3).
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[3]

RESOURCE_CLASSES = {
    "light": {"cores": 1, "memory_mb": 512, "heavy": False},
    "standard": {"cores": 2, "memory_mb": 1024, "heavy": False},
    "heavy": {"cores": 3, "memory_mb": 2048, "heavy": True},
}

ALLOWED_ENTRYPOINT_ROOTS = (
    "scripts/sim/", "scripts/dev/", "scripts/kernel/",
    "codebase/modules/simulators/popula_dyn/ext/",
    "codebase/modules/orchestrator/examples/",
)
FORBIDDEN_TOKENS = ("outreach", "revenue_job", "payment", "send_outreach",
                    "money", "provider")


class GuardError(ValueError):
    pass


def _p(*parts) -> str:
    return str(ROOT.joinpath(*parts))


JOB_TYPES: Dict[str, dict] = {
    "rehearsal": {
        "description": "H54 cross-process rehearsal (slow test, scratch-internal)",
        "argv": ["@PY@", "-m", "pytest", "-q",
                 "tests/test_h54_rehearsal_boundary.py::test_cross_process_rehearsal_passes_on_scratch"],
        "resource_class": "standard", "timeout_s": 600, "scratch_guard": True,
    },
    "cross-process-rehearsal": {
        # H70-8: publishes a FRESH cross_process_result.json (the older
        # "rehearsal" job writes only to its scratch root). Freshness rule
        # (readiness, <=7d) lives in readiness._cross_process_item.
        # Definition only — the orchestrator worker stays disabled.
        "description": "H54 cross-process rehearsal, published (H70 job definition)",
        "argv": ["@PY@", "scripts/ops/rehearsal_boundary.py",
                 "--root", "{root}", "--publish", "--json"],
        "resource_class": "standard", "timeout_s": 600, "scratch_guard": True,
        "params": {"root": "/tmp/pie_cross_process_scratch"},
    },
    "gate-diagnosis": {
        # H73: artifact-only decomposition of gate failures (no engine run).
        "description": "H73 gate structural diagnosis (reads gates/model_gaps/backcast/shocks/frontier artifacts)",
        "argv": ["@PY@", "scripts/sim/engine/gate_diagnosis.py"],
        "resource_class": "standard", "timeout_s": 600, "scratch_guard": True,
    },
    "deep-property": {
        "description": "H56 deep profile (stateful machines, outbox+pilot files)",
        "argv": ["@PY@", "-m", "pytest", "-q", "tests/test_h56_outbox_pilot.py"],
        "resource_class": "heavy", "timeout_s": 3600,
        "env": {"H56_PROFILE": "deep"},
    },
    "capability-index": {
        "description": "Capability index check (H44 --check, read-only)",
        "argv": ["@PY@", "scripts/sim/earth/h44_capability_index.py", "--check"],
        "resource_class": "standard", "timeout_s": 900,
    },
    "gates": {
        "description": "H20 stylized-fact gates G1-G7 (H63 re-evaluation; writes gates.json + model_gaps merge)",
        "argv": ["@PY@", "scripts/sim/engine/run_gates.py"],
        "resource_class": "heavy", "timeout_s": 1800,
    },
    "slow-tests": {
        # H80: weekly slow-tier run (restored demoted files + slow-marked
        # tests); writes ci_slow_run.json evidence; staleness RED >14d in Brief.
        "description": "H80 slow-tier tests (-m slow, weekly cadence; writes ci_slow_run.json)",
        "argv": ["@PY@", "scripts/ops/run_slow_tier.py"],
        "resource_class": "heavy", "timeout_s": 1800,
    },
    "sobol": {
        "description": "Bottleneck Sobol sweep wrapper (small default)",
        "argv": ["@PY@", "scripts/sim/engine/run_bottleneck.py",
                 "--scenarios", "{scenarios}", "--seed", "{seed}",
                 "--no-store", "--json"],
        "resource_class": "standard", "timeout_s": 1800,
        "params": {"scenarios": "500", "seed": "7"},
    },
    "benchmark": {
        "description": "Humans benchmark @1e4 (H09 perf guard shape)",
        "argv": ["@PY@", "scripts/sim/humans/benchmark_agents.py",
                 "--sizes", "10000", "--json", "--no-store"],
        "resource_class": "standard", "timeout_s": 600,
    },
    "backup": {
        "description": "Durability snapshot + verify (scripts/ops/backup.py; timer disabled/operator-gated)",
        "argv": ["@PY@", "scripts/ops/backup.py"],
        "resource_class": "light", "timeout_s": 600,
    },
    "test-ledger-prune": {
        # TST-03/H80: prune old test-ledger entries (scheduled weekly timer
        # disabled/operator-gated; canonical ledger never hand-edited).
        "description": "Prune old test ledger entries (scheduled/disabled; max-age 90d)",
        "argv": ["@PY@", "scripts/ops/test_ledger.py", "prune",
                 "--max-age-days", "90"],
        "resource_class": "light", "timeout_s": 300,
    },
    "resumable-demo": {
        "description": "Checkpoint/resume protocol example job",
        "argv": ["@PY@", "codebase/modules/orchestrator/examples/resumable_demo.py",
                 "--items", "{items}", "--delay", "{delay}",
                 "--checkpoint", "{checkpoint}", "--out", "{out}"],
        "resource_class": "light", "timeout_s": 300,
        "params": {"items": "20", "delay": "0.1",
                   "checkpoint": "data/orchestrator_demo_checkpoint.json",
                   "out": "data/orchestrator_demo_out.json"},
    },
}


def validate_entrypoint(entrypoint: str) -> str:
    """Raw (non-type) entrypoints: .py files under allowed research roots."""
    p = Path(entrypoint)
    if p.is_absolute():
        try:
            rel = p.relative_to(ROOT)
        except ValueError as e:
            raise GuardError(f"entrypoint outside workspace: {entrypoint}") from e
        rel_s = str(rel)
    else:
        rel_s = str(p)
    if not rel_s.endswith(".py"):
        raise GuardError(f"entrypoint must be a .py path: {entrypoint}")
    if any(tok in rel_s.lower() for tok in FORBIDDEN_TOKENS):
        raise GuardError(f"entrypoint blocked by safety guard: {entrypoint}")
    if not any(rel_s.startswith(r) for r in ALLOWED_ENTRYPOINT_ROOTS):
        raise GuardError(
            f"entrypoint outside allowed roots {ALLOWED_ENTRYPOINT_ROOTS}: {entrypoint}")
    if not (ROOT / rel_s).exists():
        raise GuardError(f"entrypoint does not exist: {entrypoint}")
    return rel_s


def build_spec(job_type: str, params: dict | None = None, seed: str = "",
               depends_on=None, checkpoint_path: str = "") -> dict:
    if job_type not in JOB_TYPES:
        raise GuardError(f"unknown job type {job_type!r} (known: {sorted(JOB_TYPES)})")
    spec_t = JOB_TYPES[job_type]
    merged = dict(spec_t.get("params") or {})
    merged.update({k: str(v) for k, v in (params or {}).items()})
    if seed:
        merged.setdefault("seed", str(seed))
    argv: List[str] = []
    for tok in spec_t["argv"]:
        argv.append(tok.format(**merged) if "{" in tok else tok)
    rc = RESOURCE_CLASSES[spec_t["resource_class"]]
    try:
        from kernel.git_version import current_commit
        git_hash = str(current_commit() or "")
    except Exception:
        git_hash = ""
    return {
        "type": job_type, "module": "orchestrator", "git_hash": git_hash,
        "entrypoint": argv[1] if len(argv) > 1 else argv[0],
        "args": argv, "seed": str(merged.get("seed", seed or "")),
        "resource_class": spec_t["resource_class"], **rc,
        "timeout_s": spec_t["timeout_s"], "retries": 0,
        "depends_on": list(depends_on or []),
        "checkpoint_path": checkpoint_path or merged.get("checkpoint", ""),
        "env": dict(spec_t.get("env") or {}),
        "scratch_guard": bool(spec_t.get("scratch_guard")),
    }


def build_raw_spec(entrypoint: str, args=None, seed: str = "",
                   resource_class: str = "light", timeout_s: int = 600,
                   depends_on=None, checkpoint_path: str = "") -> dict:
    rel = validate_entrypoint(entrypoint)
    if resource_class not in RESOURCE_CLASSES:
        raise GuardError(f"unknown resource class {resource_class!r}")
    rc = RESOURCE_CLASSES[resource_class]
    return {
        "type": "raw", "module": "orchestrator", "entrypoint": rel,
        "args": ["@PY@", rel, *[str(a) for a in (args or [])]],
        "seed": str(seed), "resource_class": resource_class, **rc,
        "timeout_s": int(timeout_s), "retries": 0,
        "depends_on": list(depends_on or []),
        "checkpoint_path": checkpoint_path, "env": {},
    }
