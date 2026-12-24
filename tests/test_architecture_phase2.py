"""Phase 2 increments: catalog generation, lazy DB handles, graph-derived tokens."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_catalog_generation_bumps(tmp_path):
    from kernel.persistence.db import KernelDB
    db = KernelDB(tmp_path / "k.db")
    assert db.catalog_generation() == 0  # ro read on fresh file: no table yet -> 0? conn inits
    assert db.bump_catalog_generation() == 1
    assert db.bump_catalog_generation() == 2
    assert KernelDB(tmp_path / "k.db", read_only=True).catalog_generation() == 2


def test_kerneldb_lazy_until_first_use(tmp_path):
    from kernel.persistence.db import KernelDB
    target = tmp_path / "sub" / "k.db"
    db = KernelDB(target)
    assert not target.exists()  # construction must not touch filesystem/DB
    _ = db.conn  # first use: creates + initializes
    assert target.exists()


def test_messagestore_lazy_until_first_use(tmp_path):
    from agent_core.message_store import MessageStore
    target = tmp_path / "logs" / "agent_sessions.db"
    store = MessageStore(str(target))
    assert not target.exists()
    store.create_session("s1")
    assert target.exists()


def test_edge_tokens_derived_from_graph(tmp_data_root):
    from agent_core.server.council_routes import EDGE_TOKENS
    doc = json.loads((ROOT / "data/workflows/council_cycle.json").read_text())
    expected = {}
    for e in doc["edges"]:
        expected.setdefault((e[0], e[1]), e[2])
    assert EDGE_TOKENS == expected
    assert EDGE_TOKENS[("h_author", "author_fallback")] == "output_limit"
    assert EDGE_TOKENS[("blind_reviews", "blind_reviews")] == "more_blind"
