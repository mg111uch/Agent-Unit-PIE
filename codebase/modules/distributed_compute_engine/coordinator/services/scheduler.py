"""Deterministic rule-based scheduler (§11).

Eligibility is a pure function of one node and one job plus the current clock.
The service layer supplies pending jobs and whether the node already holds an
active lease.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping, Optional

PRIORITY_RANK = {"high": 3, "normal": 2, "low": 1}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat()


def parse_utc(value: Any) -> Optional[datetime]:
    if isinstance(value, datetime):
        dt = value
    elif value is None or str(value).strip() == "":
        return None
    else:
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _value(row: Any, name: str, default: Any = None) -> Any:
    try:
        return row[name]
    except (KeyError, IndexError, TypeError):
        return default


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return []
    if not isinstance(value, (list, tuple, set)):
        return []
    return [str(item) for item in value]


def heartbeat_is_fresh(last_seen_at: Any, now: datetime,
                       timeout_seconds: float) -> bool:
    seen = parse_utc(last_seen_at)
    if seen is None:
        return False
    return (now - seen).total_seconds() <= float(timeout_seconds)


def is_node_eligible(node: Any, job: Any, *, now: datetime,
                     heartbeat_timeout_seconds: float,
                     min_available_memory_mb: int,
                     node_has_active_job: bool = False) -> bool:
    """Return True only when every §11 eligibility rule is met."""
    if node_has_active_job:
        return False
    if not int(_value(node, "enabled", 0) or 0):
        return False
    if str(_value(job, "status", "PENDING")) != "PENDING":
        return False
    if not heartbeat_is_fresh(_value(node, "last_seen_at"), now,
                              heartbeat_timeout_seconds):
        return False

    node_caps = set(_as_list(_value(node, "capabilities",
                                    _value(node, "capabilities_json"))))
    required_caps = set(_as_list(_value(
        job, "required_capabilities",
        _value(job, "required_capabilities_json"))))
    if not required_caps.issubset(node_caps):
        return False

    job_memory = int(_value(job, "required_memory_mb", 0) or 0)
    floor_memory = int(min_available_memory_mb)
    needed_memory = max(job_memory, floor_memory)
    available_memory = int(_value(node, "ram_available_mb", 0) or 0)
    if available_memory < needed_memory:
        return False

    target = _value(job, "target_node_id")
    if target is not None and str(target) != str(_value(node, "node_id")):
        return False
    return True


def job_sort_key(job: Any) -> tuple[int, str, str]:
    """Higher priority first, then oldest pending job, then stable job id."""
    priority = str(_value(job, "priority", "normal"))
    return (-PRIORITY_RANK.get(priority, 0),
            str(_value(job, "created_at", "")),
            str(_value(job, "job_id", "")))


def rank_jobs(jobs: Iterable[Any]) -> list[Any]:
    return sorted(jobs, key=job_sort_key)


def select_job_for_node(node: Any, pending_jobs: Iterable[Any], *, now: datetime,
                        heartbeat_timeout_seconds: float,
                        min_available_memory_mb: int,
                        node_has_active_job: bool = False) -> Optional[Any]:
    """Pick one job; skip incompatible jobs and continue searching."""
    if node_has_active_job:
        return None
    for job in rank_jobs(pending_jobs):
        if is_node_eligible(
                node, job, now=now,
                heartbeat_timeout_seconds=heartbeat_timeout_seconds,
                min_available_memory_mb=min_available_memory_mb,
                node_has_active_job=False):
            return job
    return None
