"""Coordinator configuration (DCE Alpha 0.1).

Environment is the only configuration source in production.  Defaults are
deliberately safe: loopback bind, private database path, 45s heartbeat timeout,
90s lease, 128MB available-memory floor.
"""
from __future__ import annotations

import ipaddress
import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

LOG = logging.getLogger("pie-dce-coordinator")
DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "dce.db"


def _env_int(env: Mapping[str, str], key: str, default: int) -> int:
    raw = env.get(key)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        return int(raw)
    except (TypeError, ValueError):
        raise ValueError(f"{key} must be an integer") from None


def _env_float(env: Mapping[str, str], key: str, default: float) -> float:
    raw = env.get(key)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        return float(raw)
    except (TypeError, ValueError):
        raise ValueError(f"{key} must be a number") from None


@dataclass(frozen=True)
class Config:
    admin_token: str = ""
    bind_host: str = "127.0.0.1"
    port: int = 8787
    database_path: str = str(DEFAULT_DB_PATH)
    heartbeat_timeout_seconds: float = 45.0
    lease_duration_seconds: float = 90.0
    min_available_memory_mb: int = 128
    heartbeat_interval_seconds: float = 15.0

    def __post_init__(self) -> None:
        if not 1 <= int(self.port) <= 65535:
            raise ValueError("DCE_PORT must be between 1 and 65535")
        for name in ("heartbeat_timeout_seconds", "lease_duration_seconds",
                     "heartbeat_interval_seconds"):
            if float(getattr(self, name)) <= 0:
                raise ValueError(f"{name} must be positive")
        if int(self.min_available_memory_mb) < 0:
            raise ValueError("min_available_memory_mb must be non-negative")


def is_unsafe_bind_host(host: str) -> bool:
    """True for wildcard or globally routable bind addresses."""
    host = str(host or "").strip()
    if host in {"0.0.0.0", "::", "*", ""}:
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return host.lower() not in {"localhost"}
    return bool(ip.is_unspecified or ip.is_global)


def warn_if_unsafe_bind(config: Config) -> str | None:
    """Emit a loud warning for a public/wildcard bind; return the message."""
    if not is_unsafe_bind_host(config.bind_host):
        return None
    message = (
        "SECURITY WARNING: DCE_BIND_HOST=%r is wildcard/public; bind the "
        "coordinator only to a Tailscale/private address. The API is not "
        "safe for public Internet exposure." % config.bind_host
    )
    LOG.warning(message)
    return message


def load_config(env: Mapping[str, str] | None = None) -> Config:
    env = os.environ if env is None else env
    config = Config(
        admin_token=str(env.get("DCE_ADMIN_TOKEN", "") or ""),
        bind_host=str(env.get("DCE_BIND_HOST", "127.0.0.1") or "127.0.0.1"),
        port=_env_int(env, "DCE_PORT", 8787),
        database_path=str(env.get("DCE_DATABASE_PATH", str(DEFAULT_DB_PATH)) or DEFAULT_DB_PATH),
        heartbeat_timeout_seconds=_env_float(env, "DCE_HEARTBEAT_TIMEOUT_SECONDS", 45.0),
        lease_duration_seconds=_env_float(env, "DCE_LEASE_DURATION_SECONDS", 90.0),
        min_available_memory_mb=_env_int(env, "DCE_MIN_AVAILABLE_MEMORY_MB", 128),
        heartbeat_interval_seconds=_env_float(env, "DCE_HEARTBEAT_INTERVAL_SECONDS", 15.0),
    )
    if not config.admin_token:
        LOG.warning("DCE_ADMIN_TOKEN is unset; admin job submission and inspection will reject requests")
    return config
