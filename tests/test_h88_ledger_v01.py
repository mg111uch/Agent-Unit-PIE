"""H88: ledger v0.1 columns, R-10/11/12 outcomes, reconciliation verdict,
no-engine-change pins, no-named-tech/feasibility scan."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "data/reports/must_be_true_ledger.json"
MD = ROOT / "system_devpt_reports/sim_twn/must_be_true_ledger.md"
MODEL_CITY_SHA = "ab6be206b8590eec5e9ff7a4bebc319e9991a1b1bba83082b27aed83853013b3"
REGISTRY_SHA = "d317680d83c6d79f367e5d458e814c9d31fe16b49c1ce8c120beaf4e40e490b2"


def _doc():
    return json.loads(LEDGER.read_text(encoding="utf-8"))


def test_v01_columns_present_and_ranking():
    doc = _doc()
    assert doc["schema"] == "must_be_true_ledger/1.1" and doc["version"] == "v0.1"
    for r in doc["rows"]:
        assert r.get("sensitivity"), r["id"]
        assert r.get("source_status"), r["id"]
    # unsourced rows rank below sourced rows (88-4)
    rank = {"DERIVED": 0, "UNSOURCED": 1, "NOT AVAILABLE": 2}
    seq = [rank[r["status"]] for r in doc["rows"]]
    assert seq == sorted(seq)
    r09 = next(r for r in doc["rows"] if r["id"] == "R-09")
    assert r09["source_status"].startswith("unsourced")
    assert r09["sensitivity"].startswith("fragile")


def test_r10_r11_r12_not_available_with_builds():
    doc = _doc()
    by_id = {r["id"]: r for r in doc["rows"]}
    for rid in ("R-10", "R-11", "R-12"):
        r = by_id[rid]
        assert r["status"] == "NOT AVAILABLE" and r["run_needed"], rid
        assert r["required"]["100x"] is None and r["required"]["1000x"] is None
    # R-11 observed now measured (context), required still absent.
    assert by_id["R-11"]["observed"]["value"] is not None
    # R-12 cites the governance artefact.
    assert any(a["path"].endswith("governance.json")
               for a in by_id["R-12"]["source_artefacts"])


def test_reconciliation_unattributed_and_config_exonerated():
    doc = _doc()
    rec = doc["reconciliation"]
    assert rec["verdict"].startswith("UNATTRIBUTED")
    for name, v in rec["variants"].items():
        assert v["dual1000"] == 0 and v["dual100"] == 0, name
    # A (archived config) identical to B (current): productivity/resources
    # keys exonerated on the current engine.
    assert rec["variants"]["A_archived_s7"]["max_multiple"] == \
        rec["variants"]["B_current_s7"]["max_multiple"]
    raw = json.loads((ROOT / "data/reports/h88_reconciliation.json").read_text())
    assert any(r["variant"] == "S_A_archived_s7_n2048_s0" and r["max_multiple"] < 100
               for r in raw["sensitivity"])


def test_replay_regenerates_byte_identical():
    out = subprocess.run(
        [sys.executable, "scripts/dev/h88_replay.py", "--check"],
        cwd=ROOT, capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stdout + out.stderr
    out2 = subprocess.run(
        [sys.executable, "scripts/dev/must_be_true_ledger.py", "--check"],
        cwd=ROOT, capture_output=True, text=True, timeout=300)
    assert out2.returncode == 0, out2.stdout + out2.stderr


def test_no_engine_or_registry_change():
    mc = hashlib.sha256(
        (ROOT / "codebase/modules/simulators/popula_dyn/ext/params/model_city.json"
         ).read_bytes()).hexdigest()
    rg = hashlib.sha256(
        (ROOT / "codebase/modules/simulators/popula_dyn/ext/params/registry.json"
         ).read_bytes()).hexdigest()
    assert mc == MODEL_CITY_SHA
    assert rg == REGISTRY_SHA


def test_no_feasibility_claims_or_named_tech():
    md = MD.read_text(encoding="utf-8")
    low = md.lower()
    # 'feasib*' may appear only inside the mandatory framing negation.
    for i, line in enumerate(md.splitlines()):
        if "feasib" in line.lower():
            assert "not" in line.lower(), (i + 1, line)
    for banned in ("will achieve", "guaranteed to", "proven feasible",
                   "commercially viable", "ready to deploy"):
        assert banned not in low, banned
    doc = _doc()
    assert "not forecasts, not feasibility claims" in doc["framing"]


def test_gate_stamp_beside_ledger():
    doc = _doc()
    gs = doc["pace"]["gate_stamp"]
    assert gs["passed"] == "3/11"
    assert gs["distribution"]["expected_passes"] == 3.2
    assert gs["distribution"]["range"] == [3, 4]
    assert "Gate stamp:" in MD.read_text(encoding="utf-8")
