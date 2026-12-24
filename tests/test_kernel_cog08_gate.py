"""K-COG-08: claim-strength ladder on topic writes + loud gate skips/errors."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOPIC = "_cog08_test"


@pytest.fixture()
def tsmod():
    from argu_god.engine import topic_store as ts
    ts.hydrate(use_ro=True)
    yield ts
    for node in list(ts.semantic_memory.nodes.values()):
        if getattr(node, "topic_id", None) == TOPIC:
            ts.delete_node(TOPIC, node.node_id)


def _meta(node):
    m = getattr(node, "metadata", None)
    return m if isinstance(m, dict) else {}


def test_claim_strength_downgraded_on_write(tsmod):
    res = tsmod.add_node(TOPIC, {
        "name": "Cog08 Claim Alpha", "side": "argument",
        "premise": "alpha cog08 premise",
        "metadata": {"claim_strength": "VALIDATED_OOS"}, "type": "argument"},
        force=True)
    assert res["kind"] == "node_added"
    node = tsmod.find_node(TOPIC, "Cog08 Claim Alpha")
    assert node is not None
    assert _meta(node).get("claim_strength_checked") == "HYPOTHESIS"


def test_chronology_gate_skip_is_recorded(tsmod):
    res = tsmod.add_node(TOPIC, {
        "name": "Cog08 Chrono Beta", "side": "argument",
        "premise": "beta cog08 premise",
        "metadata": {"kind": "iteration_log"}, "type": "observation"})
    assert res["kind"] == "node_added"
    assert any(str(w).startswith("gate_skipped_chronology_kind")
               for w in res.get("warnings", []))


def test_batch_dry_run_gate_preview(tmp_path, tsmod):
    spec = importlib.util.spec_from_file_location(
        "topic_ops_cog08", ROOT / "scripts/kernel/topic_ops.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    batch = {"topic": TOPIC, "nodes": [
        {"name": "Cog08 Dry Claim", "premise": "dry preview premise",
         "metadata": {"claim_strength": "VALIDATED_OOS"}},
        {"name": "Cog08 Dry Chrono", "premise": "dry chrono premise",
         "metadata": {"kind": "handout_log"}}],
        "edges": []}
    bf = tmp_path / "batch.json"
    bf.write_text(json.dumps(batch))

    class A:  # minimal args namespace
        file = str(bf)
        topic = TOPIC
        dry_run = True

    out = mod._run_batch(A())
    assert out[0]["kind"] == "batch_dry_run" and out[0]["ops"] == 2
    prev = {p["name"]: p for p in out[0]["gate_preview"]}
    assert prev["Cog08 Dry Claim"]["would_block"] is False
    assert prev["Cog08 Dry Claim"]["claim_strength_effective"] == "HYPOTHESIS"
    assert prev["Cog08 Dry Claim"]["gate_error"] is None
    assert prev["Cog08 Dry Chrono"]["gate_skipped"] == "chronology_kind:handout_log"
    # dry-run wrote nothing
    assert tsmod.find_node(TOPIC, "Cog08 Dry Claim") is None
