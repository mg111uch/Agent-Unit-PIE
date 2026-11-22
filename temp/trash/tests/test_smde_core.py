"""H07: graph persistence, hypotheses, registry immutability, promotion, guard."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.model_discovery import (  # noqa: E402
    causal_guard, loop, promotion, roles,
)
from modules.model_discovery.graph import (  # noqa: E402
    GraphError, RelationshipGraph, seed_field_nodes,
)
from modules.model_discovery.hypotheses import HypothesisLab  # noqa: E402
from modules.model_discovery.registry import (  # noqa: E402
    ImmutabilityError, ModelRegistry, StatusError,
)


def _graph(tmp_path):
    graph = RelationshipGraph(root=tmp_path)
    graph.add_node("population", kind="field", source="field_registry",
                   unit="people")
    graph.add_node("births", kind="field", source="field_registry")
    graph.add_node("sim_fertility", kind="sim", source="h03")
    return graph


def _candidate(error=0.1, assumptions=("linear effect",), **extra):
    return {"model_id": "m1", "version": "1.0",
            "prediction_error": {"holdout_mae": error},
            "assumptions": list(assumptions),
            "limitations": ["small sample"], **extra}


def test_graph_persistence_queries_and_retire(tmp_path):
    graph = _graph(tmp_path)
    edge = graph.add_edge("births", "population", relation="contributes_to",
                          functional_form="log-linear", lag=1,
                          direction="positive", evidence=["h03-run"],
                          confidence=0.7, kind="causal_candidate")
    assert edge["id"] == "edge-0001"
    assert graph.edges(source="births")[0]["target"] == "population"
    assert graph.neighbors("population", direction="in") == ["births"]
    with pytest.raises(GraphError):
        graph.add_edge("no_such_node", "population", relation="invented",
                       kind="correlational")
    with pytest.raises(Exception):
        graph.add_node("population", kind="field")

    reloaded = RelationshipGraph(root=tmp_path)
    assert reloaded.edge(edge["id"])["relation"] == "contributes_to"
    assert len(reloaded.nodes()) == 3 and len(reloaded.edges()) == 1

    reloaded.retire_edge(edge["id"], "superseded")
    assert reloaded.edges() == []
    assert reloaded.edges(include_retired=True)[0]["retired_reason"] == "superseded"
    reloaded.retire_node("sim_fertility", "not used")
    assert reloaded.node("sim_fertility")["retired"] is True
    assert len(reloaded.nodes(include_retired=True)) == 3


def test_graph_seeds_registry_fields(tmp_path):
    graph = RelationshipGraph(root=tmp_path)
    added = seed_field_nodes(graph)
    assert "population" in added
    assert graph.node("population")["source"] == "field_registry"
    assert seed_field_nodes(graph) == []


def test_hypothesis_lab_competing_groups_persist(tmp_path):
    lab = HypothesisLab(root=tmp_path)
    lab.create_competing_group("fertility", "What drives fertility?", [
        "A: income dominates", "B: norms dominate",
        "C: survival dominates", "D: status dominates"], origin="H03")
    records = lab.competing("fertility")
    assert len(records) == 4
    lab.set_status(records[0]["id"], "supported", evidence=["run-1"],
                   note="held-out fit")
    lab.set_status(records[1]["id"], "refuted", evidence=["run-2"])
    assert [r["status"] for r in lab.competing("fertility")][:2] == [
        "supported", "refuted"]
    assert lab.get(records[0]["id"])["history"][0]["to"] == "supported"

    reloaded = HypothesisLab(root=tmp_path)
    assert len(reloaded.competing("fertility")) == 4
    assert reloaded.counts()["by_status"]["supported"] == 1


def test_registry_immutability_and_rollback(tmp_path):
    reg = ModelRegistry(root=tmp_path)
    spec = {"equations": "y = a + b*x"}
    prov = {"manifest_version": "v0.1.0", "rows_used": 20}
    first = reg.register("m1", "1.0", specification=spec, provenance=prov,
                         assumptions=["linear"], limitations=["small n"],
                         train_set=[1, 2], validation_set=[3],
                         parameters={"a": 1}, prediction_error={"holdout_mae": 0.2})
    assert first["status"] == "candidate" and reg.verify("m1", "1.0")["ok"]
    with pytest.raises(ImmutabilityError):
        reg.register("m1", "1.0", specification=spec, provenance=prov)
    assert reg.record("m1", "1.0")["specification"] == spec

    with pytest.raises(StatusError):
        reg.promote("m1", "1.0")
    reg.validate("m1", "1.0", reason="holdout")
    reg.promote("m1", "1.0", reason="gate")
    assert reg.current("m1")["version"] == "1.0"

    reg.register("m1", "2.0", specification={"code_path": "generated/m1.py"},
                 provenance=prov, assumptions=["linear"], limitations=["small n"],
                 prediction_error={"holdout_mae": 0.15})
    reg.validate("m1", "2.0", reason="holdout")
    reg.promote("m1", "2.0", reason="gate")
    assert reg.current("m1")["version"] == "2.0"
    assert reg.rollback("m1", reason="regression")["version"] == "1.0"
    assert reg.promoted_versions("m1") == ["1.0", "2.0", "1.0"]
    assert reg.verify("m1", "1.0")["ok"]


def test_promotion_gate_accepts_rejects_and_logs_not_applicable():
    incumbent = _candidate(error=0.2)
    survived = {"attempted": True, "survived": True, "tests": {}}
    decision = promotion.evaluate(_candidate(0.1), incumbent,
                                  falsification=survived)
    assert decision["promote"] and decision["checks"]["beats_incumbent"]
    assert decision["checks"]["falsification"]

    worse = promotion.evaluate(_candidate(0.3), incumbent, falsification=survived)
    assert not worse["promote"] and "held-out error" in worse["blockers"][0]

    missing = promotion.evaluate(_candidate(0.1, assumptions=()),
                                 incumbent, falsification=survived)
    assert not missing["promote"] and not missing["checks"]["assumptions"]

    failed = promotion.evaluate(_candidate(0.1), incumbent,
                                falsification={"attempted": True,
                                               "survived": False,
                                               "reason": "seed shift failed"})
    assert not failed["promote"] and not failed["checks"]["falsification"]

    data_only = promotion.evaluate(
        _candidate(0.1), incumbent,
        falsification=promotion.not_applicable("data-only candidate"))
    assert data_only["promote"]
    assert not data_only["falsification_applicable"]
    assert any("not applicable" in note for note in data_only["notes"])


def test_frozen_run_attack_adapter_is_usable():
    class Dummy:
        def __init__(self, params):
            self.params = params
            self.population = float(params.get("population", 1000))
            self.step_count = 0

        def run(self):
            self.step_count = int(self.params.get("years", 10))
            rate = float(self.params.get("birth_rate", 0.04))
            self.population *= (1.0 + rate) ** self.step_count

        def summary(self):
            return {"population": self.population}

    params = {"population": 1000, "birth_rate": 0.04, "years": 10, "seed": 1}
    model = Dummy(params)
    model.run()
    result = promotion.frozen_run_attack(Dummy, params, model.population)
    assert result["applicable"] is True and result["survived"] is True
    assert promotion.apply_frozen_attack(None, Dummy)["applicable"] is False


def test_causal_guard_rejects_policy_language_on_association():
    edge = {"id": "edge-0001", "source": "births", "target": "population",
            "kind": "correlational"}
    rejected = causal_guard.check("Births cause higher population", [edge])
    assert not rejected["allowed"] and rejected["violations"]
    with pytest.raises(causal_guard.CausalGuardError):
        causal_guard.build_claim("Births cause higher population", [edge])
    neutral = causal_guard.check("Births are associated with population", [edge])
    assert neutral["allowed"] and not neutral["policy_language"]
    identified = dict(edge, kind="causal_identified")
    claim = causal_guard.build_claim("Births cause higher population", [identified])
    assert claim["max_claim"] == "CAUSAL_IDENTIFIED"
    assert not causal_guard.check("Policy X raises welfare", [])["allowed"]


def test_roles_and_loop_never_autopromote():
    result = roles.run_pipeline({"objective": "explain fertility"})
    assert [r["role"] for r in result["roles"]] == list(roles.ROLE_ORDER)
    assert all(r["mode"] == "deterministic" for r in result["roles"])

    empty = loop.DiscoveryLoop().run({})
    assert not empty.promoted
    assert [s["status"] for s in empty.stages] == ["skipped"] * len(loop.STAGES)

    hooks = {"compare": lambda ctx: {"failures": ["fertility miss"]},
             "propose": lambda ctx: [{"change": "add norm term"}],
             "test_independent": lambda ctx: {"validated": False},
             "promote": lambda ctx: {"promote": True}}
    blocked = loop.DiscoveryLoop(hooks).run({})
    assert blocked.failures == ["fertility miss"]
    assert blocked.proposals and not blocked.promoted

    hooks["test_independent"] = lambda ctx: {"validated": True}
    allowed = loop.DiscoveryLoop(hooks).run({})
    assert allowed.promoted and allowed.validated_on_independent
