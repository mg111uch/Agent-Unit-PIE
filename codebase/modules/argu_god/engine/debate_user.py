"""Per-user debate store roots (DBT-07).

`PIE_DEBATE_USER` selects a mindmap directory; unset keeps `local_user` and
all existing files untouched. Shared by the debate engine and topic store so
stances and beliefs can never land in different directories.
"""
from __future__ import annotations

import os
from pathlib import Path

DATA_ROOT = Path(os.environ.get("PIE_DATA_ROOT", str(Path(__file__).resolve().parents[4] / "data")))
DEFAULT_USER = "local_user"


def user_id() -> str:
    return os.environ.get("PIE_DEBATE_USER") or DEFAULT_USER


def mindmap_root(user: str | None = None) -> Path:
    return DATA_ROOT / "mindmaps" / (user or user_id())


def belief_path(user: str | None = None) -> Path:
    return mindmap_root(user) / "belief_state.json"


def state_path(user: str | None = None) -> Path:
    return mindmap_root(user) / "interaction_log.json"
