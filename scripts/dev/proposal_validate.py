#!/usr/bin/env python3
"""Validate a council kernel proposal and preview the composed dry-run gate.

Input grammar is the ``topic_ops batch`` spec (plus a ``verdicts`` table of
council review rows). Everything here is read-only: the DB is opened
``mode=ro`` and the contradiction gate only reads. No writes anywhere.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RELATIONS = {"contradicts", "requires", "supports", "supersedes"}
VERDICTS = {"MET", "PARTIAL", "NOT MET"}
ABOVE_HYPOTHESIS = {"REPLICATED", "FALSIFICATION_PASSED", "VALIDATED_OOS"}


def connect_ro(db_path: str):
    path = Path(db_path)
    if not path.exists():
        return None, f"db not found: {db_path}"
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True), None


def node_exists(conn, topic: str, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM semantic_nodes WHERE topic_id=? AND title=? LIMIT 1",
        (topic, name),
    ).fetchone()
    return row is not None


def _conflict_name(conflict) -> str:
    if isinstance(conflict, dict):
        for key in ("name", "node", "title", "node_id", "source"):
            if conflict.get(key):
                return str(conflict[key])
        return json.dumps(conflict, sort_keys=True, default=str)[:120]
    return str(conflict)[:120]


def setup_gate_paths() -> None:
    for path in (PROJECT_ROOT / "codebase", PROJECT_ROOT / "codebase" / "modules", PROJECT_ROOT):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))


def run_gate(topic: str, nodes: list[dict]) -> list[dict]:
    if not nodes:
        return []
    gate_fn = None
    import_error = None
    try:
        setup_gate_paths()
        from kernel.hypothesis.contradiction_gate import check_topic_contradiction  # noqa: PLC0415

        gate_fn = check_topic_contradiction
    except Exception as exc:  # noqa: BLE001 - never silent-swallow
        import_error = f"{type(exc).__name__}: {exc}"

    out = []
    for node in nodes:
        name, premise = node.get("name"), node.get("premise") or ""
        if not isinstance(name, str) or not name.strip():
            continue
        entry = {"node": name, "would_block": None, "conflicts": []}
        if import_error:
            entry["gate_error"] = import_error
            out.append(entry)
            continue
        metadata = node.get("metadata") if isinstance(node.get("metadata"), dict) else None
        try:
            blocked, conflicts = gate_fn(topic, name, premise, metadata)
            entry["would_block"] = bool(blocked)
            entry["conflicts"] = [_conflict_name(c) for c in (conflicts or [])]
        except Exception as exc:  # noqa: BLE001
            entry["gate_error"] = f"{type(exc).__name__}: {exc}"
        out.append(entry)
    return out


def validate(doc, cli_topic, db_path: str) -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(doc, dict):
        return {"ok": False, "errors": ["proposal root is not a JSON object"], "warnings": [],
                "gate": [], "nodes": 0, "edges": 0}

    prop_topic = doc.get("topic")
    if isinstance(prop_topic, (list, dict)):
        errors.append("topic must be a single string, not a list/object")
        prop_topic = None
    topic = prop_topic or cli_topic
    if not topic:
        errors.append("topic missing (proposal has no topic and --topic not given)")
    elif cli_topic and prop_topic and cli_topic != prop_topic:
        errors.append(f"topic mismatch: proposal={prop_topic!r} cli={cli_topic!r}")

    conn, db_error = connect_ro(db_path)
    if db_error:
        errors.append(db_error)

    nodes = doc.get("nodes") or []
    edges = doc.get("edges") or []
    verdicts = doc.get("verdicts") or []
    if not isinstance(nodes, list) or not isinstance(edges, list) or not isinstance(verdicts, list):
        errors.append("nodes/edges/verdicts must be lists")
        nodes, edges, verdicts = [], [], []

    seen: set[str] = set()
    for i, node in enumerate(nodes):
        if not isinstance(node, dict):
            errors.append(f"nodes[{i}]: not an object")
            continue
        name = node.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.append(f"nodes[{i}]: empty name")
            continue
        if name in seen:
            errors.append(f"nodes[{i}]: duplicate name {name!r}")
        seen.add(name)
        premise = node.get("premise")
        if not isinstance(premise, str) or not premise.strip():
            errors.append(f"node {name!r}: empty premise")
        metadata = node.get("metadata")
        if metadata is not None and not isinstance(metadata, dict):
            warnings.append(f"node {name!r}: metadata is not an object; claim-strength check skipped")
        elif isinstance(metadata, dict):
            strength = metadata.get("claim_strength")
            if strength in ABOVE_HYPOTHESIS:
                warnings.append(
                    f"node {name!r}: claim_strength={strength} above HYPOTHESIS "
                    "(validator warns; the write path enforces)"
                )
        evidence = node.get("evidence") or []
        if not isinstance(evidence, list):
            errors.append(f"node {name!r}: evidence must be a list of TOPIC:NAME")
            evidence = []
        for ev in evidence:
            if not isinstance(ev, str) or ":" not in ev:
                errors.append(f"node {name!r}: evidence {ev!r} is not TOPIC:NAME")
                continue
            ev_topic, ev_name = ev.split(":", 1)
            if not ev_topic.strip() or not ev_name.strip():
                errors.append(f"node {name!r}: evidence {ev!r} is not TOPIC:NAME")
            elif conn is not None and not node_exists(conn, ev_topic, ev_name):
                errors.append(f"node {name!r}: evidence target missing: {ev_topic}:{ev_name}")
        supersedes = node.get("supersedes")
        if supersedes:
            if not isinstance(supersedes, str):
                errors.append(f"node {name!r}: supersedes must be ONE node name")
            elif conn is not None and topic and not node_exists(conn, topic, supersedes):
                errors.append(f"node {name!r}: supersedes target missing in {topic}: {supersedes!r}")

    for i, edge in enumerate(edges):
        if not isinstance(edge, dict):
            errors.append(f"edges[{i}]: not an object")
            continue
        relation = edge.get("relation")
        if relation not in RELATIONS:
            errors.append(f"edges[{i}]: invalid relation {relation!r} (allowed: {sorted(RELATIONS)})")
        for end in ("source", "target"):
            val = edge.get(end)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"edges[{i}]: empty {end}")

    for i, row in enumerate(verdicts):
        if not isinstance(row, dict):
            errors.append(f"verdicts[{i}]: not an object")
            continue
        if not row.get("node"):
            errors.append(f"verdicts[{i}]: missing node")
        if row.get("verdict") not in VERDICTS:
            errors.append(f"verdicts[{i}]: bad verdict {row.get('verdict')!r} (allowed: {sorted(VERDICTS)})")
        evidence = row.get("evidence")
        if not evidence or not (isinstance(evidence, str) or isinstance(evidence, list)):
            errors.append(f"verdicts[{i}]: evidence must be non-empty")

    if conn is not None:
        conn.close()

    gate = run_gate(topic or "", [n for n in nodes if isinstance(n, dict)])
    blocked = any(g.get("would_block") for g in gate)
    return {
        "ok": not errors and not blocked,
        "errors": errors,
        "warnings": warnings,
        "gate": gate,
        "nodes": len(nodes),
        "edges": len(edges),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Validate a council kernel proposal + preview the contradiction gate (read-only).")
    parser.add_argument("--proposal", required=True)
    parser.add_argument("--topic")
    parser.add_argument("--db", default="data/kernel.db")
    parser.add_argument("--report-only", action="store_true")
    args = parser.parse_args(argv)

    try:
        doc = json.loads(Path(args.proposal).read_text())
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "errors": [f"proposal unreadable: {type(exc).__name__}: {exc}"],
                          "warnings": [], "gate": [], "nodes": 0, "edges": 0}, indent=2))
        return 1

    result = validate(doc, args.topic, args.db)
    blocked = any(g.get("would_block") for g in result["gate"])
    print(json.dumps(result, indent=2))
    if result["errors"] or (blocked and not args.report_only):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
