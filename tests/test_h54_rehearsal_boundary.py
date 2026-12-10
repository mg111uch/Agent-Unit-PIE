"""H54: rehearsal boundary map, cross-process harness, readiness split, Brief."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
sys.path.insert(0, str(ROOT / "scripts" / "ops"))

from modules.economy import readiness, rehearsal_map  # noqa: E402
from modules.economy import inbox  # noqa: E402


# --- O1 boundary map ------------------------------------------------------
def test_map_covers_all_16_steps_per_variant_and_names_every_stub():
    data = rehearsal_map.map()
    assert set(data["variants"]) == {"platform", "manual"}
    for rows in data["variants"].values():
        assert len(rows) == 16
        for row in rows:
            assert row["process"] and row["store"]
            if row["stub"]:
                assert row["does_not_prove"], row["step"]
    summary = data["summary"]
    assert summary["steps"] == 32
    assert summary["cross_process"] == 0  # in-process rehearsal today
    assert summary["stubbed"] > 0
    assert "boundary map" in rehearsal_map.render(data).lower()


def test_in_process_map_flags_money_and_outbox_stubs():
    flat = [s for rows in rehearsal_map.map()["variants"].values() for s in rows]
    by = {(s["step"], s["stub"]): s for s in flat}
    money = [s for s in flat if s["step"] == "payment"][0]
    outbox = [s for s in flat if s["step"] == "outbox"][0]
    assert "FireFlow authoritative ledger" in money["does_not_prove"]
    assert "outbox durability" in outbox["does_not_prove"]


# --- O8 readiness split ---------------------------------------------------
def _result(ok: bool = True) -> dict:
    return {"ok": ok, "finished_at": "2026-12-10T08:00:00+00:00",
            "summary": {"steps_passed": 26},
            "checks": [{"name": "teardown_ports_closed", "ok": ok}]}


def test_readiness_has_two_separate_rehearsal_items():
    r = readiness.compute(evidence={"rehearsal": {
        "finished_at": "2026-12-10T08:00:00+00:00",
        "variants": {"platform": {"ok": True}, "manual": {"ok": True}}},
        "cross_process": _result()})
    ids = {i["id"]: i for i in r["items"]}
    assert "rehearsal_inprocess" in ids and "rehearsal_cross_process" in ids
    assert ids["rehearsal_inprocess"]["status"] == "MET"
    assert ids["rehearsal_cross_process"]["status"] == "MET"
    assert "26 checks" in ids["rehearsal_cross_process"]["reason"]
    assert r["pilot_ready"] is False  # nothing auto-enabled


def test_missing_cross_process_is_unknown_with_reason_not_met_claim():
    r = readiness.compute(evidence={"rehearsal": {}, "cross_process": {}})
    item = [i for i in r["items"] if i["id"] == "rehearsal_cross_process"][0]
    assert item["status"] == "UNKNOWN"
    assert "not run" in item["reason"]


def test_failed_cross_process_is_not_met():
    r = readiness.compute(evidence={"cross_process": _result(ok=False)})
    item = [i for i in r["items"] if i["id"] == "rehearsal_cross_process"][0]
    assert item["status"] == "NOT_MET"
    assert "teardown_ports_closed" in item["reason"]


# --- State Brief fidelity -------------------------------------------------
def test_state_brief_exposes_fidelity_numbers():
    import state_brief
    sec = state_brief.sec_rehearsal()
    assert sec["fidelity"]["value"]["steps"] == 32
    assert "cross_process" in sec["fidelity"]["value"]
    assert sec["cross_process"]["value"]["checks"] >= 1
    assert any(s["does_not_prove"] for s in sec["stubs"]["value"])


# --- O7 guard + poller ack fix -------------------------------------------
def test_harness_refuses_non_scratch(tmp_path):
    import rehearsal_boundary
    assert rehearsal_boundary.main(["--root", str(tmp_path / "plain")]) == 2


def test_unknown_events_are_acked_so_the_outbox_drains(tmp_path):
    db = str(tmp_path / "economy.db")

    def fetcher(since=None, limit=100):
        return {"events": [{"id": "weird:1", "event_type": "not_known",
                            "payload": {}}], "count": 1}

    res = inbox.pull(fetcher, db_path=db)
    assert res["ignored"] == 1
    assert res["ignored_ids"] == ["weird:1"]
    assert inbox.stats(db_path=db)["ignored"] == 1


@pytest.mark.slow
def test_cross_process_rehearsal_passes_on_scratch(tmp_path):
    import rehearsal_boundary
    root = tmp_path / "h54_scratch"
    result = rehearsal_boundary.run(root)
    assert result["ok"] is True, [c for c in result["checks"] if not c["ok"]]
    assert result["summary"]["passed"] == result["summary"]["checks"]
    names = {c["name"] for c in result["checks"]}
    for required in ("agent_good_key_events_ok", "outbox_drained",
                     "kernel_marker_written", "capital_flow_signal_written",
                     "poller_replay_idempotent", "scope_violation_readonly_key",
                     "kill_switch_blocks_money", "ff_down_poller_fails_cleanly",
                     "outbox_survived_restart", "teardown_ports_closed"):
        assert required in names
    assert (root / "data" / "rehearsal" / "cross_process_result.json").is_file()
