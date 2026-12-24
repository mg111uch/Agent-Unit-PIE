"""Application factory and Uvicorn entry point.

Launch with ``uvicorn coordinator.main:app`` or ``python -m coordinator.main``.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Callable, Optional

from fastapi import FastAPI

from coordinator import __version__
from coordinator.api import router
from coordinator.config import Config, load_config, warn_if_unsafe_bind
from coordinator.database import init_db
from coordinator.services.jobs import JobsService
from coordinator.services.registry import RegistryService
from coordinator.services.scheduler import utc_now


def create_app(config: Optional[Config] = None,
               db_path: Optional[str | Path] = None,
               clock: Optional[Callable] = None) -> FastAPI:
    cfg = config or load_config()
    if db_path is not None:
        cfg = replace(cfg, database_path=str(db_path))
    init_db(cfg.database_path)
    warn_if_unsafe_bind(cfg)
    clock = clock or utc_now

    app = FastAPI(title="PIE DCE Coordinator", version=__version__)
    app.state.config = cfg
    app.state.db_path = cfg.database_path
    app.state.clock = clock
    app.state.registry = RegistryService(
        cfg.database_path, clock=clock,
        heartbeat_timeout_seconds=cfg.heartbeat_timeout_seconds)
    app.state.jobs = JobsService(
        cfg.database_path, clock=clock,
        lease_duration_seconds=cfg.lease_duration_seconds,
        heartbeat_timeout_seconds=cfg.heartbeat_timeout_seconds,
        min_available_memory_mb=cfg.min_available_memory_mb)
    app.include_router(router)
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=app.state.config.bind_host, port=app.state.config.port)
