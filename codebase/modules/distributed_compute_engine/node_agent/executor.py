"""Allowlisted workload dispatch with bounded child-process execution (§13).

The worker never executes job-supplied code: the task type is checked against a
literal allowlist and the child is always ``python -m node_agent.task_runner``
with no shell. The task runner re-validates independently.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from workloads.prime_count import validate_limit

ENGINE_ROOT = Path(__file__).resolve().parents[1]
ALLOWED_TASK_TYPES = frozenset({"prime_count"})
DEFAULT_TIMEOUT_SECONDS = 30
MIN_TIMEOUT_SECONDS = 1
MAX_TIMEOUT_SECONDS = 300


def _failed(error_code: str, message: str) -> dict:
    return {"status": "failed", "error_code": error_code, "error_message": message}


def _bounded_timeout(value) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        return DEFAULT_TIMEOUT_SECONDS
    return int(max(MIN_TIMEOUT_SECONDS, min(MAX_TIMEOUT_SECONDS, value)))


def execute_job(job: dict) -> dict:
    """Validate locally, run the allowlisted workload in a child, return outcome."""
    if not isinstance(job, dict):
        return _failed("INVALID_JOB", "job must be an object")
    task_type = job.get("task_type")
    if task_type not in ALLOWED_TASK_TYPES:
        return _failed("UNSUPPORTED_TASK", f"unsupported task_type: {task_type!r}")
    params = job.get("params", {})
    if not isinstance(params, dict):
        return _failed("INVALID_PARAMS", "params must be an object")
    try:
        validate_limit(params.get("limit"))
    except ValueError as exc:
        return _failed("INVALID_PARAMS", str(exc))

    timeout = _bounded_timeout(job.get("timeout_seconds"))
    payload = json.dumps({"task_type": task_type, "params": params})
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "node_agent.task_runner"],
            input=payload,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(ENGINE_ROOT),
            check=False,
        )
    except subprocess.TimeoutExpired:
        return _failed("WORKLOAD_TIMEOUT", f"workload exceeded {timeout}s")
    except OSError as exc:
        return _failed("EXECUTION_ERROR", f"could not start task runner: {exc.strerror or exc}")

    try:
        outcome = json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return _failed("WORKLOAD_ERROR", f"task runner produced invalid output (rc={proc.returncode})")
    if not isinstance(outcome, dict):
        return _failed("WORKLOAD_ERROR", "task runner output is not an object")
    if outcome.get("status") == "completed":
        return {"status": "completed", "result": outcome.get("result")}
    return _failed(
        outcome.get("error_code", "WORKLOAD_ERROR"),
        outcome.get("error_message", "task runner reported failure"),
    )
