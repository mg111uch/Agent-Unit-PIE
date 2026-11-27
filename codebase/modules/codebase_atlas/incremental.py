"""Module-level, hash-based incremental atlas regeneration.

Only modules listed in module_registry.json are considered. A module is
stale when its L0 graph is missing or its recorded source_hash differs
from the current source-tree hash. Fresh modules are skipped entirely.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import sqlite3
from pathlib import Path

from .config import ALL_EXTENSIONS, get_default_config
from .graph.backend.graph_serializer import GraphSerializer
from .rag.db import DB_FILENAME
from .rag.incremental_db import ensure_schema, purge_module
from .graph.backend.l0_stages import (
    L0_STAGE1_DIR,
    build_module_l0,
    compose_project_l0,
)
from .main import generate_atlas

WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_REGISTRY = Path(__file__).resolve().parent / "module_registry.json"
DEFAULT_L0_ROOT = WORKSPACE_ROOT / "atlas_output" / L0_STAGE1_DIR
DEFAULT_WORK_ROOT = WORKSPACE_ROOT / "atlas_output" / "_module_work"
DEFAULT_DB_PATH = WORKSPACE_ROOT / "atlas_output" / DB_FILENAME


def load_registry(path: str | Path = DEFAULT_REGISTRY) -> list[dict]:
    """Load enabled modules and resolve their source paths."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    entries: list[dict] = []
    seen: set[str] = set()
    for entry in data.get("modules", []):
        if not entry.get("enabled", True):
            continue
        module_id = entry["id"]
        if module_id in seen:
            raise ValueError(f"duplicate module id: {module_id}")
        seen.add(module_id)
        root = (WORKSPACE_ROOT / entry["source_path"]).resolve()
        if not root.is_dir():
            raise FileNotFoundError(f"missing source dir: {root}")
        entries.append({**entry, "root": root})
    return entries


def module_source_hash(root: Path, ignore_dirs: set[str]) -> str:
    """Hash sorted (relative path, bytes) pairs of source files."""
    digest = hashlib.sha256()
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ignore_dirs]
        for name in sorted(files):
            path = Path(dirpath) / name
            if path.suffix.lower() not in ALL_EXTENSIONS:
                continue
            try:
                rel = path.relative_to(root).as_posix()
                digest.update(rel.encode("utf-8"))
                digest.update(b"\0")
                digest.update(path.read_bytes())
            except OSError:
                continue
    return digest.hexdigest()


def build_plan(
    entries: list[dict],
    l0_root: str | Path,
    ignore_dirs: set[str],
) -> list[dict]:
    """Compare each module's current hash with its recorded L0 hash."""
    plan = []
    for entry in entries:
        graph_path = Path(l0_root) / entry["id"] / "graphdata.json"
        exists = graph_path.is_file()
        current = module_source_hash(entry["root"], ignore_dirs)
        recorded = None
        if exists:
            try:
                graph = GraphSerializer.load_json(graph_path)
                recorded = graph.metadata.get("source_hash")
            except Exception:
                recorded = None
        plan.append({
            "entry": entry,
            "graph_path": graph_path,
            "current": current,
            "recorded": recorded,
            "exists": exists,
            "stale": recorded != current,
        })
    return plan


def regenerate(
    plan: list[dict],
    work_root: str | Path,
    apply: bool,
    db_path: str | Path | None = None,
) -> dict:
    """Regenerate stale modules; skip fresh ones without touching files."""
    stats = {"regenerated": 0, "skipped": 0}
    for item in plan:
        module_id = item["entry"]["id"]
        if not item["stale"]:
            stats["skipped"] += 1
            print(f"  {module_id}: fresh (skipped)")
            continue
        if not item["exists"]:
            reason = "no graph"
        elif item["recorded"] is None:
            reason = "no source_hash"
        else:
            reason = "hash changed"
        print(f"  {module_id}: STALE ({reason})")
        if not apply:
            continue
        work_dir = Path(work_root) / module_id
        work_dir.mkdir(parents=True, exist_ok=True)
        if db_path:
            conn = sqlite3.connect(str(db_path))
            purge_module(conn, item["entry"]["root"])
            conn.close()
        with contextlib.redirect_stdout(io.StringIO()):
            atlas_data, _ = generate_atlas(
                str(item["entry"]["root"]),
                str(work_dir),
                get_default_config(),
                rag_db_path=str(db_path) if db_path else None,
                init_db=not bool(db_path),
            )
        graph = build_module_l0(atlas_data, module_id)
        graph.metadata["source_hash"] = item["current"]
        GraphSerializer.save_json(graph, item["graph_path"])
        stats["regenerated"] += 1

    if apply:
        for stale_db in Path(work_root).glob("*/code_rag.db"):
            stale_db.unlink()
    return stats


def recompose(
    entries: list[dict],
    l0_root: str | Path,
    project_id: str = "pie",
) -> Path | None:
    """Rebuild the project L0 from all available module L0 graphs."""
    paths = [
        Path(l0_root) / entry["id"] / "graphdata.json"
        for entry in entries
    ]
    existing = [path for path in paths if path.is_file()]
    if not existing:
        return None
    graph = compose_project_l0(existing, project_id=project_id)
    output = Path(l0_root) / "project" / "graphdata.json"
    GraphSerializer.save_json(graph, output)
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Hash-based incremental atlas regeneration by module"
    )
    parser.add_argument("--registry", default=str(DEFAULT_REGISTRY))
    parser.add_argument("--l0-root", default=str(DEFAULT_L0_ROOT))
    parser.add_argument("--work-root", default=str(DEFAULT_WORK_ROOT))
    parser.add_argument("--db-path", default=str(DEFAULT_DB_PATH))
    parser.add_argument(
        "--apply",
        action="store_true",
        help="regenerate stale modules (default: plan only)",
    )
    args = parser.parse_args(argv)

    entries = load_registry(args.registry)
    ignore_dirs = get_default_config().ignore_dirs
    plan = build_plan(entries, args.l0_root, ignore_dirs)
    if args.apply:
        db_path = Path(args.db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_path))
        ensure_schema(conn)
        conn.close()
    else:
        db_path = None
    print(f"Registry: {len(entries)} modules")
    stats = regenerate(plan, args.work_root, args.apply, db_path)
    print(
        f"Result: {stats['regenerated']} regenerated, "
        f"{stats['skipped']} skipped"
    )
    if args.apply and stats["regenerated"]:
        output = recompose(entries, args.l0_root)
        if output:
            print(f"Recomposed project L0: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
