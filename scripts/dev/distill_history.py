#!/usr/bin/env python3
"""Distill handout/iteration bodies into typed, module-scoped kernel facts.

The chronology nodes stay the raw record. This script extracts a small number
of high-signal facts per source into `module_knowledge` nodes in `project_history`,
with `source_refs` + `supports` edges back to the source. Deterministic and
idempotent (node names are content hashes); no LLM, no invented claims.

    conda run -n myenv python scripts/dev/distill_history.py            # dry run
    conda run -n myenv python scripts/dev/distill_history.py --write
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from typing import Any, Dict, List, Tuple

import kernel_history as kh

PRIORITY = {"gate_result": 0, "gap": 1, "decision": 2,
            "metric": 3, "artifact": 4, "mechanism": 5}
MODULE_HINTS = (
    ("digital_twins", ("digital_twins", "city twin", "citystate", "city_state")),
    ("stock_analyser", ("stock_analyser", "nifty", "stock_res_")),
    ("fireflow_app", ("fireflow", "backend/", "jest")),
    ("economy", ("economy/", "revenue", "prospect", "market.db")),
    ("kernel", ("kernel.db", "kernel bus", "topic_ops", "hypothesis_engine")),
    ("frontend", ("frontend/", "extensionbar", "iframe", "plugin")),
)
PATH_RE = re.compile(r"`[^`]+\.(?:py|json|md|yaml|yml|js|html)`")
METRIC_RE = re.compile(
    r"\d+(?:\.\d+)?\s*(?:%|x\b|mape\b|rows?\b|points?\b|draws?\b|"
    r"tests?\b|seeds?\b|slices?\b|countries\b|episodes\b)")


def paragraphs(body: str) -> List[str]:
    """Bullet-aware paragraph splitting (handouts wrap lines mid-sentence)."""
    out: List[str] = []
    current: List[str] = []
    for line in (body or "").splitlines():
        line = line.strip()
        if not line:
            if current:
                out.append(" ".join(current))
                current = []
            continue
        if line.startswith(("- ", "* ")):
            if current:
                out.append(" ".join(current))
            current = [line.lstrip("-* ")]
        else:
            current.append(line)
    if current:
        out.append(" ".join(current))
    cleaned = [re.sub(r"\s+", " ", p).strip() for p in out if len(p) >= 25]
    return [re.sub(r"^#{2,4}\s+", "", p) for p in cleaned]


def infer_module(title: str, body: str, source_kind: str) -> str:
    text = f"{title} {body}".lower()
    for module, hints in MODULE_HINTS:
        if any(h in text for h in hints):
            return module
    if source_kind == "handout_log" or any(
            h in text for h in ("popula_dyn", "ext/", "engine/", "gate", "g1")):
        return "popula_dyn"
    return "general"


def classify(text: str) -> str:
    low = text.lower()
    if re.search(r"\bg\d{1,2}\b.{0,80}(pass|fail|unavailable|stamp|score)", low) \
            or re.search(r"\bstamp\b.{0,40}\b\d+/\d+", low):
        return "gate_result"
    if any(k in low for k in ("gap", "blocked", "unavailable", "missing",
                              "refused", "no draw", "not implemented")):
        return "gap"
    if METRIC_RE.search(low) or "**" in text:
        return "metric"
    if PATH_RE.search(text):
        return "artifact"
    if any(k in low for k in ("decision", "decided", "choose", "chosen",
                              "build order", "policy")):
        return "decision"
    return "mechanism"


def evidence_confidence(statement: str, kind: str, source_kind: str,
                        evidence_count: int) -> float:
    """Confidence from visible evidence signals (never a free-floating 0.9)."""
    low = statement.lower()
    score = 0.45
    if PATH_RE.search(statement):
        score += 0.10
    if re.search(r"\d", statement):
        score += 0.10
    if re.search(r"\b(?:gate|stamp|g\d{1,2})\b", low):
        score += 0.10
    if source_kind == "handout_log":
        score += 0.05
    score += 0.05 * min(max(evidence_count - 1, 0), 2)
    if kind == "mechanism":
        score -= 0.10
    return round(min(0.9, max(0.30, score)), 2)


def subject_key(module: str, kind: str, statement: str) -> str:
    """Coarse identity for the same fact restated in later handouts."""
    anchors = PATH_RE.findall(statement) + re.findall(
        r"\bg\d{1,2}\b", statement.lower())
    if not anchors:
        anchors = re.findall(r"[A-Za-z][A-Za-z0-9_-]{3,}", statement)[:3]
    norm = "|".join(sorted({a.lower() for a in anchors})[:4])
    return hashlib.sha1(f"{module}|{kind}|{norm}".encode()).hexdigest()[:12]


def distill(rows: List[Dict[str, Any]], per_source: int = 3,
            existing_facts: List[Dict[str, Any]] | None = None
            ) -> Tuple[List[dict], List[dict]]:
    facts: List[dict] = []
    edges: List[dict] = []
    existing_hashes: set[str] = set()
    subject_map: dict[str, str] = {}
    for old in existing_facts or []:
        md = old.get("metadata") or {}
        statement = md.get("statement", "")
        module, kind = md.get("module", ""), md.get("fact_kind", "")
        digest = md.get("content_hash") or hashlib.sha1(
            f"{module}|{kind}|{statement}".encode()).hexdigest()[:12]
        key = md.get("subject_key") or subject_key(module, kind, statement)
        existing_hashes.add(digest)
        subject_map[key] = old.get("title") or old.get("node_id") or ""
    rows = sorted(rows, key=lambda r: (r.get("metadata", {}).get("date", ""),
                                       r.get("title") or ""))
    for row in rows:
        md = row.get("metadata") or {}
        body = md.get("body") or ""
        title = row.get("title") or row.get("node_id")
        module = infer_module(title, body, md.get("kind", ""))
        candidates = []
        local_hashes: set[str] = set()
        for para in paragraphs(body):
            # Skip markdown scaffolding and restated goal/outcome lines.
            if "|---|" in para or para.count("|") >= 4:
                continue
            if para.startswith(("**Goal", "**Outcome", "Goal:", "Outcome:",
                                "Open at iteration end", "No loophole ID",
                                "Register changes")):
                continue
            kind = classify(para)
            statement = para[:500]
            key = hashlib.sha1(
                f"{module}|{kind}|{statement}".encode()).hexdigest()[:12]
            if key in local_hashes:
                continue
            local_hashes.add(key)
            candidates.append((PRIORITY[kind], kind, statement, key,
                               subject_key(module, kind, statement)))
        candidates.sort(key=lambda x: x[0])
        for _, kind, statement, key, subject in candidates[:per_source]:
            if key in existing_hashes or key in {f["metadata"]["content_hash"]
                                                for f in facts}:
                continue
            name = f"Fact {module} {kind} {key}"
            evidence = [title]
            confidence = evidence_confidence(
                statement, kind, md.get("kind", ""), len(evidence))
            from kernel.hypothesis.claim_strength import enforce
            strength = enforce({"claim_strength": "HYPOTHESIS"})
            prior = subject_map.get(subject)
            facts.append({
                "name": name, "side": "argument", "type": "module_knowledge",
                "premise": statement, "confidence": confidence,
                "sources": list(row.get("source_refs") or []) + evidence,
                "metadata": {
                    "kind": "module_knowledge", "fact_kind": kind,
                    "module": module, "statement": statement,
                    "evidence": evidence, "source_kind": md.get("kind"),
                    "date": md.get("date", ""), "extractor": "deterministic-v2",
                    "content_hash": key, "subject_key": subject,
                    "claim_strength": strength["claim_strength"],
                    "confidence": confidence,
                    "review_required": confidence < 0.60 or kind == "mechanism",
                    **({"supersedes": prior} if prior else {}),
                },
            })
            edges.append({"source": title, "target": name, "relation": "supports"})
            if prior and prior != name:
                edges.append({"source": name, "target": prior,
                              "relation": "supersedes"})
            subject_map[subject] = name
    return facts, edges


def upgrade_existing() -> dict:
    """Backfill v2 confidence/strength/hash metadata onto v1 fact nodes."""
    from argu_god.engine import topic_store as ts
    from kernel.hypothesis.claim_strength import enforce
    rows = kh.nodes_from_kernel({"module_knowledge"})
    ts.hydrate()
    upgraded = 0
    for row in rows:
        md = row.get("metadata") or {}
        if md.get("extractor") == "deterministic-v2":
            continue
        statement = md.get("statement", "")
        module, kind = md.get("module", ""), md.get("fact_kind", "")
        confidence = evidence_confidence(
            statement, kind, md.get("source_kind", ""),
            len(md.get("evidence") or []))
        strength = enforce({"claim_strength": "HYPOTHESIS"})
        patch = {
            "extractor": "deterministic-v2",
            "content_hash": hashlib.sha1(
                f"{module}|{kind}|{statement}".encode()).hexdigest()[:12],
            "subject_key": subject_key(module, kind, statement),
            "claim_strength": strength["claim_strength"],
            "confidence": confidence,
            "review_required": confidence < 0.60 or kind == "mechanism",
        }
        ts.update_node(kh.TOPIC, row.get("title") or row.get("node_id"),
                       metadata=patch, confidence=confidence, write=False)
        upgraded += 1
    ts.write_export(kh.TOPIC)
    return {"existing": len(rows), "upgraded": upgraded}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--upgrade", action="store_true",
                    help="backfill v2 metadata on existing facts; no new nodes")
    ap.add_argument("--per-source", type=int, default=3)
    ap.add_argument("--kind", choices=["handout_log", "iteration_log"],
                    default=None, help="only distill one source kind")
    ap.add_argument("--module", default=None, help="only keep this module")
    ap.add_argument("--limit", type=int, default=0, help="cap source rows (0 = all)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.upgrade:
        print(json.dumps(upgrade_existing(), indent=2))
        return 0
    rows = kh.nodes_from_kernel({"handout_log", "iteration_log"})
    if a.kind:
        rows = [r for r in rows if r["metadata"].get("kind") == a.kind]
    if a.limit:
        rows = rows[:a.limit]
    existing = kh.nodes_from_kernel({"module_knowledge"})
    facts, edges = distill(rows, a.per_source, existing)
    if a.module:
        facts = [f for f in facts if f["metadata"]["module"] == a.module]
        kept = {f["name"] for f in facts}
        edges = [e for e in edges if e["source"] in kept or e["target"] in kept]
    summary = {
        "sources": len(rows), "facts": len(facts), "edges": len(edges),
        "review_required": sum(1 for f in facts
                               if f["metadata"]["review_required"]),
        "supersedes": sum(1 for e in edges if e["relation"] == "supersedes"),
        "write": a.write,
    }
    if not a.write:
        if a.json:
            print(json.dumps({**summary, "facts": facts[:3]}, indent=2))
        else:
            print(f"DRY RUN — {summary['facts']} fact(s) from {summary['sources']} "
                  f"source(s), {summary['edges']} edge(s), "
                  f"{summary['review_required']} need review, "
                  f"{summary['supersedes']} supersedes; no writes")
            for f in facts[:5]:
                print(f"  {f['name']}: {f['premise'][:90]}...")
        return 0
    result = kh.write_nodes(facts, emit=False, edges=edges)
    print(json.dumps({**summary, "result": result}, indent=2))
    return result["returncode"]


if __name__ == "__main__":
    sys.exit(main())
