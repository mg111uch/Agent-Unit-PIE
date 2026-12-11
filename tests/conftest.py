"""Shared test fixtures (H58/H59-era boilerplate, centralized 2026-12-10).

New test files should use these instead of re-implementing sys.path/env
setup: `tmp_data_root` (isolated PIE_DATA_ROOT), `clean_env` (PIE_* stripe
removed), `pie_root` (workspace root path).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "codebase", ROOT / "codebase" / "modules"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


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
