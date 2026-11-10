"""H05 data fetchers: one module per source, common `SourceSpec` interface."""
from modules.data_vault.fetchers.base import SourceSpec, fetch, log_conflict, read_fetch_log

__all__ = ["SourceSpec", "fetch", "log_conflict", "read_fetch_log"]
