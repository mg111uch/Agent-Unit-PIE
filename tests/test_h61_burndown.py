"""H61 burn-down: 15 new closure probes + negative controls (a check that
cannot fail does not count)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
import closure_checks as cc  # noqa: E402

NEW15 = ["REV-02", "REV-03", "KRN-08", "SIM-01", "TWN-01", "DBT-01", "FIN-03",
         "FIN-05", "FIN-08", "INT-03", "INT-05", "REV-04", "REV-07", "DUR-01",
         "STR-01"]
EXPECTED_PARTIAL = {"SIM-01"}  # TWN-01 flipped VERIFIED in H74 (kanpur 3 cited rows)


def test_all_15_probes_run_no_failed():
    out = cc.run_all()
    for cid in NEW15:
        assert cid in out, cid
        assert out[cid]["status"] in ("VERIFIED", "PARTIAL"), (cid, out[cid])
    partial = {c for c in NEW15 if out[c]["status"] == "PARTIAL"}
    assert partial == EXPECTED_PARTIAL, partial


def test_negative_graph_instruction_detector():
    bad = "Add new topics in modules/argu_god/topics/<t>/graph.json by hand\n"
    assert cc._bad_graph_instruction(bad) is True
    good = "Never hand-edit `graph.json` — it is a derived view\n"
    assert cc._bad_graph_instruction(good) is False
    assert cc.dbt01_graph_instruction()["status"] == "VERIFIED"


def test_negative_live_copy_detector():
    assert cc._bad_live_copy("shutil.copyfile('kernel.db', 'tmp.db')\n") is True
    assert cc._bad_live_copy("p.with_name('kernel.db-wal').unlink()\n") is True
    assert cc._bad_live_copy("s.backup(d)  # online backup API\n") is False
    assert cc.dur01_no_live_copy()["status"] == "VERIFIED"


def test_negative_gem_detector():
    assert cc._gem_ok([]) is False
    assert cc._gem_ok([{"bid_number": "XX"}]) is False
    assert cc._gem_ok([{"bid_number": "B1"}]) is True
    assert cc.rev02_gem_import()["status"] == "VERIFIED"


def test_negative_twn_entry_detector():
    assert cc._twn_entry_ok({"source": "s", "url": "u", "license": "l"}) is True
    assert cc._twn_entry_ok({"source": "s", "license": "l"}) is False
    r = cc.twn01_twin_coverage()
    # H74: kanpur reached 3 cited rows (power_supply_hours ingested) -> VERIFIED.
    assert r["status"] == "VERIFIED" and "kanpur" in r["evidence"]


def test_negative_economic_count_detector():
    assert cc._economic_tool_count("def economic_a(x):\ndef other(x):\n") == 1
    assert cc.int05_economic_tools()["status"] == "VERIFIED"


def test_negative_freeze_manifest_detector():
    mod = cc._load_mod("scripts/ops/freeze_manifest.py", "h61_freeze_neg")
    diff = mod.check({"files": {"bogus_frozen.py": "0" * 64}})
    assert "bogus_frozen.py" in diff["missing"]
    assert cc.str01_freeze_enforced()["status"] == "VERIFIED"


def test_behavioral_probes_verified():
    for fn in (cc.rev03_delivery, cc.rev04_qc, cc.krn08_episodic_persisted,
               cc.int03_cli_contract, cc.rev07_portal):
        assert fn()["status"] == "VERIFIED", fn.__name__


def test_ff_static_probes_verified_or_partial_never_failed():
    for fn in (cc.fin03_tax_invoice, cc.fin05_reconciliation, cc.fin08_state_triggers):
        assert fn()["status"] in ("VERIFIED", "PARTIAL"), fn.__name__
