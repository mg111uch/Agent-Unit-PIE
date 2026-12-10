#!/usr/bin/env python3
"""Kernel regression harness.

Exercises the flows documented in system_devpt_reports/kernel/usage.md:
hydration/parity, stance CLI path, contradiction detection (positive +
negative control), signal persistence, prune idempotency and the
record_removal idempotent skip-path. Mutations are sandboxed in a throwaway
topic; kernel.db and belief_state.json are restored afterwards.

Usage: conda run -n myenv python scripts/kernel/smoke_kernel.py
Exit: 0 all pass, 1 any failure.
"""

import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "codebase" / "modules"))

# H40: run against a sandbox copy of the store, never the live file. The old
# code copied data/kernel.db with shutil, deleted the live -wal/-shm and copied
# the stale copy back — a documented SQLite corruption vector.
import os  # noqa: E402

_SANDBOX = None
if os.environ.get("PIE_SMOKE_SANDBOX") != "0":
    _SANDBOX = Path(tempfile.mkdtemp(prefix="smoke_data_"))
    _live_root = Path(os.environ.get("PIE_DATA_ROOT", "data"))
    _src = _live_root / "kernel.db"
    try:
        if _src.exists():
            with sqlite3.connect(f"file:{_src}?mode=ro", uri=True) as _s, \
                    sqlite3.connect(str(_SANDBOX / "kernel.db")) as _d:
                _s.backup(_d)  # online backup API, WAL-safe
        _bel = _live_root / "mindmaps" / "local_user" / "belief_state.json"
        (_SANDBOX / "mindmaps" / "local_user").mkdir(parents=True, exist_ok=True)
        if _bel.exists():
            shutil.copy2(_bel, _SANDBOX / "mindmaps" / "local_user" / "belief_state.json")
        _topics = _live_root / "topics"
        if _topics.is_dir():  # derived JSON views: copied so store/export parity holds
            shutil.copytree(_topics, _SANDBOX / "topics", dirs_exist_ok=True)
    except (sqlite3.Error, OSError) as e:
        print(f"WARN  sandbox seed failed ({type(e).__name__}: {e}); running on empty store")
    os.environ["PIE_DATA_ROOT"] = str(_SANDBOX)

from argu_god.engine import topic_store as ts  # noqa: E402
from kernel.config.kernel_config import DATA_ROOT  # noqa: E402

DB = Path(DATA_ROOT) / "kernel.db"
BELIEF = Path(DATA_ROOT) / "mindmaps" / "local_user" / "belief_state.json"
SMOKE_TOPIC = "_smoke_k"
RESULTS = []
WARNED = []


def check(name, ok, detail="", warn=False):
    """warn=True: an environment gap, not a code regression (never silently green)."""
    if not ok and warn:
        WARNED.append(name)
        print(f"WARN  {name}{(' — ' + detail) if detail else ''}")
        RESULTS.append((name, True))
        return
    RESULTS.append((name, bool(ok)))
    print(f"{'PASS' if ok else 'FAIL'}  {name}{(' — ' + detail) if detail else ''}")


def log_rows():
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        return conn.execute("SELECT COUNT(*) FROM logs").fetchone()[0]
    finally:
        conn.close()


def _cleanup_smoke_topic():
    from kernel.memory.memory_engine import memory_engine
    from kernel.memory.semantic_memory import semantic_memory
    for nid in list(semantic_memory.nodes):
        if semantic_memory.nodes[nid].topic_id == SMOKE_TOPIC:
            memory_engine.delete_object("semantic", nid)
            semantic_memory.remove_node(nid)
    for eid in list(semantic_memory.edges):
        if semantic_memory.edges[eid].topic_id == SMOKE_TOPIC:
            memory_engine.delete_object("semantic", eid)
            semantic_memory.remove_edge(eid)
    # fallback: delete by known ids even if not in RAM
    for oid in ("argu__smoke_k_ClaimA", "argu__smoke_k_ClaimB",
                "edge_requires_ClaimA_ClaimB", "edge_contradicts_ClaimA_ClaimB"):
        try:
            memory_engine.delete_object("semantic", oid)
        except Exception:
            pass
    shutil.rmtree(Path(DATA_ROOT) / "topics" / SMOKE_TOPIC, ignore_errors=True)
    # H40: stale semantic objects from older runs can outlive table cleanup.
    for oid in list(_generic_semantic_ids_for_topic(SMOKE_TOPIC)):
        try:
            memory_engine.delete_object("semantic", oid)
        except Exception:
            pass


def _generic_semantic_ids_for_topic(topic: str) -> list:
    from kernel.persistence.db import kernel_db_ro
    ids = []
    try:
        rows = kernel_db_ro.ro_conn.execute(
            "SELECT memory_id FROM generic_memory WHERE memory_type='semantic' "
            "AND data_json LIKE ?", (f'%"topic_id": "{topic}"%',)).fetchall()
        ids = [r[0] for r in rows]
    except Exception:
        pass
    return ids


def main():
    # cold-start hydration: every CLI process must do this first
    ts.hydrate()
    _cleanup_smoke_topic()

    # S0 embedding cold start (must load from encoding_cache without download)
    import pathlib
    cache_p = pathlib.Path("codebase/encoding_cache/all-MiniLM-L6-v2")
    tokenizer_p = pathlib.Path("codebase/encoding_cache/9b5ad71b2ce5302211f9c61530b329a4922fc6a4")
    try:
        from kernel.hypothesis.contradiction_gate import _embed, _similar, _ST_MODEL
        import kernel.hypothesis.contradiction_gate as cg
        cg._embed.cache_clear()
        cg._ST_MODEL = None
        cg._ST_FAILED = False
        import time
        t0 = time.time()
        v = _embed("hello world test")
        dt = time.time() - t0
        ok = (cache_p.exists() and tokenizer_p.exists() and v is not None and len(v) == 384 and dt < 15)
        # embedding paraphrase should be > jaccard
        sim = _similar("Objective moral values exist", "Moral objectivism holds")
        check("embedding cold start", ok and sim > 0.3,
              f"cache={cache_p.exists()} dt={dt:.2f}s sim={sim:.2f} (degrades to Jaccard,"
              f" counted in doctor)", warn=True)
    except Exception as e:
        check("embedding cold start", False,
              f"{type(e).__name__}: {e} (degrades to Jaccard, counted in doctor)", warn=True)

    # S1 topics known to the kernel
    topics = ts.list_topics()
    check("topics listed", {"theism_atheism", "project_history"} <= set(topics),
          str(topics))

    # S2 hydration parity vs derived exports
    for t in ("theism_atheism", "project_history"):
        g = ts.export_graph(t)
        d = json.loads(ts.graph_path(t).read_text(encoding="utf-8"))
        check(f"parity {t}", (len(g["nodes"]), len(g["edges"]))
              == (len(d["nodes"]), len(d["edges"])),
              f"store {len(g['nodes'])}n/{len(g['edges'])}e")

    # S3-S5 contradiction loop on a throwaway topic
    ts.add_node(SMOKE_TOPIC, {"name": "ClaimA", "premise": "A"})
    ts.add_node(SMOKE_TOPIC, {"name": "ClaimB", "premise": "not A"})
    ts.set_stance(SMOKE_TOPIC, "ClaimA", "agree")
    ts.set_stance(SMOKE_TOPIC, "ClaimB", "agree")

    ts.add_edge(SMOKE_TOPIC, "ClaimA", "ClaimB", "requires")
    neg = ts.check_contradictions(SMOKE_TOPIC, ("ClaimA", "ClaimB"))
    check("negative control (requires edge silent)", neg == [])

    ts.add_edge(SMOKE_TOPIC, "ClaimA", "ClaimB", "contradicts")
    pos = ts.check_contradictions(SMOKE_TOPIC, ("ClaimA", "ClaimB"))
    check("contradiction fires on contradicts edge",
          ("ClaimA", "ClaimB") in [tuple(p) for p in pos])

    before = sum(1 for i in _episodic_ids()
                 if i.startswith("contradiction_detected_"))
    sid = ts.emit_contradiction_signal(("ClaimA", "ClaimB"), SMOKE_TOPIC)
    after = sum(1 for i in _episodic_ids()
                if i.startswith("contradiction_detected_"))
    check("signal emitted + persisted", sid and after == before + 1,
          f"signal={sid}")

    # S6 prune idempotency (second run must not change the row count)
    import re
    _prune()
    out2 = _prune()
    m = re.search(r"logs: (\d+) -> (\d+) rows", out2)
    check("prune idempotent", bool(m) and m.group(1) == m.group(2),
          out2.strip())

    # S7 record_removal skip-path leaves data untouched
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scripts.dev.record_removal import record_removal
    changes = record_removal("analyzer.py deleted from argu_god", "x")
    kinds = {c["kind"] for c in changes}
    check("record_removal idempotent skip",
          "node_skipped" in kinds and not any(k.endswith("_added") for k in kinds),
          str(sorted(kinds)))

    # S8 supersedes refinement path (no gate block, prior marked, gate skips it)
    r1 = ts.add_node(SMOKE_TOPIC, {"name": "RefineA", "premise": "lap counts use checkpoints"})
    check("refine base added", r1.get("kind") == "node_added")
    r2 = ts.add_node(SMOKE_TOPIC, {"name": "RefineB", "premise": "lap counts use start line crossings",
                                   "side": "decision", "supersedes": "RefineA"})
    check("supersedes bypasses gate", r2.get("kind") == "node_added"
          and r2.get("supersedes") == "RefineA")
    old = ts.find_node(SMOKE_TOPIC, "RefineA")
    check("prior marked superseded",
          old is not None and ts.node_status(old) == "superseded")
    # stance default: decisions auto-agree so contradicts edges can fire
    ts.set_stance(SMOKE_TOPIC, "RefineB", "agree")
    ts.add_edge(SMOKE_TOPIC, "ClaimA", "RefineA", "contradicts")
    sup_neg = ts.check_contradictions(SMOKE_TOPIC, ("ClaimA", "RefineA"))
    check("superseded endpoint stays silent", sup_neg == [])
    # S9 evidence pointers + neighbors across topics
    ts.add_node(SMOKE_TOPIC, {"name": "PlayX", "premise": "pace beats parking",
                              "evidence": [f"{SMOKE_TOPIC}:RefineB", "ghost_topic:Nope"]})
    nb = ts.neighbors(SMOKE_TOPIC, "PlayX")
    back = ts.neighbors(SMOKE_TOPIC, "RefineB")
    check("evidence cites + cited_by",
          any(c.get("node") == "RefineB" for c in nb["cites"])
          and any(c.get("node") == "PlayX" for c in back["cited_by"]))

    # S10 proximity-to-edge must not block: ClaimC resembles ClaimA (which
    # sits on a contradicts edge) but opposes nothing -> node_added.
    r3 = ts.add_node(SMOKE_TOPIC, {"name": "ClaimC", "premise": "A refined further"})
    check("edge proximity does not block writes", r3.get("kind") == "node_added",
          str(r3.get("kind")))

    # cleanup
    _cleanup_smoke_topic()
    if _SANDBOX is not None:
        shutil.rmtree(_SANDBOX, ignore_errors=True)  # live store never touched

    failed = [n for n, ok in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} passed"
          + (f"; FAILED: {failed}" if failed else "")
          + (f"; WARNED: {WARNED}" if WARNED else ""))
    return 1 if failed else 0


def _episodic_ids():
    from kernel.memory.memory_engine import memory_engine
    return memory_engine.list_objects("episodic")


def _prune():
    return subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent
                             / "prune_kernel_logs.py"), "--keep", "200"],
        capture_output=True, text=True).stdout


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"HARNESS ERROR: {e}")
        sys.exit(1)
