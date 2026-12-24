"""Tests for the prime_count workload, task runner and executor dispatch."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ENGINE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ENGINE_ROOT))

from node_agent import executor  # noqa: E402
from workloads import prime_count  # noqa: E402


@pytest.mark.parametrize("limit,expected", [
    (2, 1), (3, 2), (10, 4), (100, 25), (1000, 168), (100000, 9592),
])
def test_known_prime_counts(limit, expected):
    assert prime_count.count_primes(limit) == expected


@pytest.mark.parametrize("bad", [1, 0, -5, 1_000_001, "x", True, 1.5, None])
def test_invalid_limit_raises(bad):
    with pytest.raises(ValueError):
        prime_count.count_primes(bad)


def test_run_returns_spec_shape():
    out = prime_count.run({"limit": 100})
    assert set(out) == {"limit", "prime_count", "elapsed_ms"}
    assert out["limit"] == 100 and out["prime_count"] == 25
    assert out["elapsed_ms"] >= 0


def _task_runner(job: dict):
    return subprocess.run(
        [sys.executable, "-m", "node_agent.task_runner"],
        input=json.dumps(job), text=True, capture_output=True,
        cwd=ENGINE_ROOT, check=False,
    )


def test_task_runner_executes_allowlisted_job():
    proc = _task_runner({"task_type": "prime_count", "params": {"limit": 100}})
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["status"] == "completed"
    assert payload["result"]["prime_count"] == 25


def test_task_runner_rejects_unknown_task_type():
    proc = _task_runner({"task_type": "shell", "params": {"cmd": "rm -rf /"}})
    assert proc.returncode != 0
    payload = json.loads(proc.stdout)
    assert payload["status"] == "failed"
    assert payload["error_code"] == "UNSUPPORTED_TASK"


def test_task_runner_rejects_invalid_params():
    proc = _task_runner({"task_type": "prime_count", "params": {"limit": 1}})
    assert proc.returncode != 0
    assert json.loads(proc.stdout)["error_code"] == "INVALID_PARAMS"


def test_executor_rejects_unknown_type_without_subprocess():
    out = executor.execute_job({"task_type": "python", "params": {}})
    assert out["status"] == "failed" and out["error_code"] == "UNSUPPORTED_TASK"


def test_executor_rejects_invalid_params_locally():
    out = executor.execute_job({"task_type": "prime_count", "params": {"limit": 1}})
    assert out["status"] == "failed" and out["error_code"] == "INVALID_PARAMS"


def test_executor_end_to_end():
    out = executor.execute_job({"task_type": "prime_count", "params": {"limit": 1000}, "timeout_seconds": 30})
    assert out["status"] == "completed"
    assert out["result"]["prime_count"] == 168
