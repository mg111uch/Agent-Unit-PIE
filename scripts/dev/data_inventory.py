#!/usr/bin/env python3
"""Metadata-only inventory of ROOT/data top-level entries (ARCH-D06).

    python scripts/dev/data_inventory.py --out <DATA_INVENTORY.md>

Walks only TOP-LEVEL entries under data/ (no file content reads): per entry
records name, kind guess (runs/cache/authoritative/reports/twins/topics),
store_registry owner if a matching path is registered, recursive file_count,
and bytes_sum via os.path.getsize. Unreadable entries are skipped and counted.
Writes a deterministic Markdown table to --out and prints a JSON summary.
"""
from __future__ import annotations

import argparse
import json
import os
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = (ROOT / "batch_authoring/"
               "runs/batch11/DATA_INVENTORY.md")
DEFAULT_REGISTRY = ROOT / "scripts/ops/store_registry.json"

_TWINS = {"twins"}
_TOPICS = {"topics"}
_REPORTS = {"reports", "simulations"}
_RUNS = {"runs", "workspaces", "logs", "orchestrator_logs"}
_CACHE = {"chroma_db", "backups", "discovery", "kb"}
_AUTH_DIRS = {"economy", "workflows", "vault", "memory", "mindmaps", "units",
              "raw_nse"}
_AUTH_SUFFIXES = (".db", ".sqlite", ".sqlite3", ".csv", ".db-wal",
                  ".db-shm", ".sqlite-wal", ".sqlite-shm")


def load_registry(path: Path | str) -> list[dict]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    stores = data.get("stores") if isinstance(data, dict) else []
    return [s for s in stores or [] if isinstance(s, dict)]


def owners_for(name: str, stores: list[dict]) -> tuple[list[str], list[str]]:
    """Return (owners, registry classes) for data/<name> registry paths."""
    prefix = f"data/{name}"
    owners: set[str] = set()
    classes: set[str] = set()
    for s in stores:
        p = str(s.get("path") or "")
        if p == prefix or p.startswith(prefix + "/"):
            if s.get("owner"):
                owners.add(str(s["owner"]))
            if s.get("class"):
                classes.add(str(s["class"]))
    return sorted(owners), sorted(classes)


def guess_kind(name: str, is_dir: bool,
               classes: list[str] | None = None) -> str:
    low = name.lower()
    if low in _TWINS or low.startswith("twin"):
        return "twins"
    if low in _TOPICS or low.startswith("topic"):
        return "topics"
    if low in _REPORTS or "report" in low:
        return "reports"
    if low in _RUNS or low.startswith("run") or low.endswith("_logs"):
        return "runs"
    if low in _CACHE or "cache" in low or low.startswith("backup"):
        return "cache"
    if (low.endswith(_AUTH_SUFFIXES) or "-wal" in low or "-shm" in low
            or low in _AUTH_DIRS or low.endswith(".md")
            and low.startswith("kerneldb")):
        return "authoritative"
    if low.endswith((".md", ".txt")):
        return "reports"
    if classes:
        cls = set(classes)
        if "scratch" in cls:
            return "cache"
        if "derived" in cls:
            return "reports"
        if "authoritative" in cls:
            return "authoritative"
    return "authoritative" if is_dir is False else "authoritative"


def scan_entry(path: Path) -> tuple[int, int, int]:
    """Return (file_count, bytes_sum, skipped) using metadata only."""
    try:
        st = os.lstat(path)
    except OSError:
        return 0, 0, 1
    if stat.S_ISREG(st.st_mode):
        return 1, int(st.st_size), 0
    if not stat.S_ISDIR(st.st_mode):
        return 0, 0, 0
    files = 0
    total = 0
    skipped = 0
    walk_errors: list[OSError] = []

    def onerror(err: OSError) -> None:
        walk_errors.append(err)

    try:
        walker = os.walk(path, onerror=onerror)
        for dirpath, _dirnames, filenames in walker:
            for fname in filenames:
                fp = os.path.join(dirpath, fname)
                try:
                    total += int(os.path.getsize(fp))
                    files += 1
                except OSError:
                    skipped += 1
    except OSError:
        skipped += 1
    skipped += len(walk_errors)
    return files, total, skipped


def _human_bytes(n: int) -> str:
    val = float(n)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if val < 1024 or unit == "TiB":
            return f"{val:.1f} {unit}" if unit != "B" else f"{int(val)} B"
        val /= 1024.0
    return f"{n} B"


def build_inventory(data_root: Path, registry_path: Path | str
                    ) -> tuple[list[dict], int]:
    stores = load_registry(registry_path)
    entries: list[dict] = []
    skipped = 0
    try:
        names = sorted(os.listdir(data_root))
    except OSError:
        return entries, 1
    for name in names:
        p = data_root / name
        try:
            is_dir = p.is_dir()
        except OSError:
            skipped += 1
            continue
        files, total, skip = scan_entry(p)
        skipped += skip
        owners, classes = owners_for(name, stores)
        entries.append({
            "name": name,
            "kind": guess_kind(name, is_dir, classes),
            "owner": "; ".join(owners) if owners else "",
            "file_count": files,
            "bytes_sum": total,
        })
    return entries, skipped


def render_markdown(entries: list[dict], skipped: int,
                    data_root_label: str = "data/") -> str:
    total_files = sum(e["file_count"] for e in entries)
    total_bytes = sum(e["bytes_sum"] for e in entries)
    lines = [
        "# Data inventory — metadata only (ARCH-D06)",
        "",
        f"Root: `{data_root_label}` — top-level entries only; generated by "
        "`scripts/dev/data_inventory.py`. Sizes use `os.path.getsize`; no "
        "file content is read. Store owners come from "
        "`scripts/ops/store_registry.json` when a path is registered.",
        "",
        f"Entries: {len(entries)} · Files: {total_files} · Bytes: "
        f"{total_bytes} ({_human_bytes(total_bytes)}) · Skipped unreadable: "
        f"{skipped}",
        "",
        "| Entry | Kind | Registry owner | Files | Bytes | Size |",
        "|---|---|---|---:|---:|---:|",
    ]
    for e in entries:
        owner = e["owner"].replace("|", "\\|") or "—"
        lines.append(
            f"| `{e['name']}` | {e['kind']} | {owner} | "
            f"{e['file_count']} | {e['bytes_sum']} | "
            f"{_human_bytes(e['bytes_sum'])} |")
    lines.append(
        f"| **total** | | | **{total_files}** | **{total_bytes}** | "
        f"**{_human_bytes(total_bytes)}** |")
    lines.append("")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(DEFAULT_OUT),
                    help="markdown report output path")
    ap.add_argument("--data-root", default=str(ROOT / "data"),
                    help="data directory to inventory (top level only)")
    ap.add_argument("--registry", default=str(DEFAULT_REGISTRY),
                    help="store_registry.json for owner lookup")
    a = ap.parse_args(argv)
    data_root = Path(a.data_root)
    if not data_root.is_dir():
        print(json.dumps({"ok": False,
                          "error": f"data root missing: {data_root}"}))
        return 1
    try:
        entries, skipped = build_inventory(data_root, a.registry)
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        label = ("data/" if data_root.resolve() == (ROOT / "data").resolve()
                 else str(data_root))
        out.write_text(render_markdown(entries, skipped, label),
                       encoding="utf-8")
    except Exception as exc:
        print(json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"}))
        return 1
    print(json.dumps({
        "ok": True, "out": str(out), "entries": len(entries),
        "files": sum(e["file_count"] for e in entries),
        "bytes": sum(e["bytes_sum"] for e in entries),
        "skipped": skipped}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
