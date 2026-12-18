"""H83 Must-Be-True Ledger tests: regeneration, traceability, ranking, framing."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "data/reports/must_be_true_ledger.json"
MD = ROOT / "system_devpt_reports/sim_twn/must_be_true_ledger.md"
EXT_HASH = "2ad5c0cc7b11da17ee4ee8c2813d644b49e182442ec694fafa4dfe8f1c78e931"


def _load_gen():
    spec = importlib.util.spec_from_file_location(
        "must_be_true_ledger", ROOT / "scripts/dev/must_be_true_ledger.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _doc():
    return json.loads(LEDGER.read_text(encoding="utf-8"))


def test_regenerates_byte_identical():
    mod = _load_gen()
    doc, md = mod.build()
    assert (json.dumps(doc, indent=1, ensure_ascii=False) + "\n") == \
        LEDGER.read_text(encoding="utf-8")
    assert md == MD.read_text(encoding="utf-8")


def test_every_row_cites_existing_artefact_with_matching_hash():
    for r in _doc()["rows"]:
        assert r["source_artefacts"], r["id"]
        for a in r["source_artefacts"]:
            p = ROOT / a["path"]
            assert p.exists(), a["path"]
            digest = hashlib.sha256(p.read_bytes()).hexdigest()[:12]
            assert digest == a["sha256"], (r["id"], a["path"])


def test_required_coverage_present_or_not_available_with_run():
    vars_ = {r["requirement_variable"] for r in _doc()["rows"]}
    for need in ("materials_recycling", "substitution_sigma",
                 "energy_intensity_decline", "investment_share",
                 "tfp_growth", "demographic_terms"):
        assert need in vars_, need
    for r in _doc()["rows"]:
        if r["status"] == "NOT AVAILABLE":
            assert r["run_needed"], r["id"]
        if r["status"] == "DERIVED":
            assert r["required"]["100x"] is not None or \
                r["required"]["1000x"] is not None, r["id"]


def test_unsourced_ranked_below_sourced_and_gaps_arithmetic_only():
    rows = _doc()["rows"]
    statuses = [r["status"] for r in rows]
    assert statuses == sorted(statuses, key=lambda s:
                              {"DERIVED": 0, "UNSOURCED": 1,
                               "NOT AVAILABLE": 2}[s])
    for r in rows:
        if r["observed"]["value"] and r["required"]["1000x"] is not None:
            assert r["gap_factor"]["1000x"] == round(
                r["required"]["1000x"] / r["observed"]["value"], 4), r["id"]


def test_framing_and_pace_table_present():
    doc = _doc()
    assert doc["framing"] == ("Requirements implied by the model's assumptions "
                              "— not forecasts, not feasibility claims.")
    md = MD.read_text(encoding="utf-8")
    assert doc["framing"] in md
    assert doc["pace"]["required_pace_pct_yr"]["1000x"] == \
        {"50": 14.82, "100": 7.15, "200": 3.51}
    assert doc["pace"]["observed_index_pace_pct_yr"]["IND"]["median"] == 5.16
    assert doc["pace"]["guardrail_environment_effective_breach"] is True


def test_recheck_recorded_and_framing_not_feasibility():
    doc = _doc()
    assert doc["recheck"]["dual_pass"]["1000"]["n_pass"] == 0
    md = MD.read_text(encoding="utf-8")
    assert "not forecasts, not feasibility claims" in md
    rec35 = (ROOT / "system_devpt_reports/sim_twn/H83_tech_graph_ADR.md"
             ).read_text(encoding="utf-8")
    for needle in ("requirement", "technology", "industry", "capability",
                   "supplier", "evidence", "requires", "enables", "substitutes",
                   "constrains", "supplied_by", "evidenced_by", "STR-02",
                   "What we would need to know"):
        assert needle in rec35, needle


def test_decision_node_and_ext_tree_unchanged():
    dec = json.loads((ROOT / "system_devpt_reports/sim_twn/decisions.json"
                      ).read_text(encoding="utf-8"))
    node = dec["decisions"]["ADR-H83"]
    assert node["state"] == "PROPOSED"
    assert "must_be_true_ledger.py --check" in node["verifying_checks"][0]
    ext = ROOT / "codebase/modules/simulators/popula_dyn/ext"
    h = hashlib.sha256()  # same recipe as pie.tree_hash (harness_tools3)
    n = 0
    for f in sorted(ext.rglob("*.py")):
        if "__pycache__" in f.parts:
            continue
        h.update(str(f.relative_to(ext)).encode() + b"\0"
                 + hashlib.sha256(f.read_bytes()).hexdigest().encode() + b"\n")
        n += 1
    assert n == 143
    assert h.hexdigest() == EXT_HASH
