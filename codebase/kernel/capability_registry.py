"""Activation-registry report (KRN-01): read-only view of the YAML inventory.

The YAML stays the single source of truth; nothing here writes to it or adds a
second persistence path. Provides exact status counts (no more INFERRED), the
dormant list, and a deterministic deprecation rule so dead code cannot quietly
mislead agents.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import yaml

REGISTRY_PATH = Path(__file__).with_name("capability_registry.yaml")
STATUSES = ("ACTIVE", "PARTIALLY_ACTIVE", "DORMANT", "EXPERIMENTAL", "DEPRECATED")
# A note naming a live/planned consumer keeps an otherwise dormant entry off
# the deprecation list (e.g. core.validity is used by twin versioning).
_PLANNED_HINTS = ("mirror", "used by", "wired", "planned", "consumer", "bus uses")


def load() -> List[Dict[str, Any]]:
    with REGISTRY_PATH.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or []


def counts(entries: List[Dict[str, Any]] | None = None) -> Dict[str, int]:
    rows = load() if entries is None else entries
    out = {s: 0 for s in STATUSES}
    for row in rows:
        status = row.get("status", "DORMANT")
        out[status] = out.get(status, 0) + 1
    return out


def dormant(entries: List[Dict[str, Any]] | None = None) -> List[str]:
    rows = load() if entries is None else entries
    return [r["id"] for r in rows if r.get("status") == "DORMANT"]


def deprecation_candidates(entries: List[Dict[str, Any]] | None = None) -> List[str]:
    """DORMANT + no consumer + no note naming a planned consumer."""
    rows = load() if entries is None else entries
    out = []
    for r in rows:
        if r.get("status") != "DORMANT" or r.get("consumers"):
            continue
        note = (r.get("note") or "").lower()
        if any(h in note for h in _PLANNED_HINTS):
            continue
        out.append(r["id"])
    return out


def report() -> Dict[str, Any]:
    rows = load()
    c = counts(rows)
    return {
        "total": len(rows),
        "counts": c,
        "dormant_count": c.get("DORMANT", 0),
        "dormant_ids": dormant(rows),
        "deprecation_candidates": deprecation_candidates(rows),
        "rule": "DORMANT + consumers=[] + no planned-consumer note -> DEPRECATED",
        "source": "codebase/kernel/capability_registry.yaml",
    }
