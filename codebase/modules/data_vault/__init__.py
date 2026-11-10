"""SMDE data vault: immutable raw sources, append-only observations (H02).

Public surface:
    VaultStore.ensure / register_raw / append / verify_source / latest
    ingest.ingest_all
    api.get / series / coverage / manifest_version
    export.anchor_rows / city_state_fields
"""
from __future__ import annotations

from modules.data_vault.api import (  # noqa: F401
    coverage,
    get,
    manifest_version,
    series,
)
from modules.data_vault.store import VaultStore  # noqa: F401

__all__ = ["VaultStore", "get", "series", "coverage", "manifest_version"]
