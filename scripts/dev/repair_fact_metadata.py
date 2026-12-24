#!/usr/bin/env python3
"""Deterministic metadata repair for distilled `Fact ...` kernel nodes.

Dry-run by default (SQLite read-only). `--apply` updates only nodes whose
metadata lacks the v2 keys; one transaction; prints counts.

    conda run -n myenv python scripts/dev/repair_fact_metadata.py \
        --db data/kernel.db [--dry-run | --apply] [--topic project_history] [--limit N]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "data/kernel.db"
TOPIC = "project_history"
REPAIRED_DATE = "2026-12-19"
FACT_KINDS = {"decision", "mechanism", "gate_result", "metric", "gap",
              "artifact"}
TITLE_RE = re.compile(r"^Fact\s+(\S+)\s+(\S+)\s+([0-9a-f]{12})$")
V2_KEYS = ("kind", "module", "fact_kind", "confidence", "review_required",
           "claim_strength", "subject_key", "content_hash")


def _load_distill():
    """Import reuseable helpers from scripts/dev/distill_history.py."""
    dev = str(Path(__file__).resolve().parent)
    if dev not in sys.path:
        sys.path.insert(0, dev)
    try:
        spec = importlib.util.spec_from_file_location(
            "pie_distill_history", Path(__file__).with_name("distill_history.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for name in ("subject_key", "classify", "infer_module",
                     "evidence_confidence"):
            if not callable(getattr(mod, name, None)):
                raise AttributeError(name)
        return mod
    except Exception:
        return None


def _fallback_subject_key(module: str, kind: str, statement: str) -> str:
    anchors = re.findall(r"[A-Za-z][A-Za-z0-9_-]{3,}", statement)[:3]
    norm = "|".join(sorted({a.lower() for a in anchors})[:4])
    return hashlib.sha1(f"{module}|{kind}|{norm}".encode()).hexdigest()[:12]


def _fallback_classify(text: str) -> str:
    low = str(text or "").lower()
    if "gap" in low or "blocked" in low or "missing" in low:
        return "gap"
    if re.search(r"\d", low) or "**" in str(text or ""):
        return "metric"
    if "decision" in low or "chosen" in low:
        return "decision"
    return "mechanism"


def _fallback_confidence(statement: str, kind: str) -> float:
    low = statement.lower()
    score = 0.45
    if re.search(r"\d", statement):
        score += 0.10
    if re.search(r"\b(?:gate|stamp|g\d{1,2})\b", low):
        score += 0.10
    if kind == "mechanism":
        score -= 0.10
    return round(min(0.9, max(0.30, score)), 2)


class Helpers:
    def __init__(self) -> None:
        mod = _load_distill()
        self.source = "distill_history" if mod else "fallback"
        self.subject_key = (mod.subject_key if mod
                            else _fallback_subject_key)
        self.classify = mod.classify if mod else _fallback_classify
        self.infer_module = (mod.infer_module if mod
                             else (lambda title, body, kind: "UNK-not-observed"))
        if mod:
            ev = mod.evidence_confidence

            def confidence(statement: str, kind: str,
                           source_kind: str = "", evidence_count: int = 1):
                return float(ev(statement, kind, source_kind, evidence_count))
        else:
            def confidence(statement: str, kind: str,
                           source_kind: str = "", evidence_count: int = 1):
                return _fallback_confidence(statement, kind)
        self.confidence = confidence


def _already_ok(md: dict) -> bool:
    if not isinstance(md, dict) or not md:
        return False
    if md.get("extractor") == "deterministic-v2":
        return True
    return all(k in md and md.get(k) not in (None, "") for k in V2_KEYS)


def derive_metadata(title: str, content: str, existing: dict | None,
                    helpers: Helpers) -> dict:
    """Deterministic v2 metadata from title/content + preserved extras."""
    existing = dict(existing or {})
    m = TITLE_RE.match(title or "")
    module = m.group(1) if m else ""
    kind = m.group(2) if m else ""
    if not kind or kind not in FACT_KINDS:
        kind = helpers.classify(content or "")
        if kind not in FACT_KINDS:
            kind = "UNK"
    if not module or module in ("<unknown>", "UNK"):
        module = helpers.infer_module(title or "", content or "", "")
    if not module:
        module = "UNK-not-observed"
    statement = (content or "")[:500]
    confidence = round(float(helpers.confidence(statement, kind, "", 1)), 2)
    subject = helpers.subject_key(module, kind, statement)
    content_hash = hashlib.sha256(
        f"{title or ''}{content or ''}".encode("utf-8")).hexdigest()[:16]
    sources = existing.get("sources")
    if sources is None:
        sources = existing.get("evidence", [])
    derived = {
        **existing,
        "kind": "module_knowledge",
        "module": module,
        "fact_kind": kind,
        "confidence": confidence,
        "review_required": bool(confidence < 0.6 or kind == "mechanism"),
        "claim_strength": "HYPOTHESIS",
        "subject_key": subject,
        "content_hash": content_hash,
        "repaired": REPAIRED_DATE,
        "sources": sources,
    }
    return json.loads(json.dumps(derived, sort_keys=True))


def _connect(db: Path, apply: bool) -> sqlite3.Connection:
    if apply:
        return sqlite3.connect(str(db))
    return sqlite3.connect(f"file:{db.resolve()}?mode=ro", uri=True)


def repair(db: Path | str = DEFAULT_DB, topic: str = TOPIC,
           apply: bool = False, limit: int = 0) -> dict:
    db = Path(db)
    out = {
        "ok": False, "mode": "apply" if apply else "dry-run", "db": str(db),
        "topic": topic, "scanned": 0, "repairable": 0, "already_ok": 0,
        "by_module": {}, "by_fact_kind": {}, "review_required": 0,
        "sample": [], "applied": 0,
    }
    if not db.is_file():
        out["error"] = f"database not found: {db}"
        return out
    helpers = Helpers()
    out["helper_source"] = helpers.source
    try:
        con = _connect(db, apply)
        rows = con.execute(
            "SELECT node_id, title, content, metadata_json FROM semantic_nodes "
            "WHERE topic_id=? AND title LIKE 'Fact%' ORDER BY node_id",
            (topic,)).fetchall()
        if limit and limit > 0:
            rows = rows[:int(limit)]
        plans = []
        mods: Counter = Counter()
        kinds: Counter = Counter()
        review = 0
        for node_id, title, content, mj in rows:
            out["scanned"] += 1
            try:
                md = json.loads(mj or "{}")
            except ValueError:
                md = {}
            if not isinstance(md, dict):
                md = {}
            if _already_ok(md):
                out["already_ok"] += 1
                continue
            derived = derive_metadata(title, content, md, helpers)
            plans.append((node_id, json.dumps(derived, sort_keys=True),
                          derived))
            out["repairable"] += 1
            mods[derived["module"]] += 1
            kinds[derived["fact_kind"]] += 1
            if derived["review_required"]:
                review += 1
            if len(out["sample"]) < 5:
                out["sample"].append({"title": title, "derived": derived})
        out["by_module"] = dict(sorted(mods.items()))
        out["by_fact_kind"] = dict(sorted(kinds.items()))
        out["review_required"] = review
        if apply and plans:
            with con:
                for node_id, payload, _ in plans:
                    con.execute(
                        "UPDATE semantic_nodes SET metadata_json=? "
                        "WHERE node_id=?", (payload, node_id))
            out["applied"] = len(plans)
        elif apply:
            out["applied"] = 0
        con.close()
        out["ok"] = True
    except sqlite3.Error as exc:
        out["error"] = f"{type(exc).__name__}: {exc}"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", default=str(DEFAULT_DB),
                    help="SQLite kernel database path")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", default=True,
                      help="read-only report (default)")
    mode.add_argument("--apply", action="store_true",
                      help="write repaired metadata_json in one transaction")
    ap.add_argument("--topic", default=TOPIC,
                    help="topic_id to scan (default project_history)")
    ap.add_argument("--limit", type=int, default=0,
                    help="cap scanned Fact rows (0 = all)")
    a = ap.parse_args(argv)
    report = repair(a.db, a.topic, apply=bool(a.apply), limit=a.limit)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
