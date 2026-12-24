"""Child-process task runner (spec §13).

Reads one JSON job from stdin, validates it independently of the parent,
executes an allowlisted workload and prints one JSON result to stdout.

    {"task_type": "prime_count", "params": {"limit": 100}}

No eval/exec, no shell, no dynamic imports: the dispatch table is a literal.
"""

from __future__ import annotations

import json
import sys

from workloads.prime_count import run as run_prime_count

ALLOWED_TASKS = {"prime_count": run_prime_count}


def _failed(error_code: str, message: str) -> dict:
    return {"status": "failed", "error_code": error_code, "error_message": message}


def run_job(job) -> dict:
    if not isinstance(job, dict):
        return _failed("INVALID_JOB", "job must be a JSON object")
    task_type = job.get("task_type")
    if task_type not in ALLOWED_TASKS:
        return _failed("UNSUPPORTED_TASK", f"unsupported task_type: {task_type!r}")
    params = job.get("params", {})
    try:
        result = ALLOWED_TASKS[task_type](params)
    except ValueError as exc:
        return _failed("INVALID_PARAMS", str(exc))
    except Exception as exc:  # noqa: BLE001 - report, never leak a traceback as success
        return _failed("WORKLOAD_ERROR", f"{type(exc).__name__}: {exc}")
    return {"status": "completed", "result": result}


def main() -> int:
    try:
        job = json.load(sys.stdin)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps(_failed("INVALID_JOB", f"stdin is not valid JSON: {type(exc).__name__}")))
        return 1
    outcome = run_job(job)
    print(json.dumps(outcome))
    return 0 if outcome["status"] == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
