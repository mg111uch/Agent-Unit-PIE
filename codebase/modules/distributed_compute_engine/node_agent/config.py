"""Worker configuration loading and validation.

The node token is read in one place (``read_token``) and is never logged or
included in error messages.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path


class ConfigError(Exception):
    """Invalid or unreadable worker configuration."""


DEFAULT_HEARTBEAT_SECONDS = 15
DEFAULT_POLL_SECONDS = 3
DEFAULT_MIN_AVAILABLE_MEMORY_MB = 128
DEFAULT_CAPABILITIES = ("cpu_compute", "prime_count")


@dataclass(frozen=True)
class WorkerConfig:
    node_id: str
    coordinator_url: str
    node_token_file: str
    heartbeat_seconds: float = DEFAULT_HEARTBEAT_SECONDS
    poll_seconds: float = DEFAULT_POLL_SECONDS
    max_concurrent_jobs: int = 1
    min_available_memory_mb: int = DEFAULT_MIN_AVAILABLE_MEMORY_MB
    capabilities: tuple[str, ...] = field(default=DEFAULT_CAPABILITIES)

    def summary(self) -> dict:
        """Sanitized view: safe to log (no token, no token contents)."""
        return {
            "node_id": self.node_id,
            "coordinator_url": self.coordinator_url,
            "node_token_file": self.node_token_file,
            "heartbeat_seconds": self.heartbeat_seconds,
            "poll_seconds": self.poll_seconds,
            "max_concurrent_jobs": self.max_concurrent_jobs,
            "min_available_memory_mb": self.min_available_memory_mb,
            "capabilities": list(self.capabilities),
        }


def _positive_number(doc: dict, key: str, default: float) -> float:
    value = doc.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise ConfigError(f"{key} must be a positive number, got {value!r}")
    return float(value)


def load_config(path: str) -> WorkerConfig:
    cfg_path = Path(path)
    if not cfg_path.is_file():
        raise ConfigError(f"config file not found: {path}")
    try:
        doc = json.loads(cfg_path.read_text())
    except OSError as exc:
        raise ConfigError(f"cannot read config file {path}: {exc.strerror}") from None
    except json.JSONDecodeError as exc:
        raise ConfigError(f"config file is not valid JSON ({path}): {exc.msg} at line {exc.lineno}") from None
    if not isinstance(doc, dict):
        raise ConfigError("config root must be a JSON object")

    node_id = doc.get("node_id")
    if not isinstance(node_id, str) or not node_id.strip():
        raise ConfigError("node_id is required and must be a non-empty string")
    coordinator_url = doc.get("coordinator_url")
    if not isinstance(coordinator_url, str) or not coordinator_url.startswith(("http://", "https://")):
        raise ConfigError("coordinator_url is required and must start with http:// or https://")
    token_file = doc.get("node_token_file")
    if not isinstance(token_file, str) or not token_file.strip():
        raise ConfigError("node_token_file is required and must be a path string")
    token_path = Path(token_file)
    if not token_path.is_file():
        raise ConfigError(f"node_token_file not found: {token_file}")
    if not os.access(token_path, os.R_OK):
        raise ConfigError(f"node_token_file is not readable: {token_file}")

    max_jobs = doc.get("max_concurrent_jobs", 1)
    if isinstance(max_jobs, bool) or not isinstance(max_jobs, int) or max_jobs != 1:
        raise ConfigError("max_concurrent_jobs must be 1 (Alpha 0.1 worker claims one job at a time)")

    min_mem = doc.get("min_available_memory_mb", DEFAULT_MIN_AVAILABLE_MEMORY_MB)
    if isinstance(min_mem, bool) or not isinstance(min_mem, int) or min_mem < 0:
        raise ConfigError("min_available_memory_mb must be a non-negative integer")

    caps = doc.get("capabilities", list(DEFAULT_CAPABILITIES))
    if not isinstance(caps, list) or not all(isinstance(c, str) and c for c in caps):
        raise ConfigError("capabilities must be a list of non-empty strings")

    return WorkerConfig(
        node_id=node_id.strip(),
        coordinator_url=coordinator_url.rstrip("/"),
        node_token_file=token_file,
        heartbeat_seconds=_positive_number(doc, "heartbeat_seconds", DEFAULT_HEARTBEAT_SECONDS),
        poll_seconds=_positive_number(doc, "poll_seconds", DEFAULT_POLL_SECONDS),
        max_concurrent_jobs=1,
        min_available_memory_mb=min_mem,
        capabilities=tuple(caps),
    )


def read_token(path: str) -> str:
    """Read the node token. Callers must never log the return value."""
    token_path = Path(path)
    try:
        token = token_path.read_text().strip()
    except OSError as exc:
        raise ConfigError(f"cannot read node token file {path}: {exc.strerror}") from None
    if not token:
        raise ConfigError(f"node token file is empty: {path}")
    return token
