"""Read-only kernel graph API guards (no DB writes).

Run: conda run -n myenv python -m pytest tests/test_kernel_graph_api.py -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase" / "modules" / "graph_rag"))


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    import kernel_graph_api
    return TestClient(kernel_graph_api.app)


def test_graph_is_kernel_sourced_and_shaped(client):
    data = client.get("/graph").json()
    assert data["nodes"] and data["edges"]
    node = data["nodes"][0]
    assert {"id", "name", "type", "file_path", "content", "metadata"} <= set(node)
    assert json.loads(node["metadata"])["topic"] == "project_history"
    edge = data["edges"][0]
    assert {"id", "source_id", "target_id", "relationship_type"} <= set(edge)


def test_kind_filter_and_stats(client):
    data = client.get("/graph", params={"kinds": "iteration_log"}).json()
    assert data["nodes"]
    assert all(n["type"] == "iteration_log" for n in data["nodes"])
    stats = client.get("/stats").json()
    assert stats["source"].startswith("kernel.db")
    assert stats["total_nodes"] >= len(data["nodes"])


def test_search_and_local_page(client):
    assert client.get("/").status_code == 200
    hits = client.post("/nodes/search", json={"query": "Iteration"}).json()
    assert hits
    assert any(h["type"] == "iteration_log" for h in hits)
