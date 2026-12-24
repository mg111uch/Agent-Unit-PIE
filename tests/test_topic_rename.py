"""Kernel rename-node (2026-12-19): title-only rename preserves id/edges."""
from __future__ import annotations

import pytest

TOPIC = "_rename_test"
A = "RenameMe Alpha 2026"
B = "RenameMe Beta 2026"


@pytest.fixture()
def seeded():
    from argu_god.engine import topic_store as ts
    ts.hydrate(use_ro=True)
    meta = {"kind": "iteration_log"}
    ts.add_node(TOPIC, {"name": A, "side": "argument", "premise": "alpha premise",
                        "metadata": dict(meta), "type": "observation"}, force=True)
    ts.add_node(TOPIC, {"name": B, "side": "argument", "premise": "beta premise",
                        "metadata": dict(meta), "type": "observation"}, force=True)
    ts.add_edge(TOPIC, A, B, "supports")
    yield ts
    for name in (A, "Renamed Alpha 2026", B):
        n = ts.find_node(TOPIC, name)
        if n is not None:
            ts.delete_node(TOPIC, n.node_id)


def test_rename_preserves_id_and_edges(seeded):
    ts = seeded
    before = ts.find_node(TOPIC, A)
    assert before is not None
    res = ts.rename_node(TOPIC, A, "Renamed Alpha 2026")
    assert res["kind"] == "node_renamed" and res["node_id"] == before.node_id
    assert ts.find_node(TOPIC, A) is None
    after = ts.find_node(TOPIC, "Renamed Alpha 2026")
    assert after is not None and after.node_id == before.node_id
    nb = ts.neighbors(TOPIC, "Renamed Alpha 2026")
    rels = [e["relation"] for e in nb["out_edges"]]
    assert "supports" in rels


def test_rename_errors(seeded):
    from argu_god.engine.topic_store import TopicStoreError
    with pytest.raises(TopicStoreError):
        seeded.rename_node(TOPIC, "No Such Node", "Whatever")
    with pytest.raises(TopicStoreError):
        seeded.rename_node(TOPIC, A, B)  # target exists
