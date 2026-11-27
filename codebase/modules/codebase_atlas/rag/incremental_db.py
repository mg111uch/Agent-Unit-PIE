"""Incremental maintenance of the single root code_rag.db.

Unlike rag.db.init_schema(), these helpers never drop existing tables:
one database holds symbols for every regenerated module.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path


def ensure_schema(conn: sqlite3.Connection) -> None:
    """Create the RAG schema only if it is missing."""
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS symbols (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_path TEXT NOT NULL,
            symbol_name TEXT NOT NULL,
            symbol_type TEXT NOT NULL,
            parent_name TEXT,
            signature TEXT,
            docstring TEXT,
            code TEXT,
            start_line INTEGER,
            end_line INTEGER,
            risk_level TEXT DEFAULT 'none',
            entry_point INTEGER DEFAULT 0,
            token_count INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS call_edges (
            source_id INTEGER NOT NULL,
            target_id INTEGER NOT NULL,
            edge_type TEXT NOT NULL,
            PRIMARY KEY (source_id, target_id, edge_type),
            FOREIGN KEY (source_id) REFERENCES symbols(id),
            FOREIGN KEY (target_id) REFERENCES symbols(id)
        );
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_sym_name ON symbols(symbol_name);
        CREATE INDEX IF NOT EXISTS idx_sym_file ON symbols(file_path);
        CREATE INDEX IF NOT EXISTS idx_call_source ON call_edges(source_id);
        CREATE INDEX IF NOT EXISTS idx_call_target ON call_edges(target_id);
    """)
    try:
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS symbols_fts USING fts5(
                symbol_name, docstring, code, file_path,
                tokenize='porter'
            )
        """)
    except sqlite3.OperationalError:
        pass
    conn.commit()


def purge_module(conn: sqlite3.Connection, module_root: str | Path) -> int:
    """Remove one module's symbols/edges before re-ingesting it."""
    pattern = str(Path(module_root).resolve()) + "/%"
    rows = conn.execute(
        "SELECT id FROM symbols WHERE file_path LIKE ?",
        (pattern,),
    ).fetchall()
    ids = [row[0] for row in rows]
    if not ids:
        return 0
    placeholders = ",".join("?" for _ in ids)
    conn.execute(
        f"DELETE FROM call_edges WHERE source_id IN ({placeholders}) "
        f"OR target_id IN ({placeholders})",
        ids + ids,
    )
    conn.execute(
        f"DELETE FROM symbols_fts WHERE rowid IN ({placeholders})",
        ids,
    )
    conn.execute(
        f"DELETE FROM symbols WHERE id IN ({placeholders})",
        ids,
    )
    conn.commit()
    return len(ids)
