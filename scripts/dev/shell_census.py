#!/usr/bin/env python3
"""Build/repair the shell-pattern census sidecar read by the session-digest plugin.

    python scripts/dev/shell_census.py [--db data/kernel.db] \
        [--out data/reports/shell_pattern_census.json] [--dry-run]

The plugin uses exactly ``census.counts`` (name -> count); extra fields are
ignored. Sources are read-only: /tmp/opencode scratch scripts (24h), kernel.db
``tool_stats`` top tools, and ``kernel.session_log._PATTERN_CENSUS`` applied to
generic_memory texts when present. No DB writes (script_census itself calls
record_fact, so its counting logic is replicated here instead).
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))

from kernel.session_log import _PATTERN_CENSUS, pattern_census  # noqa: E402

DEFAULT_DB = ROOT / "data/kernel.db"
DEFAULT_OUT = ROOT / "data/reports/shell_pattern_census.json"
TEXT_TYPES = ("session_worklog", "tool_result", "external_events")


def _scripts_24h(scripts_dir: str = "/tmp/opencode", max_age_h: float = 24.0) -> int:
    """script_census counting logic without its record_fact DB write."""
    root = Path(scripts_dir)
    cutoff = time.time() - max_age_h * 3600
    count = 0
    if root.is_dir():
        for path in root.rglob("*.py"):
            try:
                if path.stat().st_mtime >= cutoff:
                    count += 1
            except OSError:
                continue
    return count


def _memory_texts(db: Path) -> list[str]:
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            texts: list[str] = []

            def walk(value):
                if isinstance(value, str):
                    texts.append(value)
                elif isinstance(value, dict):
                    for item in value.values():
                        walk(item)
                elif isinstance(value, list):
                    for item in value:
                        walk(item)

            marks = ",".join("?" * len(TEXT_TYPES))
            for (payload,) in con.execute(
                    f"SELECT data_json FROM generic_memory WHERE memory_type IN ({marks})",
                    TEXT_TYPES):
                try:
                    walk(json.loads(payload))
                except (TypeError, ValueError):
                    texts.append(str(payload))
            return texts
        finally:
            con.close()
    except sqlite3.Error:
        return []


def _top_tools(db: Path, limit: int = 8) -> list[dict]:
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            return [{"tool": row[0], "calls": row[1]} for row in con.execute(
                "SELECT tool_name, call_count FROM tool_stats ORDER BY call_count DESC LIMIT ?",
                (limit,))]
        finally:
            con.close()
    except sqlite3.Error:
        return []


def build_census(db: Path = DEFAULT_DB, scripts_dir: str = "/tmp/opencode") -> dict:
    texts = _memory_texts(db)
    counts = pattern_census(texts) if texts else {name: 0 for name in _PATTERN_CENSUS}
    return {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "session_id": "standalone",
        "counts": counts,
        "scripts_24h": _scripts_24h(scripts_dir),
        "top_tools": _top_tools(db),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build the shell-pattern census sidecar (read-only DB).")
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--scripts-dir", default="/tmp/opencode")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    doc = build_census(Path(args.db), args.scripts_dir)
    if not args.dry_run:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(doc, indent=1) + "\n")
    print(json.dumps(doc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
