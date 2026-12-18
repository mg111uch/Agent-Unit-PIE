"""Shared filled-artifact detection for SM-driven workspaces.

Blank paste-targets carry the TEMPLATE:BLANK sentinel (created by
council_turn_init.py). A file counts as filled when the sentinel is gone
OR a reply was pasted below the template header whose tail (last 3 lines,
code fences tolerated) carries an end marker. Single home for the rule —
routes/diagram and turn-init must never drift apart again (2026-12-16).
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, Set

SENTINEL = "<!-- TEMPLATE:BLANK -->"
END_MARKERS = ("TURN COMPLETE", "END OF BATCH", "END OF CHATGPT")


def is_filled_text(text: str) -> bool:
    if SENTINEL not in text[:4000]:
        return True
    tail = "\n".join(text.rstrip().splitlines()[-3:])
    return any(m in tail for m in END_MARKERS)


def is_filled(path: Path) -> bool:
    try:
        return is_filled_text(path.read_text(encoding="utf-8", errors="ignore"))
    except OSError:
        return False


def is_blank(path: Path) -> bool:
    if not path.exists():
        return True
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return True
    if any(m in "\n".join(text.rstrip().splitlines()[-3:]) for m in END_MARKERS):
        return False
    return SENTINEL in text[:4000]


def filled_names(directory: Path) -> Set[str]:
    if not directory.exists():
        return set()
    return {p.name for p in directory.iterdir() if p.is_file() and is_filled(p)}
