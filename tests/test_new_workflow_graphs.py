"""Contract validation for the 2026-12-24 workflow graphs."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from development.contracts import validate_workflow  # noqa: E402

GRAPHS = ["logic_port", "pattern_lifecycle", "artifact_format",
          "runtime_debug", "data_refresh", "file_recovery"]


def test_new_graphs_are_valid_contracts():
    for name in GRAPHS:
        data = json.loads((ROOT / f"data/workflows/{name}.json").read_text())
        ok, errors = validate_workflow(data)
        assert ok, (name, errors)


def test_stock_analyser_dev_keeps_new_nodes():
    data = json.loads((ROOT / "data/workflows/stock_analyser_dev.json").read_text())
    ids = {n["id"] for n in data["nodes"]}
    assert {"pattern_catalog", "replay_ui_state", "blind_label"} <= ids
    assert "file_recovery.json" in data["meta"]["subgraphs"]
    # every edge endpoint exists
    for src, dst, _, _ in data["edges"]:
        assert src in ids and dst in ids, (src, dst)
