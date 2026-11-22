"""Move workspace paths into a per-workspace trash folder instead of deleting."""

from __future__ import annotations

import os
import shutil
import time

TRASH_DIRNAME = ".trash"


def trash_root(workspace_root: str) -> str:
    """Absolute path of the trash folder for a workspace root."""
    return os.path.join(os.path.realpath(workspace_root), TRASH_DIRNAME)


def move_to_trash(full_path: str, workspace_root: str) -> str:
    """Move a file or directory to <root>/.trash/<timestamp>/<relative path>.

    Each deletion gets its own batch folder so the original layout is preserved
    and repeated deletes never collide. Returns the workspace-relative trashed
    path.
    """
    root = os.path.realpath(workspace_root)
    target = os.path.realpath(full_path)
    if os.path.commonpath([target, root]) != root:
        raise ValueError("Refusing to trash a path outside the workspace")
    if target == root:
        raise ValueError("Refusing to trash the workspace root")
    trash = trash_root(root)
    if target == trash or target.startswith(trash + os.sep):
        raise ValueError("Refusing to trash the trash folder")

    rel = os.path.relpath(target, root)
    batch = os.path.join(trash, time.strftime("%Y%m%d-%H%M%S"))
    base, n = batch, 1
    while os.path.exists(batch):
        batch = f"{base}-{n}"
        n += 1
    dest = os.path.join(batch, rel)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.move(target, dest)
    return os.path.relpath(dest, root)
