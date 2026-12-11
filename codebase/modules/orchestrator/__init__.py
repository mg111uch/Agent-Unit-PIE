"""H59 durable experiment orchestrator (thin SQLite queue + subprocess).

Single persistence path (SQLite `data/orchestrator.db`), run_store for
provenance outcomes, one worker by default (≤3 of 4 cores, nice'd, at most
one heavy job), heartbeat→stale detection, dedupe on
(code version, config hash, manifests, seed), checkpoint/resume protocol.
The systemd unit ships disabled; enabling it is a human decision.
"""
from . import jobs, store, worker

__all__ = ["jobs", "store", "worker"]
