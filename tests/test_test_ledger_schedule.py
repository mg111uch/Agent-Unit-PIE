"""Scheduled test-ledger pruning, policy docs, and proven slow demotions."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
from modules.orchestrator import jobs  # noqa: E402


def test_test_ledger_prune_job_type_spec():
    spec_t = jobs.JOB_TYPES["test-ledger-prune"]
    assert spec_t["description"]
    assert spec_t["argv"] == ["@PY@", "scripts/ops/test_ledger.py",
                              "prune", "--max-age-days", "90"]
    assert spec_t["resource_class"] == "light"
    assert spec_t["timeout_s"] == 300
    spec = jobs.build_spec("test-ledger-prune")
    assert spec["type"] == "test-ledger-prune"
    assert spec["args"] == spec_t["argv"]
    assert spec["resource_class"] == "light"
    assert spec["cores"] == 1 and spec["memory_mb"] == 512
    assert spec["heavy"] is False and spec["timeout_s"] == 300


def test_prune_systemd_units_disabled_by_default_and_wired():
    svc = (ROOT / "deploy/pie-test-ledger-prune.service").read_text(encoding="utf-8")
    tmr = (ROOT / "deploy/pie-test-ledger-prune.timer").read_text(encoding="utf-8")
    assert "Disabled by default" in svc
    assert "enable --now pie-test-ledger-prune.timer" in svc
    assert "orchestrator.py submit --type test-ledger-prune" in svc
    assert "orchestrator.py worker --once" in svc
    assert "User=pie" in svc and "WorkingDirectory=/srv/pie" in svc
    assert "Disabled by default" in tmr
    assert "OnCalendar=Sun 03:45:00" in tmr
    assert "Persistent=true" in tmr
    assert "RandomizedDelaySec=600" in tmr


def test_docs_and_policy_mention_ledger_prune_and_demotions():
    policy = (ROOT / "system_devpt_reports/sim_twn/DATA_POLICY.md").read_text(
        encoding="utf-8")
    for token in ("system_devpt_reports/sim_twn/test_ledger.json",
                  "test-ledger-prune", "prune", "never hand-edit"):
        assert token in policy, token
    readme = (ROOT / "system_devpt_reports/sim_twn/README.md").read_text(
        encoding="utf-8")
    for token in ("test_ledger.py", "test_ledger.json", "test_gate.py",
                  "test_ledger_status", "test_tier_ops.py",
                  "test-ledger-prune", "ci_local", "pytestmark = pytest.mark.slow"):
        assert token in readme, token
    handover = (ROOT / "HANDOVER.md").read_text(encoding="utf-8")
    for token in ("scripts/ops/test_ledger.py",
                  "system_devpt_reports/sim_twn/test_ledger.json",
                  "scripts/ops/test_gate.py", "test_ledger_status",
                  "ci_local", "scripts/dev/test_tier_ops.py slow",
                  "test-ledger-prune", "test_h85_audit.py", "test_ci_tiers.py"):
        assert token in handover, token


def test_tst03_rule_and_registry_doc_updated():
    reg = json.loads((ROOT / "system_devpt_reports/sim_twn/rules_registry.json"
                      ).read_text(encoding="utf-8"))
    rule = [r for r in reg["rules"] if r["id"] == "TST-03"][0]
    assert "test_tier_ops.py" in rule["text"]
    assert "retained policy" in rule["text"]
    assert "TST-03" in reg["rule_index"]
    doc = (ROOT / "system_devpt_reports/sim_twn/rules_registry.md").read_text(
        encoding="utf-8")
    assert "generated, do not hand-edit" in doc
    assert "| TST-03 |" in doc


def test_proven_slow_demotions_marked_and_criteria_recorded():
    for rel in ("tests/test_h85_audit.py", "tests/test_ci_tiers.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "pytestmark = pytest.mark.slow" in text, rel
    handover = (ROOT / "HANDOVER.md").read_text(encoding="utf-8")
    assert ">15s" in handover
    assert "not in `ci_local.FAST_TESTS`" in handover
    assert "32.2s" in handover and "17.1s" in handover
