"""Workspace paths from the environment (OPS-06).

No personal absolute path belongs in code or docs. Everything derives from
`PIE_ROOT` (defaults to this repo) with `PIE_DATA_ROOT` / `FIREFLOW_ROOT`
overrides, so a copy of the repo runs anywhere.

FireFlow resolution (H66, single source — use `fireflow()`/`fireflow_db()`):
order is `FIREFLOW_DIR` (legacy alias, used by deploy units/scripts), then
`FIREFLOW_ROOT`, then the default sibling `<PIE_ROOT>/../reddit-clone`.
An explicitly set env var pointing at a missing directory resolves to None
(red, never a silent fall-through to the default). `FIREFLOW_DB` optionally
names the FF database file directly and overrides the derived location.
"""
from __future__ import annotations

import os
from pathlib import Path

PIE_ROOT = Path(os.environ.get(
    "PIE_ROOT", str(Path(__file__).resolve().parent.parent))).resolve()
CODEBASE_ROOT = PIE_ROOT / "codebase"
DATA_ROOT = Path(os.environ.get("PIE_DATA_ROOT", str(PIE_ROOT / "data")))
FIREFLOW_ROOT = Path(os.environ.get(
    "FIREFLOW_ROOT", str(PIE_ROOT.parent / "reddit-clone")))
ATLAS_DIR = Path(os.environ.get("CODEBASE_ATLAS_DIR",
                                str(PIE_ROOT / "atlas_output")))


def resolve(value: str | Path) -> Path:
    """Expand `$VARS`/`~` and make relative paths relative to PIE_ROOT."""
    p = Path(os.path.expandvars(str(value))).expanduser()
    return p if p.is_absolute() else (PIE_ROOT / p)


def fireflow() -> Path | None:
    """Resolved FireFlow repo root, or None when unresolved (see module doc)."""
    for var in ("FIREFLOW_DIR", "FIREFLOW_ROOT"):
        v = os.environ.get(var)
        if v:
            p = Path(v).expanduser()
            return p if p.is_dir() else None
    p = PIE_ROOT.parent / "reddit-clone"
    return p if p.is_dir() else None


def fireflow_db() -> Path | None:
    """Resolved FireFlow database file, or None (FIREFLOW_DB wins)."""
    explicit = os.environ.get("FIREFLOW_DB")
    if explicit:
        p = Path(explicit).expanduser()
        return p if p.is_file() else None
    root = fireflow()
    if root is None:
        return None
    for rel in ("backend/database/reddit_clone.db",
                "backend/reddit_clone.db"):
        p = root / rel
        if p.is_file():
            return p
    return None


def fireflow_status() -> dict:
    """Resolver verdict with a specific reason when unresolved (H66 §4.1)."""
    root, db = fireflow(), fireflow_db()
    if root is not None and db is not None:
        return {"resolved": True, "root": str(root), "db": str(db),
                "reason": None}
    if root is None:
        for var in ("FIREFLOW_DIR", "FIREFLOW_ROOT"):
            if os.environ.get(var):
                return {"resolved": False, "root": None, "db": None,
                        "reason": f"{var}={os.environ[var]} is not a directory"}
        return {"resolved": False, "root": None, "db": None,
                "reason": ("FireFlow repo not found at default "
                           f"{PIE_ROOT.parent / 'reddit-clone'} and no "
                           "FIREFLOW_DIR/FIREFLOW_ROOT set")}
    return {"resolved": False, "root": str(root), "db": None,
            "reason": f"no reddit_clone.db under {root} (backend/database/)"}


def describe() -> dict:
    """What `doctor`/CI prints so a wrong root is obvious immediately."""
    ff = fireflow_status()
    return {"pie_root": str(PIE_ROOT), "codebase": str(CODEBASE_ROOT),
            "data": str(DATA_ROOT), "fireflow": ff["root"],
            "fireflow_db": ff["db"], "fireflow_resolved": ff["resolved"],
            "fireflow_reason": ff["reason"],
            "atlas": str(ATLAS_DIR),
            "data_exists": DATA_ROOT.exists(),
            "fireflow_exists": ff["resolved"]}
