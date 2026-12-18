"""H81: D2 readiness packet — brief, checklist, form v2, warm import."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.economy import readiness, readiness_packet as rp  # noqa: E402


def _no_inputs(monkeypatch, tmp_path):
    monkeypatch.setenv("PIE_HUMAN_INPUTS", str(tmp_path / "absent.json"))
    monkeypatch.setenv("PIE_PILOT_CONFIG", str(tmp_path / "absent2.json"))


def test_counsel_brief_questions_only_within_3_pages():
    facts, pre = rp.load_policy_facts(), rp.load_preflight()
    text = rp.counsel_brief(facts, pre, "<!-- stamp -->")
    assert len(text.split()) <= 1350  # <= ~3 pages
    assert "no legal conclusions" in text
    assert "13 Nov 2026" in text and "13 May 2027" in text
    assert "to be confirmed" in text
    for group in ("Applicability", "Sender identification", "Records, retention, rights", "Commercial terms"):
        assert group in text
    banned = ["is compliant", "are compliant", "legally permitted",
              "we may send", "approved to send", "is lawful"]
    for b in banned:
        assert b not in text.lower(), b
    assert "Nothing has been sent" in text


def test_sender_checklist_covers_all_failed_items():
    pre = rp.load_preflight()
    text = rp.sender_checklist(pre, "<!-- stamp -->")
    st = rp.preflight_status(pre)
    assert len(st["failed"]) == 7
    for name in st["failed"]:
        assert name in text
    assert rp.PREFLIGHT_CMD in text
    assert "| human |" in text


def test_form_validation_both_ways(monkeypatch, tmp_path):
    _no_inputs(monkeypatch, tmp_path)
    good = {
        "sender_identity": "Acme Exports Pvt Ltd",
        "postal_address_line": "12 Industrial Estate Road, Kanpur 208022",
        "delivery_executors": ["Asha Verma"],
        "capacity_hours": "10h/week",
        "qc_promise": "checked twice, 48h turnaround",
        "refund_dispute_sentence": "50% refund below the agreed bar",
        "accepted_risks_reviewed": True,
        "hosting_choice": "manual",
    }
    v = rp.validate_human_inputs(good)
    assert v["valid"], v["errors"]
    assert v["cleaned"]["delivery_executors"] == ["Asha Verma"]
    # Real flip path: write the cleaned dict as the filled human_inputs file
    # (readiness maps delivery_executors->agents, qc_promise->qc_sla, ...).
    filled = tmp_path / "human_inputs.json"
    filled.write_text(json.dumps(v["cleaned"]))
    monkeypatch.setenv("PIE_HUMAN_INPUTS", str(filled))
    rep = readiness.compute()
    by_id = {i["id"]: i["status"] for i in rep["items"]}
    assert by_id["sender_identity"] == "MET"
    assert by_id["delivery_capacity"] == "MET"
    assert by_id["qc_thresholds"] == "MET"
    assert by_id["refund_policy"] == "MET"

    sentinel = dict(good, qc_promise="NEEDS-INPUT: counsel wording pending")
    v2 = rp.validate_human_inputs(sentinel)
    assert v2["valid"] and v2["needs_input"] == ["qc_promise"]
    assert "qc_promise" not in v2["cleaned"]
    filled.write_text(json.dumps(v2["cleaned"]))
    rep2 = readiness.compute()
    by2 = {i["id"]: i["status"] for i in rep2["items"]}
    assert by2["qc_thresholds"] == "UNKNOWN"  # sentinel never flips
    assert by2["sender_identity"] == "MET"

    bad = rp.validate_human_inputs(
        {"delivery_executors": "not-a-list", "capacity_hours": True,
         "accepted_risks_reviewed": "yes", "bogus_key": 1})
    assert not bad["valid"] and len(bad["errors"]) == 4


def test_form_examples_labelled_never_prefilled():
    text = rp.human_inputs_form("<!-- stamp -->")
    for f in rp.FORM_FIELDS:
        assert f["example"].startswith("EXAMPLE")
        assert f["key"] in text
    assert "NEEDS-INPUT" in text
    # the shipped template itself stays empty-valued
    tpl = json.loads((ROOT / "data/economy/human_inputs.template.json")
                     .read_text(encoding="utf-8"))
    for f in rp.FORM_FIELDS:
        assert tpl.get(f["key"]) in ("", [], False), f["key"]


WARM_CSV = (
    "company,role,how_known,introducer,relationship_strength,permission_note,provenance,channel,channel_type\n"
    "Bright Parts,ops head,met at meetup,,warm,agreed to a call,referral,in_person,in_person\n"
    "No Prov Co,owner,website,,warm,asked for quote,,email,email\n"
    "No Perm Co,manager,visit,,warm,,,phone,phone\n"
)


def test_warm_import_dry_run_rejects_and_writes_nothing(tmp_path):
    db = str(tmp_path / "warm.db")
    out = rp.import_warm_csv(WARM_CSV, dry_run=True, db_path=db)
    assert out["valid"] == 1 and len(out["rejected"]) == 2
    assert not Path(db).exists()
    reasons = " ".join(r for rej in out["rejected"] for r in rej["reasons"])
    assert "provenance" in reasons and "permission_note" in reasons
    out2 = rp.import_warm_csv(WARM_CSV, dry_run=False, db_path=db)
    assert len(out2["recorded"]) == 1


def test_walkthrough_shrinks_when_field_filled(monkeypatch, tmp_path):
    _no_inputs(monkeypatch, tmp_path)
    base = rp.walkthrough(readiness.compute(), "<!-- s -->")
    assert "**sender_identity**" in base
    filled = readiness.compute(evidence={"pilot_config": {
        "sender_identity": "Acme", "postal_address_line": "Kanpur"}})
    shrunk = rp.walkthrough(filled, "<!-- s -->")
    assert "**sender_identity**" not in shrunk
    assert "human-only" in shrunk  # remaining human steps still listed


def test_packet_freshness_stamp_and_regeneration(tmp_path):
    facts = rp.load_policy_facts()
    a = rp.generate(tmp_path / "a", facts=facts)
    b = rp.generate(tmp_path / "b", facts=facts)
    assert a["inputs_sha256"] == b["inputs_sha256"]
    assert (tmp_path / "a" / "counsel_brief.md").read_bytes() == \
        (tmp_path / "b" / "counsel_brief.md").read_bytes()
    changed = dict(facts, max_per_prospect_7d=99)
    c = rp.generate(tmp_path / "c", facts=changed)
    assert c["inputs_sha256"] != a["inputs_sha256"]
    assert "inputs-sha256:" in (tmp_path / "a" / "counsel_brief.md").read_text()


def test_preflight_rerun_scratch_live_unchanged():
    sys.path.insert(0, str(ROOT / "codebase"))
    from paths import fireflow  # noqa: WPS433
    if fireflow() is None:
        import pytest
        pytest.skip("FireFlow unresolved on this host")
    p = subprocess.run([sys.executable, "scripts/dev/scratch_preflight.py"],
                       cwd=str(ROOT), capture_output=True, text=True, timeout=300)
    assert p.returncode == 0, p.stdout[-500:] + p.stderr[-500:]
    rec = json.loads((ROOT / "generated_reports/scratch_preflight.json")
                     .read_text(encoding="utf-8"))
    assert rec["live_unchanged"] is True
    st = rp.preflight_status(rec)
    assert len(st["failed"]) == 7 and len(st["passed"]) == 3


def test_no_mode_tampering_in_packet_module():
    src = (ROOT / "codebase/modules/economy/readiness_packet.py").read_text()
    assert "OUTREACH_MODE=" not in src and "MONEY_MODE=" not in src
    assert "os.environ" not in src
    docs = rp.counsel_brief(rp.load_policy_facts(), rp.load_preflight(), "<!-- s -->")
    assert "Nothing has been sent" in docs
