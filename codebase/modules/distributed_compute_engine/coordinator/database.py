"""SQLite persistence for the coordinator (standard library only)."""
from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS nodes (
    node_id TEXT PRIMARY KEY,
    token_hash TEXT NOT NULL UNIQUE,
    platform TEXT NOT NULL DEFAULT '',
    architecture TEXT NOT NULL DEFAULT '',
    cpu_cores INTEGER NOT NULL DEFAULT 0,
    ram_total_mb INTEGER NOT NULL DEFAULT 0,
    ram_available_mb INTEGER NOT NULL DEFAULT 0,
    cpu_load REAL,
    capabilities_json TEXT NOT NULL DEFAULT '[]',
    enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
    worker_status TEXT NOT NULL DEFAULT 'unknown',
    last_seen_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS jobs (
    job_id TEXT PRIMARY KEY,
    task_type TEXT NOT NULL,
    params_json TEXT NOT NULL,
    required_capabilities_json TEXT NOT NULL,
    required_memory_mb INTEGER NOT NULL,
    priority TEXT NOT NULL CHECK (priority IN ('low', 'normal', 'high')),
    target_node_id TEXT,
    status TEXT NOT NULL CHECK (status IN ('PENDING', 'LEASED', 'COMPLETED', 'FAILED')),
    attempts INTEGER NOT NULL DEFAULT 0,
    max_attempts INTEGER NOT NULL,
    assigned_node_id TEXT,
    lease_token_hash TEXT,
    lease_expires_at TEXT,
    timeout_seconds INTEGER NOT NULL DEFAULT 30,
    result_json TEXT,
    last_error TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    FOREIGN KEY (assigned_node_id) REFERENCES nodes(node_id)
);

CREATE INDEX IF NOT EXISTS idx_jobs_claim
    ON jobs(status, priority, created_at, job_id);
CREATE INDEX IF NOT EXISTS idx_jobs_node_active
    ON jobs(assigned_node_id, status);
"""


def connect(db_path: str | Path) -> sqlite3.Connection:
    """Open one explicit-transaction connection with safety pragmas."""
    con = sqlite3.connect(str(db_path), timeout=15.0, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA busy_timeout = 15000")
    return con


def init_db(db_path: str | Path) -> None:
    """Create the schema idempotently; enable WAL and foreign keys."""
    path = str(db_path)
    if path != ":memory:":
        Path(path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
    con = connect(db_path)
    try:
        con.execute("PRAGMA journal_mode = WAL")
        con.execute("PRAGMA foreign_keys = ON")
        con.executescript(SCHEMA)
    finally:
        con.close()
