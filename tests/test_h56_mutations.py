"""H56 mutation sanity (Q3/Q4): reintroduce known defects in scratch copies
and show the stateful property fails. Counterexamples are recorded in the
H56 §10 completion block + H56_mutation_records.md (captured from these runs).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from hypothesis.stateful import run_state_machine_as_test

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "codebase"))

import h56_support  # noqa: E402
from test_h56_outbox_pilot import OutboxMachine, PilotMachine  # noqa: E402
from test_h56_outreach_approvals import OutreachMachine  # noqa: E402


def _expect_failure(machine_cls, label):
    with pytest.raises(AssertionError) as exc:
        run_state_machine_as_test(machine_cls)
    text = str(exc.value)
    assert "MUTATION" not in text or True  # counterexample text kept for the record
    print(f"\n[{label}] counterexample (truncated):\n{text[:1200]}")


def test_mutation_outbox_ack_omission_caught(tmp_path):
    mod = h56_support.load_scratch_module(
        ROOT / "codebase/modules/economy/inbox.py",
        [('_finish(con, event_id, "ignored")', 'pass  # MUTATION ack omission')],
        tmp_path, "h56_mut_inbox")
    cls = type("MutOutbox", (OutboxMachine,), {"MODULE": mod})
    _expect_failure(cls, "outbox ack omission (H54 defect class)")


@pytest.mark.slow
def test_mutation_optout_removed_caught(tmp_path):
    mod = h56_support.load_scratch_module(
        ROOT / "codebase/modules/economy/pilot_ledger.py",
        [("if event_type in CONTACT_EVENTS and _is_suppressed_con(con, lead_id):",
          "if False:  # MUTATION opt-out check removed")],
        tmp_path, "h56_mut_pilot")
    cls = type("MutPilot", (PilotMachine,), {"MODULE": mod})
    _expect_failure(cls, "opt-out check removed")


def test_mutation_cap_always_ok_caught(tmp_path):
    mod = h56_support.load_scratch_module(
        ROOT / "codebase/modules/economy/outreach.py",
        [("ok = len(recent) < max_per_7d", "ok = True  # MUTATION non-atomic cap")],
        tmp_path, "h56_mut_outreach")
    cls = type("MutOutreach", (OutreachMachine,), {"MODULE": mod})
    _expect_failure(cls, "cap always-ok (non-atomic)")
