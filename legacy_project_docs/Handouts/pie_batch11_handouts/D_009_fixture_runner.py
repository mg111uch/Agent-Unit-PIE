"""D_009 Packet B fixture runner — PINNED copy (IMP-D61, hash recorded in
D_009_implementation_evidence.md). Canonical add_node path; dedicated
sqlite connections only (never close module singletons); try/finally
cleanup guarantees scratch-row deletion with SQL zero-row proof."""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path("/home/manigupt/Hello/Agentic_Unit_PIE")
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))

from kernel.memory.memory_engine import memory_engine
from kernel.memory.semantic_memory import SemanticNode, semantic_memory
from kernel.retrieval.retrieval_engine import retrieval_engine

RECORD = {"fixture_id": "D007-SYN-001", "variable": "materials_recycling",
          "value": 0.12, "unit": "share", "truth": "synthetic_fixture",
          "source": "fixture://d007/syn-001", "horizon_years": 50,
          "scenario": "growth identity", "observation_engine": "fixture_local"}
CANON = json.dumps(RECORD, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
FIXTURE_HASH = hashlib.sha256(CANON.encode()).hexdigest()
LEDGER = ROOT / "data/reports/must_be_true_ledger.json"
RECON = ROOT / "data/reports/h88_reconciliation.json"
DECISION_OUT = ROOT / "legacy_project_docs/Handouts/pie_batch11_handouts/D007_DECISION.json"
IDS = ["D007-SYN-FACT-001", "D007-NEG-SIM-001"]


def sha16(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def sql_count(node_ids):
    con = sqlite3.connect(f"file:{ROOT}/data/kernel.db?mode=ro", uri=True)
    try:
        q = ",".join("?" * len(node_ids))
        return con.execute(
            f"SELECT COUNT(*) FROM semantic_nodes WHERE node_id IN ({q})",
            list(node_ids)).fetchone()[0]
    finally:
        con.close()


def make_node(node_id, simulator, truth):
    return SemanticNode(
        node_id=node_id, node_type="observation",
        title=f"D007 synthetic materials_recycling observation ({node_id})",
        content=CANON,
        concepts=["materials_recycling", "reality_loop_fixture"],
        tags=["D007", "synthetic", "sink_only"]
        + (["negative_control"] if truth == "control" else []),
        confidence=1.0, importance=1.0,
        metadata={"observation": {"variable": "materials_recycling", "value": 0.12,
                                  "unit": "share", "truth": "synthetic_fixture",
                                  "simulator": simulator, "source": "fixture://d007/syn-001",
                                  "fixture_hash": FIXTURE_HASH},
                  "concepts": ["materials_recycling", "reality_loop_fixture"]})


def cleanup(node_ids):
    out = {}
    for nid in node_ids:
        try:
            semantic_memory.remove_node(nid)
        except Exception as exc:
            out[nid + ":mem"] = f"err {exc}"
        try:
            out[nid + ":db"] = bool(memory_engine.delete_object("semantic", nid))
        except Exception as exc:
            out[nid + ":db"] = f"err {exc}"
    return out


def main():
    ev = {"fixture_hash": FIXTURE_HASH,
          "ledger_sha_pre": sha16(LEDGER), "recon_sha_pre": sha16(RECON)}
    ev["pre_absent"] = {i: (i not in semantic_memory.nodes) for i in IDS}
    assert all(ev["pre_absent"].values()), "idempotence pre-check failed"
    ev["sql_pre"] = sql_count(IDS)
    assert ev["sql_pre"] == 0, "scratch rows already present"
    written = False
    try:
        semantic_memory.add_node(make_node(IDS[0], "popula_dyn", "fixture"))
        semantic_memory.add_node(make_node(IDS[1], "control_engine", "control"))
        written = True
        ev["sql_post_write"] = sql_count(IDS)
        hit = retrieval_engine.search(
            "D007-SYN-FACT-001 synthetic materials_recycling observation",
            limit=5, simulator="popula_dyn", include_historical=False)
        ev["retrieval_populadyn"] = [
            {"item_id": r.item_id, "score": r.score,
             "node_type": (r.metadata or {}).get("node_type")} for r in hit]
        ctrl_hit = retrieval_engine.search(
            "synthetic materials_recycling observation",
            limit=5, simulator="control_engine", include_historical=False)
        ev["retrieval_control"] = [r.item_id for r in ctrl_hit]
        absent_hit = retrieval_engine.search(
            "D007-NO-SUCH-FACT", limit=5, simulator="popula_dyn",
            include_historical=False)
        ev["retrieval_absent_term"] = [r.item_id for r in absent_hit]
        ev["assertions"] = {
            "fixture_rank1": bool(hit) and hit[0].item_id == IDS[0] and hit[0].score > 0,
            "control_excluded_populadyn": IDS[1] not in [r.item_id for r in hit],
            "control_only_in_control_query": IDS[1] in ev["retrieval_control"]
            and IDS[0] not in ev["retrieval_control"],
            "absent_term_empty": ev["retrieval_absent_term"] == [],
            "type_roundtrip": IDS[0] in [n.node_id for n in
                                         semantic_memory.search_by_type("observation")],
        }
        decision = {
            "fixture_id": "D007-SYN-001", "fixture_hash": FIXTURE_HASH,
            "retrieved_node_id": hit[0].item_id if hit else None,
            "retrieval_score": hit[0].score if hit else None,
            "fact_variable": "materials_recycling", "fact_value": 0.12,
            "fact_unit": "share", "fact_truth": "synthetic_fixture",
            "ledger_row": "R-05", "required_100x": 0.998,
            "comparison": "synthetic_fact_below_required",
            "decision": "FIXTURE_LOOP_OBSERVED_SYNTHETIC",
            "negative_control": ev["assertions"],
            "timestamp": "2026-12-19", "implementer": "M (coordinator)",
            "approver": "operator (D_009 approval 2026-12-18)",
        }
        ev["decision"] = decision
        DECISION_OUT.write_text(json.dumps(decision, indent=1) + "\n")
    finally:
        if written:
            ev["cleanup"] = cleanup(IDS)
    ev["sql_post_cleanup"] = sql_count(IDS)
    ev["mem_post_cleanup"] = {i: (i not in semantic_memory.nodes) for i in IDS}
    ev["ledger_sha_post"] = sha16(LEDGER)
    ev["recon_sha_post"] = sha16(RECON)
    print(json.dumps(ev, indent=1, default=str))
    ok = (ev["sql_pre"] == 0 and ev.get("sql_post_write") == 2
          and ev["sql_post_cleanup"] == 0 and all(ev["mem_post_cleanup"].values())
          and all(ev.get("assertions", {}).values())
          and ev["ledger_sha_pre"] == ev["ledger_sha_post"]
          and ev["recon_sha_pre"] == ev["recon_sha_post"])
    print("RUN_OK:", ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
