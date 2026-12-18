"""Shared test fixtures (H58/H59-era boilerplate, centralized 2026-12-10).

New test files should use these instead of re-implementing sys.path/env
setup: `tmp_data_root` (isolated PIE_DATA_ROOT), `clean_env` (PIE_* stripe
removed), `pie_root` (workspace root path).

H65 live-store guard (autouse `_live_store_guard`):
Every test runs with `sqlite3.connect` wrapped. Opening a *mutable* live
store (anything under workspace `data/`, e.g. economy.db, kernel.db) fails
the test with the path, unless the test is allow-listed read-only (marker
`live_read` or an entry in `_ALLOW_READONLY` below, each justified) — in
which case the handle is forced `mode=ro`. Reference/input stores that
tests only read (country_accounts.db, city_layer.db, bhav_copy.db,
atlas code_rag.db) are always force-converted to read-only handles.
The pre-opened kernel_db singleton connection is swapped per test to a
scratch DB (or a read-only live handle when allow-listed) so writes
through it cannot reach the live kernel.db either.
Fix the test (tmp db_path / PIE_DATA_ROOT), not the guard — see H65 §4.1.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "codebase", ROOT / "codebase" / "modules"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

LIVE_DATA = (ROOT / "data").resolve()
CODE_RAG = (ROOT / "atlas_output" / "code_rag.db").resolve()
# Read-only by intent: sim input/reference data. Guard enforces mode=ro.
REFERENCE_STORES = {"country_accounts.db", "city_layer.db", "bhav_copy.db"}
# Justified read-only access to mutable live stores, keyed by test-file
# basename. Each entry was enumerated by the H65 store-touch audit.
_ALLOW_READONLY = {
    # H55/H61 meta-guards audit the LIVE economy.db schema (unit detector,
    # closure probes). Connects are mode=ro in audit; guard enforces it.
    "test_h55_rules_registry.py": "H55 meta-guard reads live economy.db schema (ro)",
    "test_h55_closures.py": "H55 closure probes read live economy.db (ro)",
    "test_h61_burndown.py": "H61 burn-down probes read live economy.db (ro)",
    # H71 burn-down II: the 17 new closure probes + brief burndown audit
    # read live stores (economy.db via pre-existing probes, audit_log,
    # kernel.db pragmas on scratch) — guard forces mode=ro handles.
    "test_h71_nonvacuity.py": "H71 closure probes read live stores (ro, guard-enforced)",
    # Kernel graph API is read-only by design; tests read the real graph.
    "test_kernel_graph_api.py": "kernel graph API reads live kernel.db (ro)",
}


def _is_live(path: Path) -> bool:
    return path == CODE_RAG or LIVE_DATA in path.parents


def _resolve(database):
    """(resolved path, was-uri-ro) or None for :memory:/empty."""
    s = str(database)
    if s in ("", ":memory:"):
        return None
    uri_ro = "mode=ro" in s
    if s.startswith("file:"):
        s = s[5:].split("?", 1)[0]
    try:
        return Path(s).resolve(), uri_ro
    except (OSError, RuntimeError):
        return None


def _swap_kernel_singleton(tmp_path: Path, read_only: bool):
    """Swap kernel_db's pre-opened live connection for this test."""
    mod = sys.modules.get("kernel.persistence.db")
    inst = getattr(mod, "kernel_db", None) if mod else None
    if inst is None:
        return None
    try:
        cur = Path(inst.db_path).resolve()
    except (OSError, RuntimeError, TypeError):
        return None
    if not _is_live(cur):
        return None
    orig_conn, orig_path = inst._conn, inst.db_path
    if read_only:
        conn = sqlite3.connect(f"file:{cur}?mode=ro", uri=True,
                               check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA query_only=ON")
        except sqlite3.Error:
            pass
        inst._conn, inst.db_path = conn, cur
    else:
        inst.db_path = tmp_path / "kernel_guard.db"
        inst._conn = None
        _ = inst.conn  # opens scratch connection (guard allows: not live)
        inst._init_db()

    def _restore():
        try:
            inst._conn.close()
        except Exception:  # noqa: BLE001 - restore must not mask test result
            pass
        inst._conn, inst.db_path = orig_conn, orig_path

    return _restore


@pytest.fixture(autouse=True)
def _live_store_guard(request, monkeypatch, tmp_path_factory):
    nodeid = request.node.nodeid
    allowed = (
        request.node.get_closest_marker("live_read") is not None
        or Path(nodeid.split("::")[0]).name in _ALLOW_READONLY
    )
    real_connect = sqlite3.connect

    def guarded(database, *a, **kw):
        info = _resolve(database)
        if info is None:
            return real_connect(database, *a, **kw)
        path, uri_ro = info
        if not _is_live(path):
            return real_connect(database, *a, **kw)
        if path.name in REFERENCE_STORES or path == CODE_RAG or allowed:
            if uri_ro:
                return real_connect(database, *a, **kw)
            kw2 = dict(kw)
            kw2["uri"] = True
            return real_connect(f"file:{path}?mode=ro", *a, **kw2)
        raise AssertionError(
            f"H65 guard: test {nodeid} tried to open live store {path}. "
            "Tests must use a tmp db_path / PIE_DATA_ROOT (see tmp_data_root "
            "fixture), or be allow-listed read-only with justification "
            "(live_read marker / conftest _ALLOW_READONLY).")

    # Pre-import the kernel singleton BEFORE patching: its __init__ opens
    # kernel.db at import time (pre-existing import behavior, audited as
    # the import-time residual). Without this, a test that first imports
    # kernel.persistence.db mid-test would hit the guard during __init__.
    if "kernel.persistence.db" not in sys.modules:
        try:
            import kernel.persistence.db  # noqa: F401
        except Exception:  # noqa: BLE001 - guard still applies to connects
            pass
    monkeypatch.setattr(sqlite3, "connect", guarded)
    # Scratch lives OUTSIDE the test's tmp_path (tmp_path_factory sibling
    # dir): tests that scan tmp_path (e.g. vault manual.scan) must not
    # see kernel_guard.db/-wal/-shm as stray drop files (H65 reaudit).
    restore = _swap_kernel_singleton(tmp_path_factory.mktemp("h65_guard"),
                                     allowed)
    yield
    if restore is not None:
        restore()


@pytest.fixture()
def pie_root() -> Path:
    return ROOT


@pytest.fixture()
def tmp_data_root(tmp_path, monkeypatch) -> Path:
    """Isolated PIE_DATA_ROOT for scratch DBs/run stores."""
    monkeypatch.setenv("PIE_DATA_ROOT", str(tmp_path))
    return tmp_path


@pytest.fixture()
def clean_env(monkeypatch):
    """Strip PIE_* regime env vars so stamp/version sources are deterministic."""
    for k in ("PIE_FEE_POLICY_VERSION", "PIE_OFFER_TEMPLATE_VERSION", "PIE_APP_COMMIT"):
        monkeypatch.delenv(k, raising=False)
    return monkeypatch
