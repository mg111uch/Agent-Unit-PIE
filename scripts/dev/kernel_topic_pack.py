#!/usr/bin/env python3
"""Export one kernel topic as a deterministic, size-capped markdown digest pack.

Reads ``kernel.db`` read-only straight from ``semantic_nodes``/``semantic_edges``
(not ``export_graph``, which drops metadata) so metadata gaps stay VISIBLE.
No writes anywhere: no DB writes, no file writes beyond ``--out``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

FLAT_META_KEYS = (
    "kind",
    "claim_strength",
    "claim_strength_checked",
    "review_required",
    "module",
    "fact_kind",
    "validity",
)
TOKEN_WARN = 60000
DEFAULT_MAX_NODES = 300
DEFAULT_PREMISE_CHARS = 500


def connect_ro(db_path: str) -> sqlite3.Connection:
    path = Path(db_path)
    if not path.exists():
        raise SystemExit(f"db not found: {db_path}")
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def load_stance(topic: str) -> tuple[dict, str]:
    """Return (arguments name->{stance,confidence}, note). Absence is fine."""
    path = PROJECT_ROOT / "data" / "topics" / topic / "belief_state.json"
    if not path.exists():
        return {}, f"belief_state.json absent for {topic}"
    try:
        raw = json.loads(path.read_text())
    except Exception as exc:  # noqa: BLE001 - surface, never hide
        return {}, f"belief_state.json unreadable ({type(exc).__name__}: {exc})"
    args = raw.get("arguments", raw) if isinstance(raw, dict) else {}
    out: dict = {}
    if isinstance(args, dict):
        for name, val in args.items():
            if isinstance(val, dict):
                out[name] = {
                    "stance": val.get("stance", "UNK"),
                    "confidence": val.get("confidence"),
                }
    return out, f"belief_state.json loaded ({len(out)} arguments)"


def _val(value) -> str:
    if isinstance(value, (dict, list)):
        return json.dumps(value, sort_keys=True, ensure_ascii=False)
    return str(value)


def metadata_lines(metadata_json) -> tuple[list[str], bool]:
    """Render the flat metadata subset. Returns (lines, is_empty)."""
    raw = "null" if metadata_json is None else str(metadata_json).strip()
    try:
        md = json.loads(raw)
    except Exception:  # noqa: BLE001
        return [f'- metadata: INVALID JSON (metadata_json="{raw[:200]}")'], False
    if not isinstance(md, dict) or not md:
        return [f'- metadata: EMPTY (metadata_json="{raw}")'], True
    lines = ["- metadata:"]
    for key in FLAT_META_KEYS:
        if key in md:
            lines.append(f"  - {key}: {_val(md[key])}")
    extras = sorted(k for k in md if k not in FLAT_META_KEYS)
    if extras:
        shown = ", ".join(extras[:12])
        more = "" if len(extras) <= 12 else f" (+{len(extras) - 12} more)"
        lines.append(f"  - other_keys: {shown}{more}")
    return lines, False


def build_pack(topic: str, db: str, max_nodes: int, premise_chars: int) -> tuple[str, dict]:
    conn = connect_ro(db)
    try:
        rows = conn.execute(
            "SELECT node_id, node_type, title, content, confidence, metadata_json "
            "FROM semantic_nodes WHERE topic_id=? ORDER BY node_id",
            (topic,),
        ).fetchall()
        edges = conn.execute(
            "SELECT source_node_id, target_node_id, relation_type "
            "FROM semantic_edges WHERE topic_id=? ORDER BY source_node_id, relation_type, target_node_id",
            (topic,),
        ).fetchall()
    finally:
        conn.close()

    total_nodes = len(rows)
    rows = rows[:max_nodes]
    kept = {r[0] for r in rows}
    title_of = {r[0]: r[2] for r in rows}
    kept_edges = [e for e in edges if e[0] in kept and e[1] in kept]

    sha_src = "\n".join(f"{r[0]}\t{r[2]}" for r in sorted(rows, key=lambda r: r[0]))
    sha16 = hashlib.sha256(sha_src.encode()).hexdigest()[:16]

    stance_map, stance_note = load_stance(topic)
    empty_metadata = 0
    lines = [
        f"# Kernel topic pack: {topic}",
        "",
        f"- source: {db} (read-only)",
        f"- nodes: {len(rows)}" + (f" of {total_nodes} (max-nodes {max_nodes})" if total_nodes > len(rows) else ""),
        f"- edges: {len(kept_edges)} of {len(edges)} (endpoints kept)",
        f"- node_set_sha256_16: {sha16}",
        f"- belief_state: {stance_note}",
        "",
        "## Nodes",
    ]
    for node_id, node_type, title, content, confidence, metadata_json in rows:
        premise = content or ""
        truncated = len(premise) > premise_chars
        premise = premise[:premise_chars] + (" … [truncated]" if truncated else "")
        st = stance_map.get(title)
        stance = f"{st['stance']} (confidence {st['confidence']})" if st else "UNK (not observed)"
        meta_lines, is_empty = metadata_lines(metadata_json)
        empty_metadata += 1 if is_empty else 0
        lines += [
            "",
            f"### {title}",
            f"- node_id: {node_id}",
            f"- type: {node_type}",
            f"- confidence: {confidence}",
            f"- stance: {stance}",
            f"- premise: {premise}",
            *meta_lines,
        ]

    lines += ["", "## Edges"]
    if kept_edges:
        for src, tgt, rel in kept_edges:
            lines.append(f"- {title_of.get(src, src)} -{rel}-> {title_of.get(tgt, tgt)}")
    else:
        lines.append("- (none)")

    md = "\n".join(lines) + "\n"
    est_tokens = len(md) // 4
    warn = f"- est_tokens: {est_tokens} (len/4)"
    if est_tokens > TOKEN_WARN:
        warn += " WARNING: exceeds 60000 cap"
    lines.insert(3, warn)
    md = "\n".join(lines) + "\n"
    summary = {
        "ok": True,
        "out": None,
        "topic": topic,
        "nodes": len(rows),
        "edges": len(kept_edges),
        "est_tokens": est_tokens,
        "sha16": sha16,
        "empty_metadata": empty_metadata,
    }
    return md, summary


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Export one kernel topic as a markdown digest pack (read-only).")
    parser.add_argument("--topic", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--db", default="data/kernel.db")
    parser.add_argument("--max-nodes", type=int, default=DEFAULT_MAX_NODES)
    parser.add_argument("--premise-chars", type=int, default=DEFAULT_PREMISE_CHARS)
    args = parser.parse_args(argv)

    md, summary = build_pack(args.topic, args.db, args.max_nodes, args.premise_chars)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md)
    summary["out"] = str(out)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
