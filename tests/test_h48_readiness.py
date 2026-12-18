"""H48: computed G1 readiness flips with state, never invents a pass."""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.economy import readiness  # noqa: E402

NOW = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)


def _evidence(**over):
    base = {
        "decisions": {d: {"state": "CONFIRMED"}
                      for d in ("D2", "D3", "D5", "D10")},
        "pilot_config": {
            "preflight_ok": True,
            "sender_identity": "pilot@example.invalid",
            # H70: sender well-formedness also needs the postal line, and
            # capacity needs hours — evidence updated to the stricter rule.
            "postal_address_line": "1 Example Street",
            "capacity_hours": "10h/week",
            "agents": ["rehearsal_agent_a"],
            "qc_sla": 0.9,
            "refund_policy": "50% below 90%, 100% below 75%",
            "accepted_risks_reviewed": True,
            "hosting_mode": "manual",
        },
        "suites": {"suites_total": 25, "suites_fail": 0},
        "rehearsal": {
            "finished_at": NOW.isoformat(),
            "variants": {"platform": {"ok": True}, "manual": {"ok": True}},
        },
        "backup": {"off_machine": True},
    }
    base.update(over)
    return base


def _by_id(report, key):
    return next(i for i in report["items"] if i["id"] == key)


def test_all_prerequisites_met():
    report = readiness.compute(evidence=_evidence(), now=NOW)
    assert report["pilot_ready"] is True
    assert report["counts"]["MET"] == len(report["items"])
    assert report["counts"]["NOT_MET"] == 0


def test_toggle_legal_signoff_flips_readiness():
    ev = _evidence()
    ev["decisions"] = {**ev["decisions"], "D2": {"state": "OPEN"}}
    report = readiness.compute(evidence=ev, now=NOW)
    assert _by_id(report, "legal_signoff")["status"] == "NOT_MET"
    assert report["pilot_ready"] is False


def test_missing_state_is_unknown_not_met():
    report = readiness.compute(
        evidence={"decisions": {}, "pilot_config": {}, "suites": {},
                  "rehearsal": {}, "backup": {}}, now=NOW)
    assert report["counts"]["UNKNOWN"] >= 1
    assert report["pilot_ready"] is False


def test_rehearsal_must_be_recent_and_both_variants():
    ev = _evidence()
    ev["rehearsal"]["finished_at"] = (NOW - timedelta(days=9)).isoformat()
    assert _by_id(readiness.compute(evidence=ev, now=NOW),
                  "rehearsal_inprocess")["status"] == "NOT_MET"

    ev = _evidence()
    ev["rehearsal"]["variants"] = {"platform": {"ok": True}}
    assert _by_id(readiness.compute(evidence=ev, now=NOW),
                  "rehearsal_inprocess")["status"] == "NOT_MET"


def test_render_lists_every_item_with_a_reason():
    text = readiness.render(readiness.compute(evidence=_evidence(), now=NOW))
    assert "pilot_ready" not in text.split("**Pilot ready:**")[0]
    assert text.count("| MET |") >= 1
    assert "checklist only" in text
