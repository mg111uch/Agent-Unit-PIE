"""H56 machines (a) outbox/poller and (b) pilot ledger.

Why stateful (not unit tests): the H54 defect — ignored events never acked —
only appears when unknown events are pulled, redelivered and re-polled in
sequence; pilot-ledger opt-out/stage violations only appear after earlier
events change the state a later call sees. Reference models are plain dicts.
Rule links (H55 registry): (a) PR-10/C2-1/C2-2, INT-01 probe; (b) M-03/M-04.
The kernel publish step in (a) is stubbed with an in-memory marker store —
the machine owns the inbox state contract, event_adapter has its own tests.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

import hypothesis.strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule, run_state_machine_as_test

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "codebase"))

import h56_support  # noqa: E402,F401  (registers profiles)
from modules.economy import inbox, pilot_ledger  # noqa: E402


def _drain_check(mod, db, expected: dict, markers) -> None:
    """Three empty polls must converge every staged event to a terminal state."""
    for _ in range(3):
        mod.pull(lambda since=None, limit=100: {"events": []}, db_path=db)
    stats = mod.stats(db)
    want = Counter(expected.values())
    assert stats["new"] == 0, f"outbox did not drain: {stats}, expected {dict(want)}"
    assert stats["applied"] == want.get("applied", 0), stats
    assert stats["ignored"] == want.get("ignored", 0), stats
    assert stats["dead"] == want.get("dead", 0), stats
    assert len(markers.seen) == stats["applied"], "kernel markers must match applied exactly once"


class OutboxMachine(RuleBasedStateMachine):
    MODULE = inbox
    IDS = [f"ev-{i}" for i in range(6)]

    def __init__(self):
        super().__init__()
        self.mod = self.MODULE
        self.dir = Path(tempfile.mkdtemp(prefix="h56_outbox_"))
        self.db = str(self.dir / "inbox.db")
        self.markers = self.mod.MemoryMarkerStore()
        self.mod.set_marker_store(self.markers)
        self._restore = h56_support.install_fake_dispatch(self.mod)
        self.emitted, self.expected = {}, {}

    def teardown(self):
        self._restore()
        self.mod.set_marker_store(None)
        shutil.rmtree(self.dir, ignore_errors=True)

    # -- fetchers ------------------------------------------------------------
    def _pull(self, events=None, down=False):
        def fetch(since=None, limit=100):
            if down:
                raise ConnectionError("ff down")
            return {"events": list(events or [])}
        return self.mod.pull(fetch, db_path=self.db)

    def _emit(self, eid, ev_type, payload, terminal):
        ev = {"id": eid, "event_type": ev_type, "payload": payload}
        self.emitted[eid] = ev
        self.expected[eid] = terminal  # first emission wins (dedup on id)
        self._pull([ev])

    @rule(eid=st.sampled_from(IDS), amt=st.integers(0, 1000))
    def emit_valid(self, eid, amt):
        if eid not in self.emitted:
            self._emit(eid, "payment_settled", {"amt": amt}, "applied")

    @rule(eid=st.sampled_from(IDS), etype=st.sampled_from(["mystery", "heartbeat"]))
    def emit_unknown(self, eid, etype):
        if eid not in self.emitted:
            self._emit(eid, etype, {}, "ignored")

    @rule(eid=st.sampled_from(IDS))
    def emit_poison(self, eid):
        if eid not in self.emitted:
            self._emit(eid, "payment_settled", {"poison": True}, "dead")

    @rule()
    def emit_malformed(self):
        self._pull([{}, {"id": "", "event_type": "payment_settled", "payload": {}}])

    @rule()
    def redeliver_all(self):
        self._pull(list(self.emitted.values()))

    @rule()
    def poll_empty(self):
        self._pull([])

    @rule()
    def ff_down(self):
        try:
            self._pull(down=True)
        except ConnectionError:
            pass

    @invariant()
    def drained(self):
        _drain_check(self.mod, self.db, self.expected, self.markers)


class PilotMachine(RuleBasedStateMachine):
    MODULE = pilot_ledger
    FIXED_TS = "2026-01-01T00:00:00+00:00"
    KEYS = [f"k{i}" for i in range(6)]

    def __init__(self):
        super().__init__()
        self.mod = self.MODULE
        self.dir = Path(tempfile.mkdtemp(prefix="h56_pilot_"))
        self.db = str(self.dir / "pilot.db")
        self.leads = []
        for i in range(2):
            r = self.mod.record_lead(f"Co{i}", "meetup", "referral",
                                     db_path=self.db, lead_id=f"lead{i}")
            self.leads.append(r["lead_id"])
        self.recorded = {lid: [] for lid in self.leads}   # event types in order
        self.suppressed = {lid: False for lid in self.leads}
        self.keys = {}                                    # key -> signature

    def teardown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def _missing(self, lid, etype):
        needed = self.mod.PREDECESSOR.get(etype)
        seen = set()
        while needed and needed not in seen:
            if needed not in self.recorded[lid]:
                return needed
            seen.add(needed)
            needed = self.mod.PREDECESSOR.get(needed)
        return None

    def _expected(self, lid, etype, key, actor, sig):
        # Mirror record_event's check order exactly (see pilot_ledger.py).
        if etype in self.mod.HUMAN_ONLY and actor == "agent":
            return PermissionError
        if key in self.keys:
            return "ok" if self.keys[key] == sig else ValueError
        if etype in self.mod.CONTACT_EVENTS and self.suppressed[lid]:
            return PermissionError
        if self._missing(lid, etype):
            return ValueError
        return "ok"

    @rule(lid=st.sampled_from(["lead0", "lead1"]),
          etype=st.sampled_from(pilot_ledger.EVENT_TYPES),
          key=st.sampled_from(KEYS),
          actor=st.sampled_from(["human", "agent"]))
    def record(self, lid, etype, key, actor):
        payment = etype == "payment_received"
        sig = (lid, etype, 100 if payment else None)
        want = self._expected(lid, etype, key, actor, sig)
        try:
            self.mod.record_event(
                lid, etype, key, occurred_at=self.FIXED_TS, channel="email",
                amount_paise=100 if payment else None,
                reason="ref-1" if payment else "",
                actor={"actor_type": actor, "actor_id": "op"}, db_path=self.db)
            got = "ok"
        except (PermissionError, ValueError) as e:
            got = type(e)
        assert got is want or got == want, (
            f"{etype}/{key} actor={actor}: expected {want}, got {got}")
        if got == "ok" and key not in self.keys:
            self.keys[key] = sig
            self.recorded[lid].append(etype)
            if etype == "opt_out":
                self.suppressed[lid] = True

    @invariant()
    def model_matches_db(self):
        # events() orders by (recorded_at, event_key), not insertion order, so
        # compare multisets; the opt-out tail check uses the model's accepted
        # sequence (multiset equality ties the DB contents to that sequence).
        for lid in self.leads:
            types = [e["event_type"] for e in self.mod.events(lid, db_path=self.db)]
            assert Counter(types) == Counter(self.recorded[lid]), (
                lid, types, self.recorded[lid])
            assert self.mod.is_suppressed(lid, db_path=self.db) == self.suppressed[lid]
            if "opt_out" in self.recorded[lid]:
                tail = self.recorded[lid][self.recorded[lid].index("opt_out") + 1:]
                assert not [t for t in tail if t in self.mod.CONTACT_EVENTS], (
                    f"contact event accepted after opt-out: {tail}")


def test_outbox_state_machine():
    run_state_machine_as_test(OutboxMachine)


def test_pilot_ledger_state_machine():
    run_state_machine_as_test(PilotMachine)
