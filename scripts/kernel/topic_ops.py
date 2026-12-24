#!/usr/bin/env python3
"""Generic topic-graph CLI for external agents (kernel-backed).

Mutations go through kernel semantic_memory (SQLite, canonical) via
argu_god.engine.topic_store; graph.json under data/topics/ is regenerated
as a derived view. Adding a `contradicts` edge triggers kernel contradiction
detection against belief_state and emits a contradiction_detected signal.
"""

import argparse
import json
import sys
from pathlib import Path

_SCRIPTS = str(Path(__file__).resolve().parent)
_MODULES = (_SCRIPTS, str(Path(__file__).resolve().parents[2] / "codebase" / "modules"))
for _p in _MODULES:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from argu_god.engine import topic_store as ts  # noqa: E402
from argu_god.engine.topic_store import TopicStoreError  # noqa: E402


_DOCS_HINT = ("Docs: system_devpt_reports/kernel/usage.md | "
              "Agent loop: data/workflows/kernel_ops.md")


def build_parser():
    # default=SUPPRESS: without it a subparser's False default would
    # clobber flags given before the subcommand (e.g. `topic_ops.py
    # --dry-run add-node ...`).
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--dry-run", action="store_true",
                        default=argparse.SUPPRESS)
    common.add_argument("--json", action="store_true",
                        default=argparse.SUPPRESS)
    common.add_argument("--quiet", "-q", action="store_true",
                        default=argparse.SUPPRESS)

    p = argparse.ArgumentParser(
        description="Add/query nodes and edges in a topic graph "
                    "(stored in kernel semantic memory)",
        epilog=f"{_DOCS_HINT}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        parents=[common])
    sub = p.add_subparsers(dest="cmd", required=True)

    def topic_arg(sp):
        sp.add_argument("--topic", required=True)

    pn = sub.add_parser("add-node", parents=[common],
                        help="append a node (skips duplicates by name)")
    topic_arg(pn)
    pn.add_argument("--name", required=True)
    pn.add_argument("--premise", required=True)
    pn.add_argument("--side", default="argument",
                    choices=["decision", "argument", "pro", "con", "neutral"])
    pn.add_argument("--source", action="append", default=[], dest="sources")
    pn.add_argument("--confidence", type=float, default=1.0)
    pn.add_argument("--force", action="store_true", help="force add even if contradicts prior claim (requires user approval)")
    pn.add_argument("--type", dest="node_type", default=None, help="node_type: argument|observation|hypothesis (default argument, observation if --metadata given)")
    pn.add_argument("--metadata", default=None, help="JSON string for typed observation metadata, e.g. '{\"observation\":{\"metric\":\"population\",\"outcome\":\"COLLAPSED\"}}'")
    pn.add_argument("--stance", default=None, choices=["agree", "disagree", "neutral"],
                    help="record stance right away (default: agree for side=decision, none otherwise)")
    pn.add_argument("--supersedes", default=None, metavar="NAME",
                    help="bypass similarity gate as explicit refinement; marks NAME superseded (history kept)")
    pn.add_argument("--evidence", action="append", default=[], dest="evidence",
                    help="cross-topic pointer TOPIC:NAME (repeatable)")

    pe = sub.add_parser("add-edge", parents=[common],
                        help="append an edge (skips duplicate triples)")
    topic_arg(pe)
    pe.add_argument("--source", required=True)
    pe.add_argument("--target", required=True)
    pe.add_argument("--relation", required=True,
                    choices=["contradicts", "requires", "supports", "supersedes"])
    pe.add_argument("--force", action="store_true", help="force add even if contradicts prior claim")

    pn2 = sub.add_parser("neighbors", parents=[common],
                         help="in-topic edges + cross-topic evidence pointers for a node")
    topic_arg(pn2)
    pn2.add_argument("--name", required=True)

    pb = sub.add_parser("batch", parents=[common],
                        help="many nodes+edges in one process: --file JSON {topic?,nodes:[],edges:[]} (single hydrate)")
    pb.add_argument("--file", required=True)
    pb.add_argument("--topic", required=False, default=None)

    pl = sub.add_parser("list", parents=[common], help="list nodes")
    topic_arg(pl)
    pl.add_argument("--side")

    sub.add_parser("topics", parents=[common],
                   help="list all topic ids known to the kernel")

    ps = sub.add_parser("set-stance", parents=[common],
                        help="record agree/disagree/neutral for a node")
    topic_arg(ps)
    ps.add_argument("--name", required=True)
    ps.add_argument("--stance", required=True,
                    choices=["agree", "disagree", "neutral"])
    ps.add_argument("--confidence", type=float, default=0.9)

    pd = sub.add_parser("doctor", parents=[common],
                        help="kernel health report (integrity, topics, logs)")
    pd.add_argument("--fix", action="store_true",
                    help="auto-prune logs >200 before reporting")

    pc = sub.add_parser("check", parents=[common],
                        help="check contradictions for claims (CLI wrapper for debate detector)")
    topic_arg(pc)
    pc.add_argument("--claims", required=True, help="comma-separated claim names, e.g. ClaimA,ClaimB")

    sub.add_parser("signals", parents=[common],
                   help="list contradiction_detected signals persisted in kernel episodic memory")

    pd = sub.add_parser("delete-node", parents=[common],
                        help="delete a node and all its connected edges by name")
    topic_arg(pd)
    pd.add_argument("--name", help="node name to delete")
    pd.add_argument("--node-id", help="node_id to delete")

    pr = sub.add_parser("rename-node", parents=[common],
                        help="rename a node's title in place (node_id/edges preserved)")
    topic_arg(pr)
    pr.add_argument("--name", required=True, help="current node name")
    pr.add_argument("--new-name", required=True, help="new node name")

    pe2 = sub.add_parser("delete-edge", parents=[common],
                         help="delete an edge by edge-id")
    topic_arg(pe2)
    pe2.add_argument("--edge-id", required=True)

    pt = sub.add_parser("delete-topic", parents=[common],
                        help="delete all nodes and edges for a topic")
    topic_arg(pt)

    return p


def _g(args, flag):
    return getattr(args, flag, False)


def _run_batch(args):
    """One hydrate, many mutations; single export per touched topic."""
    try:
        spec = json.loads(Path(args.file).read_text(encoding="utf-8"))
    except Exception as e:
        raise TopicStoreError(f"Invalid batch file: {e}")
    default_topic = getattr(args, "topic", None) or spec.get("topic")
    if _g(args, "dry_run"):
        # K-COG-08 (D finding): batch dry-run must predict the real gate
        # per node, not just count ops. Read-only: check_topic_contradiction
        # + claim-strength check; writes nothing.
        preview = []
        for item in spec.get("nodes", []):
            t = item.get("topic") or default_topic or ""
            kind_m = (item.get("metadata") or {}).get("kind")
            entry = {"name": item.get("name"), "topic": t,
                     "would_block": False, "conflicts": [], "gate_error": None,
                     "claim_strength_effective": None}
            if kind_m in ("iteration_log", "handout_log"):
                entry["gate_skipped"] = f"chronology_kind:{kind_m}"
            elif t:
                try:
                    from kernel.hypothesis.contradiction_gate import check_topic_contradiction
                    wb, confs = check_topic_contradiction(
                        t, item.get("name", ""), item.get("premise", ""),
                        item.get("metadata"))
                    entry["would_block"] = bool(wb)
                    entry["conflicts"] = [
                        {k: c.get(k) for k in ("node_id", "title", "similarity", "symbolic", "duplicate_hint")}
                        for c in confs]
                except Exception as exc:
                    entry["gate_error"] = f"{type(exc).__name__}:{exc}"
            cs = (item.get("metadata") or {}).get("claim_strength")
            if cs:
                try:
                    from kernel.hypothesis import claim_strength as _ladder
                    entry["claim_strength_effective"] = _ladder.check(
                        item["metadata"])["effective"]
                except Exception as exc:
                    entry["gate_error"] = f"claim_strength:{type(exc).__name__}"
            preview.append(entry)
        n = len(spec.get("nodes", [])) + len(spec.get("edges", []))
        return [{"kind": "batch_dry_run", "topic": default_topic or "",
                 "ops": n, "gate_preview": preview}]
    changes, touched = [], set()
    for item in spec.get("nodes", []):
        t = item.get("topic") or default_topic
        if not t:
            raise TopicStoreError("batch node missing topic (no --topic and no item.topic)")
        res = ts.add_node(t, {"name": item["name"], "side": item.get("side", "argument"),
                              "premise": item.get("premise", ""),
                              "sources": item.get("sources", []),
                              "confidence": item.get("confidence", 1.0),
                              "metadata": item.get("metadata"),
                              "evidence": item.get("evidence", []),
                              "supersedes": item.get("supersedes"),
                              "type": item.get("type")},
                          write=False, force=item.get("force", False))
        if res.get("kind") == "node_added":
            stance = item.get("stance") or ("agree" if item.get("side") == "decision" else None)
            if stance:
                ts.set_stance(t, item["name"], stance)
        touched.add(t)
        changes.append({**res, "topic": t})
    for item in spec.get("edges", []):
        t = item.get("topic") or default_topic
        if not t:
            raise TopicStoreError("batch edge missing topic (no --topic and no item.topic)")
        res = ts.add_edge(t, item["source"], item["target"], item["relation"],
                          write=False, force=item.get("force", False))
        touched.add(t)
        changes.append({**res, "topic": t})
    for t in sorted(touched):
        ts.write_export(t)
    return changes


def run(args):
    # all CLI ops use RO hydrate to avoid persistent WAL creation on pure inspections
    # writes (add/delete) will still persist via semantic_memory -> memory_engine -> kernel_db (persistent)
    ts.hydrate(use_ro=True)
    if args.cmd == "signals":
        return [], _emit_signals(_g(args, "json"), _g(args, "quiet"))
    if args.cmd == "check":
        names = [n.strip() for n in args.claims.split(",") if n.strip()]
        contras = ts.check_contradictions(args.topic, names)
        _emit_check(contras, _g(args, "json"), _g(args, "quiet"))
        return contras, []
    # add-node may bootstrap a new topic; topics/doctor need no topic;
    # everything else requires the topic to exist
    if (args.cmd not in ("add-node", "batch", "topics", "doctor", "signals", "check", "delete-topic")
            and not ts.has_topic(args.topic)):
        raise TopicStoreError(f"Topic not found: {args.topic}")
    if args.cmd == "neighbors":
        nb = ts.neighbors(args.topic, args.name)
        if _g(args, "json"):
            print(json.dumps(nb))
        elif not _g(args, "quiet"):
            print(f"  {nb['topic']}:{nb['name']} [{nb['status']}]")
            for e in nb["out_edges"]:
                print(f"    --{e['relation']}--> {e['target']}")
            for e in nb["in_edges"]:
                print(f"    <--{e['relation']}-- {e['source']}")
            for c in nb["cites"]:
                print(f"    cites {c['topic']}:{c['node']}")
            for c in nb["cited_by"]:
                print(f"    cited_by {c['topic']}:{c['node']}")
        return [], [{"kind": "neighbors", "topic": args.topic, "name": args.name}]
    if args.cmd == "batch":
        return [], _run_batch(args)
    if args.cmd == "topics":
        return [], _emit_topics(_g(args, "json"), _g(args, "quiet"))
    if args.cmd == "delete-topic":
        if _g(args, "dry_run"):
            counts = ts.count_topic(args.topic)
            return [], [{"kind": "topic_dry_run", "topic": args.topic,
                         "nodes_to_delete": counts["nodes"], "edges_to_delete": counts["edges"]}]
        result = ts.delete_topic(args.topic)
        return [], [result]
    if args.cmd == "set-stance":
        if _g(args, "dry_run"):
            cur = ts.load_beliefs().get("arguments", {}).get(args.name, {})
            same = isinstance(cur, dict) and cur.get("stance") == args.stance
            return [], [{"kind": "stance_skipped" if same else "stance_set",
                         "name": args.name, "stance": args.stance}]
        return [], [ts.set_stance(args.topic, args.name, args.stance,
                                  float(args.confidence))]
    if args.cmd == "add-node":
        meta = None
        if getattr(args, "metadata", None):
            try:
                meta = json.loads(args.metadata)
            except Exception as e:
                raise TopicStoreError(f"Invalid --metadata JSON: {e}")
        node = {"name": args.name, "side": args.side, "premise": args.premise,
                "sources": list(args.sources),
                "confidence": float(args.confidence),
                "metadata": meta,
                "evidence": list(getattr(args, "evidence", []) or []),
                "supersedes": getattr(args, "supersedes", None),
                "type": getattr(args, "node_type", None) or ("observation" if meta else "argument")}
        if _g(args, "dry_run"):
            exists = ts.find_node(args.topic, args.name) is not None
            # run the gate so dry-run predicts the real verdict (would-block)
            would_block, gate_conflicts, gate_error = False, [], None
            if not exists:
                try:
                    from kernel.hypothesis.contradiction_gate import check_topic_contradiction
                    would_block, gate_conflicts = check_topic_contradiction(
                        args.topic, args.name, args.premise, meta)
                    gate_conflicts = [
                        {k: c.get(k) for k in ("node_id", "title", "similarity", "symbolic", "duplicate_hint")}
                        for c in gate_conflicts]
                except Exception as exc:
                    gate_error = f"{type(exc).__name__}:{exc}"  # K-COG-08: never silent
            return [], [{"kind": "node_skipped" if exists else "node_added",
                          "name": args.name, "would_block": would_block,
                          "conflicts": gate_conflicts,
                          "gate_error": gate_error if not exists else None}]
        res = ts.add_node(args.topic, node, force=getattr(args, "force", False))
        if res.get("kind") == "blocked_contradiction":
            print(f"BLOCKED: {res['reason']}\nconflicts: {res['conflicts']}\nHint: resolve prior claim(s) or re-run with --force after user approval.", file=sys.stderr)
            return [], [res]
        # stance defaults to agree for decisions so contradicts edges can fire
        stance = getattr(args, "stance", None) or ("agree" if args.side == "decision" else None)
        if stance and res.get("kind") == "node_added":
            res["stance"] = ts.set_stance(args.topic, args.name, stance).get("stance")
        return [], [res]

    if args.cmd == "add-edge":
        if _g(args, "dry_run"):
            edge_id = f"edge_{args.relation}_{args.source}_{args.target}"
            known = all(ts.find_node(args.topic, n)
                        for n in (args.source, args.target))
            kind = "edge_added" if known and edge_id not in ts.semantic_memory.edges \
                else "edge_skipped"
            return [], [{"kind": kind, "source": args.source,
                         "target": args.target}]
        change = ts.add_edge(args.topic, args.source, args.target,
                             args.relation, force=getattr(args, "force", False))
        if change.get("kind") == "blocked_contradiction":
            print(f"BLOCKED: {change['reason']}\nconflicts: {change['conflicts']}", file=sys.stderr)
            return [], [change]
        contradictions = []
        if change["kind"] == "edge_added" and args.relation == "contradicts":
            contradictions = ts.check_contradictions(
                args.topic, (args.source, args.target))
        return contradictions, [change]

    if args.cmd == "delete-node":
        node_id = getattr(args, 'node_id', None)
        name = getattr(args, 'name', None)
        if not node_id and not name:
            raise TopicStoreError("Either --name or --node-id required")
        if name:
            node = ts.find_node(args.topic, name)
            if node:
                node_id = node.node_id
            else:
                raise TopicStoreError(f"Node not found in topic {args.topic}: {name}")
        if _g(args, "dry_run"):
            counts = ts.count_node_edges(node_id)
            return [], [{"kind": "node_dry_run", "node_id": node_id,
                         "topic": args.topic, "edges_to_delete": counts["edges"]}]
        result = ts.delete_node(args.topic, node_id)
        return [], [result]

    if args.cmd == "rename-node":
        node = ts.find_node(args.topic, args.name)
        if node is None:
            raise TopicStoreError(f"Node not found in topic {args.topic}: {args.name}")
        if _g(args, "dry_run"):
            return [], [{"kind": "node_rename_dry_run", "node_id": node.node_id,
                         "topic": args.topic, "old_name": args.name,
                         "new_name": args.new_name}]
        result = ts.rename_node(args.topic, args.name, args.new_name)
        return [], [result]

    if args.cmd == "delete-edge":
        if _g(args, "dry_run"):
            return [], [{"kind": "edge_dry_run", "edge_id": args.edge_id, "topic": args.topic}]
        result = ts.delete_edge(args.topic, args.edge_id)
        return [], [result]

    from argu_god.engine.topic_store import export_graph
    nodes = [n for n in export_graph(args.topic)["nodes"]
             if not args.side or n.get("side") == args.side]
    emit_list(_g(args, "json"), nodes)
    return [], []


def emit_list(as_json, nodes):
    if as_json:
        print(json.dumps(nodes))
        return
    for n in nodes:
        side = f" [{n['side']}]" if n.get("side") else ""
        print(f"  {n['name']}{side}  {(n.get('premise') or '')[:80]}")
    print(f"{len(nodes)} node(s)")


def _emit_topics(as_json, quiet):
    topics_list = ts.list_topics()
    if as_json:
        print(json.dumps(topics_list))
    elif not quiet:
        for t in topics_list:
            print(f"  {t}")
        print(f"{len(topics_list)} topic(s)")
    return []


def _emit_signals(as_json, quiet):
    from kernel.memory.memory_engine import memory_engine
    try:
        ids = [i for i in memory_engine.list_objects_ro("episodic") if i.startswith("contradiction_detected_")]
    except Exception:
        ids = [i for i in memory_engine.list_objects("episodic") if i.startswith("contradiction_detected_")]
    if as_json:
        print(json.dumps(ids))
    elif not quiet:
        for i in ids[:20]:
            print(f"  {i}")
        print(f"{len(ids)} signal(s)")
    return [{"kind": "signals", "count": len(ids), "ids": ids}]


def _emit_check(contras, as_json, quiet):
    if as_json:
        print(json.dumps([list(c) for c in contras]))
        return
    if not quiet:
        if not contras:
            print("  no contradictions")
        for a, b in contras:
            print(f"  CONTRADICTION: {a} <-> {b}")
        print(f"{len(contras)} contradiction(s)")


def report(args, changes, contradictions):
    path = ts.graph_path(args.topic) if args.topic else None
    rel = path.relative_to(Path(__file__).resolve().parents[2]) if path else ""
    signals = []
    for pair in contradictions:
        sid = ts.emit_contradiction_signal(pair, args.topic)
        signals.append(sid)
    # NOV-8: summary first — counts by verdict before per-item lines, so
    # clipped output still carries the outcome (batch apply lesson).
    _kinds = [str(c.get("kind", "")) for c in changes]
    _summary = {
        "total": len(_kinds),
        "added": sum(1 for k in _kinds if k.endswith("_added")),
        "blocked": sum(1 for k in _kinds if "blocked" in k),
        "skipped": sum(1 for k in _kinds if "skipped" in k),
        "dry_run": sum(1 for k in _kinds if "dry_run" in k),
    }
    if _g(args, "json"):
        print(json.dumps({"graph": str(path) if path else None,
                          "dry_run": _g(args, "dry_run"),
                          "summary": _summary,
                          "changes": changes,
                          "contradictions": [list(c) for c in contradictions],
                          "signal_ids": signals}, separators=(",", ":")))
        return
    if not _g(args, "quiet"):
        print(f"  summary     : added={_summary['added']} "
              f"blocked={_summary['blocked']} skipped={_summary['skipped']} "
              f"dry_run={_summary['dry_run']} total={_summary['total']}")
        for c in changes:
            kind = c.get("kind", "")
            if kind == "node_dry_run":
                if "name" in c:  # add-node dry-run carries gate verdict
                    wb = c.get("would_block")
                    extra = "" if wb is None else f" would_block={wb}"
                    print(f"  {kind:20s} name={c.get('name')}{extra}")
                else:  # delete-node dry-run
                    print(f"  {kind:20s} node={c.get('node_id')} topic={c.get('topic')} "
                          f"edges={c.get('edges_to_delete', 0)}")
            elif kind == "topic_dry_run":
                print(f"  {kind:20s} topic={c.get('topic')} "
                      f"nodes={c.get('nodes_to_delete', 0)} edges={c.get('edges_to_delete', 0)}")
            elif kind == "edge_dry_run":
                print(f"  {kind:20s} edge={c.get('edge_id')} topic={c.get('topic')}")
            elif kind == "topic_deleted":
                print(f"  {kind:20s} topic={c.get('topic')} "
                      f"nodes={c.get('nodes_deleted', 0)} edges={c.get('edges_deleted', 0)}")
            elif kind == "node_deleted":
                eds = c.get('edges_deleted', [])
                print(f"  {kind:20s} node={c.get('node_id')} topic={c.get('topic')} "
                      f"edges={len(eds) if isinstance(eds, list) else eds}")
            elif kind == "edge_deleted":
                print(f"  {kind:20s} edge={c.get('edge_id')} topic={c.get('topic')}")
            elif kind in ("edge_not_found", "node_not_found"):
                print(f"  {kind:20s} {c.get('edge_id') or c.get('node_id')} topic={c.get('topic','')}")
            else:
                label = c.get("name") or c.get("source") or c.get("topic") or c.get("node_id") or c.get("edge_id") or ""
                extra = f" -> {c['stance']}" if kind == "stance_set" else ""
                if "would_block" in c:
                    extra += f" would_block={c['would_block']}"
                print(f"  {kind:12s} {label}{extra}")
        for pair, sid in zip(contradictions, signals):
            print(f"  CONTRADICTION: {pair[0]} <-> {pair[1]}  signal={sid}")
    verb = "Would record" if _g(args, "dry_run") else "Recorded"
    if _g(args, "dry_run"):
        added = 0
        for c in changes:
            k = c.get("kind", "")
            if k == "topic_dry_run":
                added += int(c.get("nodes_to_delete", 0) or 0) + int(c.get("edges_to_delete", 0) or 0)
            elif k in ("node_dry_run", "edge_dry_run"):
                added += 1
            elif k.endswith("_added") or k == "stance_set":
                added += 1
    else:
        added = 0
        for c in changes:
            k = c.get("kind", "")
            if k == "topic_deleted":
                nd = int(c.get("nodes_deleted", 0) or 0)
                ed = int(c.get("edges_deleted", 0) or 0)
                added += nd + ed if (nd + ed) else 0
            elif k in ("node_deleted", "edge_deleted"):
                added += 1
            elif k.endswith("_added") or k == "stance_set":
                added += 1
            elif k.endswith("_deleted"):
                added += 1
    print(f"{verb} {added} change(s) in {rel}")


def run_doctor(args) -> int:
    ts.hydrate(use_ro=True)
    from kernel.doctor import build_report
    report = build_report(ts)
    try:  # K-COG-04 pins lineage (both text and JSON doctor output)
        from kernel.validity import lineage_pins
        report["default_pins"] = lineage_pins()
    except Exception:
        report["default_pins"] = {"default_pins_sha": "", "pin_count": 0}
    fixed = None
    if _g(args, "fix") and (report.get("log_rows") or 0) > 200:
        before = report["log_rows"]
        try:
            from kernel.persistence.db import kernel_db
            conn = kernel_db.conn
            conn.execute("DELETE FROM logs WHERE id NOT IN "
                         "(SELECT id FROM logs ORDER BY id DESC LIMIT 200)")
            conn.commit()
            after = conn.execute("SELECT COUNT(*) FROM logs").fetchone()[0]
            report["log_rows"] = after
            report["issues"] = [i for i in report.get("issues") or []
                                if not str(i).startswith("logs table has")]
            if "actionable_issues" in report:
                report["actionable_issues"] = [
                    i for i in report["actionable_issues"]
                    if not str(i).startswith("logs table has")]
            if "issue_details" in report:
                report["issue_details"] = [
                    d for d in report["issue_details"]
                    if d.get("code") != "LOGS_OVER_LIMIT"]
            fixed = f"{before}->{after}"
        except Exception as e:
            fixed = f"error: {type(e).__name__}: {e}"
    journal = report["db_journal_mode"]
    busy_ms = report["db_busy_timeout_ms"]
    lock_probe = report["db_write_probe"]
    issues = report["issues"]
    actionable = report.get("actionable_issues", issues)
    deferred = report.get("deferred_issues", [])
    integrity, logs_n = report["db_integrity"], report["log_rows"]
    signals, topics_out = report["contradiction_signals"], report["topics"]
    if _g(args, "json"):
        if fixed is not None:
            report["log_prune"] = fixed
        print(json.dumps(report, separators=(",", ":")))
    else:
        print("KERNEL DOCTOR")
        print(f"  db integrity : {integrity}")
        print(f"  log rows     : {logs_n}"
              f"{'  (>200: prune suggested)' if logs_n > 200 else ''}")
        if fixed is not None:
            print(f"  log prune    : {fixed}")
        print(f"  signals      : {signals} contradiction_detected_*")
        print(f"  db           : journal={journal} busy_timeout={busy_ms}ms "
              f"write_probe={lock_probe}")
        reg = report.get("capability_registry", {})
        if reg:
            rcounts = reg.get("counts", {})
            print(f"  registry     : {reg.get('total')} entries "
                  f"(ACTIVE {rcounts.get('ACTIVE', 0)} / PARTIAL "
                  f"{rcounts.get('PARTIALLY_ACTIVE', 0)} / DORMANT "
                  f"{rcounts.get('DORMANT', 0)} / DEPRECATED "
                  f"{rcounts.get('DEPRECATED', 0)})")
            print(f"  deprecate    : {len(reg.get('deprecation_candidates', []))} "
                  f"DORMANT entries with no consumer")
        _stale = report.get("registry_stale") or {}
        if _stale.get("unverified_over_90d"):
            print(f"  registry stale: {_stale['unverified_over_90d']} entr(ies) "
                  f"unverified >90d (oldest: {', '.join(_stale.get('oldest_ids') or [])})")
        _pins = report.get("default_pins") or {}
        print(f"  default pins : sha={_pins.get('default_pins_sha') or '(none)'} "
              f"pins={_pins.get('pin_count', 0)}")
        for t in topics_out:
            print(f"  topic {t['topic']}: {t['nodes']}n/{t['edges']}e | "
                  f"export={t['export']} | dangling={t['dangling']}")
        for i in actionable:
            print(f"  ISSUE: {i}")
        for i in deferred:
            print(f"  DEFERRED (human gate): {i}")
        print(f"  {_DOCS_HINT}")
        overall = ("ISSUES" if actionable else
                   f"OK (deferred: {len(deferred)})" if deferred else "OK")
        print(f"overall: {overall}")
    return 1 if report.get("actionable_issues", actionable) else 0


def main():
    args = build_parser().parse_args()
    if args.cmd == "doctor":
        try:
            return run_doctor(args)
        except TopicStoreError as e:
            print(f"error: {e}\nhint: {_DOCS_HINT}", file=sys.stderr)
            return 1
    try:
        contradictions, changes = run(args)
    except TopicStoreError as e:
        print(f"error: {e}\nhint: {_DOCS_HINT}", file=sys.stderr)
        return 1
    if args.cmd not in ("list", "topics", "signals", "check"):
        report(args, changes, contradictions)
    return 0


if __name__ == "__main__":
    sys.exit(main())
