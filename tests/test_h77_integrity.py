"""H77 guards: human-decision hash chain + MANUAL-rule conversions.

Covers: approvals/pilot-event chain (tamper, delete, re-order, legacy rows),
healthcheck red on a broken link (negative control), C3-1 tier mapping,
C2-4 sample-not-city-total, HI-02 syntax/semantics split, HI-03 consolidated
materialized-view semantics (scratch-kernel subprocess, global singletons stay
out of the live store).
"""
import importlib.util
import json
import sqlite3
import subprocess
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common.provenance import Scope, TruthTier  # noqa: E402
from modules.data_vault import anchor_guard  # noqa: E402
from modules.data_vault.adapters.ff_sensor_ingest import observation_tier  # noqa: E402
from modules.economy import (approval_store, integrity, ledger,  # noqa: E402
                             pilot_ledger)


def _db(tmp_path, migrate=True, name="economy.db"):
    db = str(tmp_path / name)
    con = ledger.connect(db)
    con.executescript(ledger.SCHEMA)
    if migrate:
        integrity.ensure_schema(con)
    con.commit()
    con.close()
    return db


def _one_approval(db):
    item = approval_store.save({"action": "outreach.send", "title": "pilot",
                                "requested_by": "agent", "tier": 1,
                                "amount_paise": 100}, db_path=db)
    approval_store.save({"item_id": item["item_id"], "action": "outreach.send",
                         "title": "pilot", "requested_by": "agent", "tier": 1,
                         "amount_paise": 100}, db_path=db)
    approval_store.decide(item["item_id"], "human:boss", "approve", "ok",
                          db_path=db)
    return item["item_id"]


# --- 77-1/77-2: approvals chain ------------------------------------------
def test_approvals_chain_links_and_verifies(tmp_path):
    db = _db(tmp_path)
    iid = _one_approval(db)
    rep = integrity.verify(db)["approvals"]
    assert rep["ok"] and rep["linked"] == 1 and rep["events"] == 3
    con = sqlite3.connect(db)
    entry = con.execute("SELECT entry_hash FROM approvals WHERE item_id=?",
                        (iid,)).fetchone()[0]
    assert entry and entry == con.execute(
        "SELECT entry_hash FROM integrity_chain WHERE store='approvals' "
        "ORDER BY store_seq DESC LIMIT 1").fetchone()[0]
    con.close()


def test_approvals_tamper_edit_is_detected(tmp_path):
    db = _db(tmp_path)
    iid = _one_approval(db)
    con = sqlite3.connect(db)
    con.execute("UPDATE approvals SET reason='forged' WHERE item_id=?", (iid,))
    con.commit()
    con.close()
    rep = integrity.verify(db)["approvals"]
    assert rep["ok"] is False and rep["broken"] == 1


def test_approvals_deleted_row_and_event_detected(tmp_path):
    db = _db(tmp_path)
    iid = _one_approval(db)
    con = sqlite3.connect(db)
    con.execute("DELETE FROM approvals WHERE item_id=?", (iid,))
    con.commit()
    con.close()
    assert integrity.verify(db)["approvals"]["missing"] == 1
    db = _db(tmp_path, name="second.db")
    _one_approval(db)
    con = sqlite3.connect(db)
    con.execute("DELETE FROM integrity_chain WHERE store='approvals' "
                "AND store_seq=2")
    con.commit()
    con.close()
    rep = integrity.verify(db)["approvals"]
    assert rep["ok"] is False and rep["broken_at"] == 3


def test_approvals_reorder_is_detected(tmp_path):
    db = _db(tmp_path)
    _one_approval(db)
    con = sqlite3.connect(db)
    con.execute("UPDATE integrity_chain SET store_seq=99 "
                "WHERE store='approvals' AND store_seq=1")
    con.commit()
    con.close()
    rep = integrity.verify(db)["approvals"]
    assert rep["ok"] is False and rep["broken_at"] == 99


def test_legacy_rows_reported_not_backfilled(tmp_path):
    db = _db(tmp_path, migrate=False)
    con = sqlite3.connect(db)
    con.execute("INSERT INTO approvals(item_id,action,title,status) "
                "VALUES('apv_old','x','y','pending')")
    con.commit()
    con.close()
    rep = integrity.verify(db)["approvals"]
    assert rep["status"] == "unmigrated"
    assert rep["legacy_unlinked"] == 1 and rep["linked"] == 0
    # write path stays a no-op pre-migration: no chain table appears
    con = sqlite3.connect(db)
    assert not con.execute("SELECT 1 FROM sqlite_master WHERE name='"
                           "integrity_chain'").fetchone()
    con.close()


# --- 77-4: pilot events (human acceptance/payment/opt-out) ---------------
def test_pilot_events_chained(tmp_path):
    db = _db(tmp_path)
    lead = pilot_ledger.record_lead("Acme", "referral", "referral", db_path=db)
    pilot_ledger.record_event(lead["lead_id"], "human_sent", "e1", db_path=db)
    pilot_ledger.record_event(lead["lead_id"], "reply_received", "e2", db_path=db)
    rep = integrity.verify(db)["pilot_events"]
    assert rep["ok"] and rep["linked"] == 2 and rep["events"] == 2


# --- 77-5: healthcheck turns red on a broken link ------------------------
def _healthcheck_module():
    spec = importlib.util.spec_from_file_location(
        "h77_healthcheck", ROOT / "scripts" / "ops" / "healthcheck.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_healthcheck_red_on_broken_chain(tmp_path):
    db = _db(tmp_path)
    iid = _one_approval(db)
    assert _healthcheck_module()._audit_chain(db)["ok"] is True
    con = sqlite3.connect(db)
    con.execute("UPDATE approvals SET title='forged' WHERE item_id=?", (iid,))
    con.commit()
    con.close()
    out = _healthcheck_module()._audit_chain(db)
    assert out["ok"] is False and "approvals" in out["broken"]


# --- 77-6 / C3-1: FF tier mapping ---------------------------------------
def test_c31_only_independent_confirmation_promotes():
    obs = {"reporter_id": 1, "confirmation_count": 3}
    assert observation_tier(obs, [1])["truth"] is TruthTier.PLACEHOLDER
    assert observation_tier(obs, [1, 2])["truth"] is TruthTier.OBSERVED
    assert observation_tier(obs, [1, 2])["independent"] == 1


# --- 77-6 / C2-4: FF sample never a city total / anchor -----------------
def test_c24_sample_is_not_an_anchor():
    sample = {"truth": TruthTier.OBSERVED.value, "scope": Scope.SAMPLE.value,
              "usable_as_anchor": False, "value": 10}
    try:
        anchor_guard.assert_anchorable({"power_supply_hours": sample})
    except anchor_guard.AnchorError:
        pass
    else:  # negative control: the guard must reject a sample anchor
        raise AssertionError("sample row accepted as anchor")
    placeholder = {"truth": TruthTier.PLACEHOLDER.value, "value": 10}
    try:
        anchor_guard.assert_anchorable({"power_supply_hours": placeholder})
    except anchor_guard.AnchorError:
        pass
    else:
        raise AssertionError("placeholder accepted as anchor")


_SUBPROCESS_HEAD = """
import json, os, sys
os.environ["PIE_DATA_ROOT"] = sys.argv[1]
sys.path.insert(0, sys.argv[2])
ROOT = sys.argv[3]
"""


def _run(tmp_path, body):
    code = _SUBPROCESS_HEAD + textwrap.dedent(body)
    p = subprocess.run([sys.executable, "-c", code, str(tmp_path),
                        str(ROOT / "codebase"), str(ROOT)],
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr[-1500:]
    return json.loads(p.stdout.strip().splitlines()[-1])


# --- 77-6 / HI-02: syntactic lineage vs semantic validity ----------------
def test_hi02_lineage_and_concept_invalidation(tmp_path):
    body = """
    from kernel.git_version import current_commit, current_version_id, sim_commit
    from kernel.persistence.db import kernel_db
    from kernel.simulator_registry import sim_topic
    from kernel.memory.semantic_memory import SemanticNode, semantic_memory
    from kernel.validity import mark_stale_findings
    short = sim_commit("popula_dyn")
    full = current_commit(short=False)
    vid = current_version_id("popula_dyn")
    assert short and full and full.startswith(short), (short, full)
    assert vid.startswith("popula_dyn@"), vid
    kernel_db.save_simulation_version("popula_dyn@H77", None, "h", 
        affected_concepts=["population_growth"], simulator="popula_dyn")
    topic = sim_topic("popula_dyn")
    def node(nid, concepts):
        return SemanticNode(node_id=nid, node_type="finding", title="t",
            content="finding", concepts=concepts, topic_id=topic,
            metadata={"affected_concepts": concepts,
                      "validity": {"status": "ACTIVE", "simulator": "popula_dyn",
                                   "valid_for_version": "popula_dyn@OLD"}})
    semantic_memory.add_node(node("hit", ["population_growth"]), persist=False)
    semantic_memory.add_node(node("far", ["sectoral_gva"]), persist=False)
    inv = mark_stale_findings("popula_dyn", "popula_dyn@H77")
    print(json.dumps({"invalidated": inv,
        "hit": semantic_memory.get_node("hit").metadata["validity"]["status"],
        "far": semantic_memory.get_node("far").metadata["validity"]["status"]}))
    """
    out = _run(tmp_path, body)
    assert out["invalidated"] == ["hit"], out
    assert out["hit"] == "HISTORICAL" and out["far"] == "ACTIVE", out


# --- 77-6 / HI-03: consolidated nodes are a materialized view ------------
def test_hi03_consolidated_recompute_semantics(tmp_path):
    body = """
    from kernel.persistence.db import kernel_db
    from kernel.simulator_registry import sim_topic
    from kernel.memory.semantic_memory import SemanticNode, semantic_memory
    from kernel.compression_engine import CompressionEngine
    topic = sim_topic("popula_dyn")
    def finding(nid, delta, status="ACTIVE"):
        return SemanticNode(node_id=nid, node_type="finding", title=nid,
            content="finding", concepts=["population_growth"], topic_id=topic,
            metadata={"affected_concepts": ["population_growth"],
                      "validity": {"status": status, "simulator": "popula_dyn",
                                   "valid_for_version": "popula_dyn@OLD"},
                      "observation": {"delta": delta, "outcome": "growth"}})
    def consolidated(nid, sources):
        return SemanticNode(node_id=nid, node_type="consolidated_observation",
            title="c", content="c", concepts=["population_growth"],
            topic_id=topic,
            metadata={"simulator": "popula_dyn", "source_findings": sources,
                      "affected_concepts": ["population_growth"],
                      "validity": {"status": "ACTIVE", "simulator": "popula_dyn",
                                   "valid_for_version": "popula_dyn@OLD"},
                      "observation": {"delta": 99}})
    for nid, delta in (("f1", 10), ("f2", 20), ("f3", 30)):
        semantic_memory.add_node(finding(nid, delta), persist=False)
    semantic_memory.add_node(consolidated("c3", ["f1", "f2", "f3"]),
                             persist=False)
    semantic_memory.add_node(consolidated("c2", ["f1", "f2"]), persist=False)
    semantic_memory.get_node("f1").metadata["validity"]["status"] = "HISTORICAL"
    eng = CompressionEngine()
    out = eng.recompute_consolidated("popula_dyn", invalidated_ids=["f1"],
                                     new_version_id="popula_dyn@H77")
    c3 = semantic_memory.get_node("c3").metadata
    c2 = semantic_memory.get_node("c2").metadata
    print(json.dumps({"recomputed": out.get("recomputed"),
        "historical": out.get("historical"), "c3_status": c3["validity"]["status"],
        "c3_avg": c3["observation"].get("avg_delta"),
        "c3_sources": c3.get("source_findings"),
        "c2_status": c2["validity"]["status"]}))
    """
    out = _run(tmp_path, body)
    assert out["c3_status"] == "ACTIVE", out
    assert out["c3_avg"] == 25.0 and out["c3_sources"] == ["f2", "f3"], out
    assert out["c2_status"] == "HISTORICAL", out
    assert out["historical"] >= 1, out
