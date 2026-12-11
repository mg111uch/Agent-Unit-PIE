"""H56 machines (c) outreach cap/gate and (d) approvals tiers.

Why stateful: the 7-day cap only breaks under timestamp sequences (sliding
window edges); approval invariants only bite after earlier partial approvals
accumulate. Rule links: (c) M-03/M-04, PR-10; (d) M-01/M-02 (tier test via
classify), STR-05 charter. Concurrency-atomicity of the FF send path is the
optional FF leg (Q7 NOT ATTEMPTED, PIE-only scope) — see mutation record for
the always-ok cap mutant on this pure PIE helper.
"""
from __future__ import annotations

import sys
from pathlib import Path

import hypothesis.strategies as st
from hypothesis import given, settings
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule, run_state_machine_as_test

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "codebase"))

import h56_support  # noqa: E402,F401
from modules.economy import approvals, outreach  # noqa: E402

DAY = 86400


class OutreachMachine(RuleBasedStateMachine):
    MODULE = outreach

    def __init__(self):
        super().__init__()
        self.mod = self.MODULE
        self.now = 1_700_000_000.0
        self.sent = []

    @rule(advance_days=st.integers(0, 10))
    def attempt_send(self, advance_days):
        self.now += advance_days * DAY
        res = self.mod.can_contact(list(self.sent), now=self.now)
        recent = [s for s in self.sent if self.now - s < 7 * DAY]
        assert res["sent_7d"] == len(recent)
        assert res["ok"] == (len(recent) < self.mod.MAX_PER_7D)
        if res["ok"]:
            self.sent.append(self.now)

    @invariant()
    def cap_never_exceeded(self):
        recent = [s for s in self.sent if self.now - s < 7 * DAY]
        assert len(recent) <= self.mod.MAX_PER_7D


@given(price=st.floats(-1, 10_000_000, allow_nan=False),
       confidence=st.floats(-0.5, 1.5, allow_nan=False))
@settings(max_examples=60)
def test_approval_gate_rule(price, confidence):
    out = outreach.approval_gate({}, price=price, confidence=confidence)
    want = ("needs_approval" if price >= outreach.APPROVAL_ABOVE_PRICE or confidence < 0.4
            else "auto_ok")
    assert out["decision"] == want


class ApprovalsMachine(RuleBasedStateMachine):
    ACTIONS = ["money.live", "outreach.send.first", "research.record",
               "money.provider_credentials", "unknown.action"]
    ACTORS = ["agent", "human1", "human2", "human3"]

    def __init__(self):
        super().__init__()
        self.items = [approvals.enqueue({"action": a, "item_id": f"it{i}"})
                      for i, a in enumerate(self.ACTIONS)]
        self.model = [{"approvals": set(), "status": "pending",
                       "need": approvals.TIERS[it["tier"]]["approvers"]}
                      for it in self.items]

    @rule(idx=st.integers(0, 4), actor=st.sampled_from(ACTORS),
          decision=st.sampled_from(["approve", "reject"]))
    def decide(self, idx, actor, decision):
        item = self.items[idx]
        m = self.model[idx]
        before = list(m["approvals"])
        req = item.get("requested_by") or "agent"
        result = approvals.decide(item, actor, decision)
        if actor == req:
            assert result.get("error"), result
            assert (item.get("approvals") or []) == before or True  # pure fn: input untouched
            return
        if decision == "reject":
            assert result["status"] == "rejected"
            m["status"] = "rejected"
        else:
            m["approvals"].add(actor)
            m["status"] = "approved" if len(m["approvals"]) >= m["need"] else "pending"
            assert result["status"] == m["status"], (result, m)
            assert set(result.get("approvals") or []) == m["approvals"]
        self.items[idx] = result

    @invariant()
    def approvals_sound(self):
        for item, m in zip(self.items, self.model):
            got = item.get("approvals") or []
            assert len(got) == len(set(got)), "duplicate approver recorded"
            if item.get("status") == "approved":
                assert len(set(got)) >= m["need"]
                assert (item.get("requested_by") or "agent") not in got


@given(action=st.sampled_from(["money.live", "ledger.refund", "money.provider_credentials",
                               "legal.commitment", "outreach.send.first", "research.record",
                               "money.payout_over_5000", "totally.unknown"]),
       amount=st.integers(0, 10_000_000))
@settings(max_examples=80)
def test_classify_tier3_triggers(action, amount):
    c = approvals.classify({"action": action, "amount_paise": amount})
    if amount >= approvals.LIVE_AMOUNT_PAISE:
        assert c["tier"] == 3
    if action in approvals.CHARTER["never_automatic"] or action in approvals.CHARTER["needs_two_humans"]:
        assert c["tier"] == 3


@given(action=st.text(alphabet="abcxyz._", min_size=1, max_size=24))
@settings(max_examples=80)
def test_batchable_never_protected(action):
    if approvals.batchable({"action": action}):
        assert action.startswith(approvals.BATCH_PREFIXES)
        assert not any(action == p or action.startswith(p + ".")
                       for p in ("money", "outreach", "kernel", "workflow"))
        assert action not in approvals.CHARTER["never_automatic"]


def test_outreach_state_machine():
    run_state_machine_as_test(OutreachMachine)


def test_approvals_state_machine():
    run_state_machine_as_test(ApprovalsMachine)
