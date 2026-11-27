"""H15 governance guards: envelope, null baseline, coord reachability, harness."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.economy import pie_protocol  # noqa: E402
from modules.simulators.popula_dyn.ext import packs, registry, transformation  # noqa: E402
from modules.simulators.popula_dyn.ext.governance import (  # noqa: E402
    AgentGovernorHook, ExploitGovernor, HumanApprovalStub, NullGovernor,
    OptimizerGovernor, RuleGovernor, actions, coordination_reachability,
    evaluate, evaluation_record, governed_run, make_action,
    validate_action)


def _cfg(horizon: int = 15):
    cfg = packs.build("urban")[0]
    cfg["horizon_years"] = int(horizon)
    cfg["record_every_years"] = 5
    return cfg


def test_envelope_reuses_h13_schema():
    assert actions.REQUIRED_FIELDS == pie_protocol.PROPOSAL_KEYS
    action = make_action("test", "set_budget", 100.0,
                         expected_outcome={"policy": {"allocation": {
                             "futuristic": 1.0}}})
    assert validate_action(action)["ok"]
    assert validate_action(action)["missing"] == []
    broken = {k: v for k, v in action.items() if k != "risk"}
    assert "risk" in validate_action(broken)["missing"]
    assert "no signature field" in actions.FIELD_NOTE


def test_null_governor_reproduces_baseline():
    cfg = _cfg()
    baseline = transformation.TransformationModel(
        cfg, policy="balanced").run()
    null = governed_run(NullGovernor(), cfg, horizon=15)
    assert np.isclose(baseline["final_multiple"][0],
                      null["final_multiple"][0])
    assert np.array_equal(baseline["population_trajectory"],
                          null["population_trajectory"])
    assert null["governance"]["active"] is False


def test_rule_archetypes_produce_valid_actions():
    cfg = _cfg(10)
    for name in ("planner", "market", "mixed"):
        result = governed_run(RuleGovernor(name), cfg, horizon=10)
        gov = result["governance"]
        assert gov["decisions"][0]["applied"] == 1
        action = gov["decisions"][0]["records"][0]
        assert action["valid"] and not action["budget_violation"]
        policy = gov["policy"]
        assert policy["upgrade_share"] + policy["new_futuristic_share"] > 0


def test_optimizer_uses_internal_model_with_mismatch():
    cfg = _cfg(10)
    result = governed_run(OptimizerGovernor(mismatch=0.2, horizon=10),
                          cfg, horizon=10)
    record = result["governance"]["decisions"][0]["records"][0]
    assert record["valid"]
    outcome = result["governance"]["decisions"][0]["policy"]
    assert outcome


def test_coordination_reachable_under_weak_state():
    report = coordination_reachability(_cfg(20), n=8)
    assert report["reachable"] is True
    assert report["coordination"]["best_share"] >= report["target_share"]


def test_exploiting_governor_is_flagged():
    report = evaluate(lambda: ExploitGovernor(), _cfg(12), horizon=12)
    assert "envelope_violation" in report["exploit_flags"]
    assert report["label"] == "MECHANISTIC_SCENARIO"


def test_human_approval_stub(tmp_path):
    action = make_action("test", "set_budget", 1e9, risk="high")
    stub = HumanApprovalStub()
    assert stub.check(action, 1.0, 1.0)["approved"] is False
    path = tmp_path / "approval.json"
    path.write_text('{"approved": true, "proposal_id": "%s"}'
                    % action["proposal_id"])
    assert HumanApprovalStub(path).check(action, 1.0, 1.0)["approved"] is True


def test_agent_hook_disabled_by_default():
    hook = AgentGovernorHook()
    obs = NullGovernor().observe({"year": 0, "output": 1.0})
    assert hook.act(obs, hook.rng) == []


def test_evaluation_record_is_fiscal_ready():
    record = evaluation_record(evaluate(lambda: NullGovernor(), _cfg(12),
                                        horizon=12))
    assert {"run_id", "policy_id", "source", "cost", "benefit", "welfare",
            "passed", "code_version"} <= set(record)
    assert isinstance(record["passed"], bool)
    assert record["source"] == "sim.governance"


def test_governance_registry_entries_are_unsourced():
    params = registry.parameters()
    gov = {k: v for k, v in params.items() if v.get("kind") == "governance"}
    assert len(gov) >= 14
    assert all(v["source"] == "unsourced" for v in gov.values())
