#!/usr/bin/env python3
"""Queryable kernel memory, slice 1: facet filters over semantic_nodes (read-only).

Facets are computed per node from metadata_json; malformed JSON degrades to UNK
and never raises. No writes: the DB is opened with ``mode=ro``.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

HANDOUT_RE = re.compile(r"\b(H\d{2,4}|D_\d{3})\b")
NODE_COLS = "node_id, node_type, title, content, confidence, topic_id, metadata_json"
FACET_KEYS = ("kind", "module", "fact_kind", "claim_strength", "validity", "handout_id")
PRESETS = ("features", "unverified")


def connect_ro(db_path: str) -> sqlite3.Connection:
    path = Path(db_path)
    if not path.exists():
        raise SystemExit(f"db not found: {db_path}")
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def parse_metadata(raw):
    try:
        md = json.loads(raw or "{}")
        return md if isinstance(md, dict) else {}
    except Exception:  # noqa: BLE001 - bad JSON must never crash a query
        return {}


def facet_row(row: sqlite3.Row) -> dict:
    md = parse_metadata(row["metadata_json"])
    validity = md.get("validity")
    status = validity.get("status", "UNK") if isinstance(validity, dict) else "UNK"
    match = HANDOUT_RE.search(row["title"] or "")
    return {
        "node_id": row["node_id"],
        "title": row["title"] or "",
        "topic": row["topic_id"] or "(none)",
        "node_type": row["node_type"] or "UNK",
        "kind": md.get("kind") or "UNK",
        "module": md.get("module") or "UNK",
        "fact_kind": md.get("fact_kind") or "UNK",
        "claim_strength": md.get("claim_strength") or "UNK",
        "review_required": md.get("review_required") is True,
        "handout_id": match.group(1) if match else None,
        "validity": status or "UNK",
        "confidence": row["confidence"],
        "content": row["content"] or "",
    }


def resolve_filters(args) -> dict:
    """Preset values are defaults; explicitly passed flags win."""
    filters: dict = {}
    if args.preset == "features":
        filters["topic"] = "capabilities"
    elif args.preset == "unverified":
        filters["review_required"] = True
    explicit = {
        "topic": args.topic,
        "kind": args.kind,
        "module": args.module,
        "fact_kind": args.fact_kind,
        "node_type": args.node_type,
        "contains": args.contains,
        "handout_id": args.handout_id,
        "min_confidence": args.min_confidence,
    }
    for key, val in explicit.items():
        if val is not None:
            filters[key] = val
    if args.review_required:
        filters["review_required"] = True
    if args.preset:
        filters["preset"] = args.preset
    return filters


def node_matches(f: dict, filters: dict) -> bool:
    for key, want in filters.items():
        if key == "preset":
            continue
        if key == "min_confidence":
            if f["confidence"] is None or f["confidence"] < want:
                return False
        elif key == "contains":
            hay = f"{f['title']} {f['content']}".lower()
            if want.lower() not in hay:
                return False
        elif key == "review_required":
            if not f["review_required"]:
                return False
        elif key == "handout_id":
            if (f["handout_id"] or "").upper() != want.upper():
                return False
        elif key == "node_type":
            if f["node_type"] != want:
                return False
        elif f[key] != want:
            return False
    return True


def public_row(f: dict, full: bool) -> dict:
    premise = f["content"]
    if not full and len(premise) > 200:
        premise = premise[:200]
    out = {k: f[k] for k in (
        "node_id", "title", "topic", "node_type", "kind", "module", "fact_kind",
        "claim_strength", "review_required", "handout_id", "validity", "confidence",
    )}
    out["premise_truncated"] = premise
    return out


def facet_counts(rows: list[dict]) -> dict:
    counts = {}
    for key in FACET_KEYS:
        if key == "handout_id":
            counts[key] = sum(1 for r in rows if r["handout_id"])
        else:
            counts[key] = sum(1 for r in rows if r[key] not in ("UNK", None))
    counts["review_required_true"] = sum(1 for r in rows if r["review_required"])
    return counts


def render_md(filters: dict, matched: int, scanned: int, total_matched: int, rows: list[dict],
              counts: dict, limit: int, neighbors: list[dict] | None = None,
              center: dict | None = None, full: bool = False) -> str:
    echo = ", ".join(f"{k}={v}" for k, v in sorted(filters.items())) or "(none)"
    lines = [
        "# Kernel query",
        f"- preset/filters: {echo}",
        f"- matched: {matched} of {scanned} scanned"
        + (f" (limit {limit}; {total_matched} matched before limit)" if total_matched > matched else ""),
        f"- facets present: " + ", ".join(f"{k}={v}" for k, v in counts.items()),
    ]
    if neighbors is not None:
        lines.append(f"- neighbors of: {center['title'] if center else '(not found)'}")
    lines.append("")
    for r in rows:
        lines += [
            f"### {r['title']}",
            f"- topic: {r['topic']} · type: {r['node_type']}",
            f"- kind: {r['kind']} · module: {r['module']} · fact_kind: {r['fact_kind']}",
            f"- claim: {r['claim_strength']} · validity: {r['validity']}",
            f"- review_required: {r['review_required']} · handout_id: {r['handout_id'] or 'UNK'}",
            f"- confidence: {r['confidence']}",
            f"- premise: {r['premise_truncated']}",
            "",
        ]
    if neighbors is not None:
        lines.append("## Neighbours")
        for n in neighbors:
            lines.append(f"- {n['direction']} {n['relation']}: {n['title']} ({n['topic']})")
        if not neighbors:
            lines.append("- (none)")
    return "\n".join(lines) + "\n"


def census(conn: sqlite3.Connection) -> dict:
    """Read-only schema-level census (NOV-2): one call instead of ad-hoc probes."""
    tables = {}
    for (name,) in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
        tables[name] = conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
    by_topic = Counter()
    by_node_type = Counter()
    meta_keys = Counter()
    empty_metadata = 0
    created = {}
    for topic, node_type, metadata_json, created_at in conn.execute(
            "SELECT topic_id, node_type, metadata_json, created_at FROM semantic_nodes"):
        by_topic[topic or "(none)"] += 1
        by_node_type[node_type or "(none)"] += 1
        meta = parse_metadata(metadata_json)
        if not meta:
            empty_metadata += 1
        meta_keys.update(meta.keys())
        if topic is not None and created_at is not None:
            lo, hi = created.setdefault(topic or "(none)", [created_at, created_at])
            created[topic or "(none)"] = [min(lo, created_at), max(hi, created_at)]
    edges = Counter()
    if "semantic_edges" in tables:
        for relation, n in conn.execute("SELECT relation_type, COUNT(*) FROM semantic_edges GROUP BY 1"):
            edges[relation or "(none)"] += n
    top_keys = sorted(meta_keys.items(), key=lambda kv: (-kv[1], kv[0]))[:15]
    return {
        "tables": tables,
        "nodes_total": tables.get("semantic_nodes", 0),
        "by_topic": dict(sorted(by_topic.items())),
        "by_node_type": dict(sorted(by_node_type.items())),
        "metadata_keys_top": [{"key": k, "count": n} for k, n in top_keys],
        "empty_metadata": empty_metadata,
        "edges_by_relation": dict(sorted(edges.items())),
        "created_range_by_topic": {k: v for k, v in sorted(created.items())},
    }


def run(args) -> int:
    conn = connect_ro(args.db)
    try:
        if getattr(args, "census", False):
            print(json.dumps(census(conn), indent=2, sort_keys=True))
            return 0
        raw_nodes = conn.execute(f"SELECT {NODE_COLS} FROM semantic_nodes").fetchall()
        facets = [facet_row(r) for r in raw_nodes]
        scanned = len(facets)
        filters = resolve_filters(args)

        if args.neighbors:
            ordered = sorted(facets, key=lambda f: (f["topic"], f["title"], f["node_id"]))
            center = next((f for f in ordered if f["title"] == args.neighbors), None)
            rows = [center] if center else []
            neighbors = []
            if center:
                edges = conn.execute(
                    "SELECT source_node_id, target_node_id, relation_type FROM semantic_edges "
                    "WHERE source_node_id=? OR target_node_id=? ORDER BY relation_type",
                    (center["node_id"], center["node_id"]),
                ).fetchall()
                by_id = {f["node_id"]: f for f in facets}
                for e in edges:
                    out = e["source_node_id"] == center["node_id"]
                    other = by_id.get(e["target_node_id"] if out else e["source_node_id"])
                    if other:
                        neighbors.append({
                            "direction": "out" if out else "in",
                            "relation": e["relation_type"],
                            "title": other["title"],
                            "topic": other["topic"],
                            "node_id": other["node_id"],
                        })
                neighbors.sort(key=lambda n: (n["relation"], n["title"], n["node_id"], n["direction"]))
                neighbors = neighbors[: args.limit]
            payload = {
                "ok": True,
                "matched": len(rows),
                "scanned": scanned,
                "filters": {"neighbors": args.neighbors},
                "rows": [public_row(f, args.full) for f in rows],
                "neighbors": neighbors,
            }
            if args.format == "json":
                print(json.dumps(payload, indent=2))
            else:
                print(render_md({"neighbors": args.neighbors}, len(rows), scanned, len(rows),
                                payload["rows"], facet_counts(payload["rows"]), args.limit,
                                neighbors=neighbors, center=center, full=args.full), end="")
            return 0

        matched = sorted((f for f in facets if node_matches(f, filters)),
                         key=lambda f: (f["topic"], f["title"], f["node_id"]))
        total_matched = len(matched)
        shown = matched[: args.limit]
        payload = {
            "ok": True,
            "matched": len(shown),
            "scanned": scanned,
            "filters": filters,
            "rows": [public_row(f, args.full) for f in shown],
        }
        if args.format == "json":
            print(json.dumps(payload, indent=2))
        else:
            print(render_md(filters, len(shown), scanned, total_matched,
                            payload["rows"], facet_counts(payload["rows"]), args.limit,
                            full=args.full), end="")
        return 0
    finally:
        conn.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Facet query over kernel semantic memory (read-only).")
    parser.add_argument("--db", default="data/kernel.db")
    parser.add_argument("--census", action="store_true",
                        help="read-only schema census (tables, topics, types, metadata keys, ranges)")
    parser.add_argument("--topic")
    parser.add_argument("--kind")
    parser.add_argument("--module")
    parser.add_argument("--fact-kind", dest="fact_kind")
    parser.add_argument("--node-type", dest="node_type")
    parser.add_argument("--contains")
    parser.add_argument("--review-required", action="store_true")
    parser.add_argument("--min-confidence", type=float)
    parser.add_argument("--handout-id", dest="handout_id")
    parser.add_argument("--neighbors")
    parser.add_argument("--preset", choices=PRESETS)
    parser.add_argument("--format", choices=("md", "json"), default="md")
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args(argv)
    if args.limit < 1:
        parser.error("--limit must be >= 1")
    if not Path(args.db).exists():
        parser.error(f"db not found: {args.db}")
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
