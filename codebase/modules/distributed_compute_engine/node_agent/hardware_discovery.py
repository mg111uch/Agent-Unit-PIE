"""Hardware and resource discovery with pure, testable parsers."""

from __future__ import annotations

import os
import platform
import socket
from pathlib import Path
from typing import Optional

from node_agent import __version__

MEMINFO_PATH = "/proc/meminfo"
LOADAVG_PATH = "/proc/loadavg"


def parse_meminfo(text: str) -> tuple[int, int]:
    """Parse /proc/meminfo text into (total_mb, available_mb).

    Values are in kB in the source; converted with integer division.
    Missing or malformed entries degrade to 0 rather than raising.
    """
    values: dict[str, int] = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, rest = line.split(":", 1)
        parts = rest.split()
        if not parts:
            continue
        try:
            values[key.strip()] = int(parts[0])
        except ValueError:
            continue
    total_mb = values.get("MemTotal", 0) // 1024
    available_mb = values.get("MemAvailable", 0) // 1024
    return total_mb, available_mb


def read_meminfo(path: str = MEMINFO_PATH) -> tuple[int, int]:
    try:
        return parse_meminfo(Path(path).read_text())
    except OSError:
        return 0, 0


def parse_loadavg(text: str) -> Optional[tuple[float, float, float]]:
    parts = text.split()
    if len(parts) < 3:
        return None
    try:
        return float(parts[0]), float(parts[1]), float(parts[2])
    except ValueError:
        return None


def read_loadavg(path: str = LOADAVG_PATH) -> Optional[tuple[float, float, float]]:
    try:
        return parse_loadavg(Path(path).read_text())
    except OSError:
        return None


def discover() -> dict:
    """Collect the §13 resource report. Unknown values degrade, never raise."""
    total_mb, available_mb = read_meminfo()
    load = read_loadavg()
    return {
        "hostname": socket.gethostname(),
        "platform": (platform.system() or "unknown").lower(),
        "architecture": platform.machine() or "unknown",
        "cpu_cores": os.cpu_count() or 0,
        "ram_total_mb": total_mb,
        "ram_available_mb": available_mb,
        "load_avg": list(load) if load is not None else None,
        "worker_version": __version__,
    }
