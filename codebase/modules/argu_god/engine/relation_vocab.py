"""Canonical debate relation vocabulary.

Legacy graphs use ``refutes``; the kernel vocabulary has only ``contradicts``.
Normalize at every write boundary so the two can never drift apart (DBT-03).
"""
from __future__ import annotations

RELATIONS = ("contradicts", "requires", "supports", "supersedes")
LEGACY = {"refutes": "contradicts"}


def normalize_relation(relation: str | None) -> str:
    """Map a legacy relation to its canonical kernel spelling."""
    rel = (relation or "").strip().lower()
    return LEGACY.get(rel, rel)
