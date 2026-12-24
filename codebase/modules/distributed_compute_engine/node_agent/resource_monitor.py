"""Available-memory checks used to stop claiming jobs below the safety floor.

This is a soft gate, not a hard memory limit (no cgroups in Alpha 0.1).
"""

from __future__ import annotations

from node_agent import hardware_discovery


def available_mb() -> int:
    """Current MemAvailable in MB (0 when unknown)."""
    return hardware_discovery.read_meminfo()[1]


def below_threshold(min_mb: int, available: int | None = None) -> bool:
    """True when the worker should stop claiming jobs.

    Unknown availability is treated as 0, so a configured threshold blocks
    claiming until memory can be measured. A threshold of 0 disables the gate.
    """
    if min_mb <= 0:
        return False
    avail = available_mb() if available is None else available
    return avail < min_mb
