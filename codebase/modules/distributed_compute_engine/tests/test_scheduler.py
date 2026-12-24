"""Scheduler eligibility and deterministic ordering tests."""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from coordinator.services.scheduler import (heartbeat_is_fresh,  # noqa: E402
                                            rank_jobs, select_job_for_node)

NOW = datetime(2026, 12, 19, 12, 0, 0, tzinfo=timezone.utc)


def node(**overrides):
    data = {
        "node_id": "pie-dce-pi01",
        "enabled": 1,
        "last_seen_at": (NOW - timedelta(seconds=10)).isoformat(),
        "capabilities": ["cpu_compute", "prime_count"],
        "ram_available_mb": 512,
    }
    data.update(overrides)
    return data


def job(**overrides):
    data = {
        "job_id": "job_a",
        "status": "PENDING",
        "priority": "normal",
        "required_capabilities": ["cpu_compute", "prime_count"],
        "required_memory_mb": 32,
        "target_node_id": None,
        "created_at": (NOW - timedelta(seconds=30)).isoformat(),
    }
    data.update(overrides)
    return data


def eligible(n, j, **kwargs):
    return select_job_for_node(
        n, [j], now=NOW, heartbeat_timeout_seconds=45,
        min_available_memory_mb=128, **kwargs) is j


def test_heartbeat_freshness_and_basic_eligibility():
    assert heartbeat_is_fresh((NOW - timedelta(seconds=45)).isoformat(), NOW, 45)
    assert not heartbeat_is_fresh((NOW - timedelta(seconds=46)).isoformat(), NOW, 45)
    assert not heartbeat_is_fresh(None, NOW, 45)
    assert eligible(node(), job())
    assert not eligible(node(enabled=0), job())
    assert not eligible(node(last_seen_at=(NOW - timedelta(seconds=46)).isoformat()), job())


def test_capabilities_memory_floor_and_target():
    assert not eligible(node(capabilities=["cpu_compute"]), job())
    assert not eligible(node(ram_available_mb=127), job(required_memory_mb=0))
    assert eligible(node(ram_available_mb=128), job(required_memory_mb=0))
    assert not eligible(node(ram_available_mb=299), job(required_memory_mb=300))
    assert eligible(node(ram_available_mb=300), job(required_memory_mb=300))
    assert not eligible(node(), job(target_node_id="pie-dce-pi02"))
    assert eligible(node(), job(target_node_id="pie-dce-pi01"))
    assert not eligible(node(), job(), node_has_active_job=True)


def test_priority_then_oldest_and_skip_incompatible():
    old_normal = job(job_id="old_normal", priority="normal",
                     created_at=(NOW - timedelta(seconds=100)).isoformat())
    new_normal = job(job_id="new_normal", priority="normal",
                     created_at=(NOW - timedelta(seconds=20)).isoformat())
    high = job(job_id="high", priority="high",
               created_at=(NOW - timedelta(seconds=10)).isoformat())
    low = job(job_id="low", priority="low",
              created_at=(NOW - timedelta(seconds=200)).isoformat())
    ordered = rank_jobs([new_normal, low, old_normal, high])
    assert [j["job_id"] for j in ordered] == ["high", "old_normal", "new_normal", "low"]

    incompatible_high = job(job_id="incompatible_high", priority="high",
                            required_capabilities=["gpu"])
    selected = select_job_for_node(
        node(), [incompatible_high, old_normal, high], now=NOW,
        heartbeat_timeout_seconds=45, min_available_memory_mb=128)
    assert selected["job_id"] == "high"

    selected = select_job_for_node(
        node(), [incompatible_high, old_normal, new_normal], now=NOW,
        heartbeat_timeout_seconds=45, min_available_memory_mb=128)
    assert selected["job_id"] == "old_normal"

    assert select_job_for_node(
        node(), [incompatible_high], now=NOW,
        heartbeat_timeout_seconds=45, min_available_memory_mb=128) is None
