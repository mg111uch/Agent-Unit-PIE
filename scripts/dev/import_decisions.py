"""H69: kernel decision ledger importer + retrieval.

Seeds `decision` nodes into topic `project_history` (metadata kind=
"decision") from:
- system_devpt_reports/sim_twn/decisions.json (D1-D10, states mapped below)
- master_handout.md §6.2 (D11-D14 curated verbatim states)
- batch5_review_2026-12-11.md §5 (SD-031..SD-042 strategist decisions)

Idempotent: existing decision:ID nodes are updated in place, never
duplicated. Dry-run reports the plan without writing.

    conda run -n myenv python scripts/dev/import_decisions.py [--dry-run|--list-open]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase" / "modules"))

DECISIONS_JSON = ROOT / "system_devpt_reports/sim_twn/decisions.json"
MASTER = ROOT / "system_devpt_reports/sim_twn/pie_batch6_handouts/master_handout.md"
REVIEW = ROOT / "system_devpt_reports/sim_twn/pie_batch6_handouts/batch5_review_2026-12-11.md"
TOPIC = "project_history"

STATE_MAP = {"DEFERRED": "DEFERRED", "OPEN": "PROPOSED", "CONFIRMED": "APPROVED",
             "APPROVED": "APPROVED", "RESOLVED": "IMPLEMENTED",
             "PENDING": "PROPOSED", "DECIDED": "APPROVED",
             "IMPLEMENTED": "IMPLEMENTED", "DECIDED-SINK-ONLY": "APPROVED"}
# Blockers curated from decisions.json notes + master §6.2/§6.3 (2026-12-12;
# H72: D3/D5/D9/D10/D14 decided/done 2026-12-13 all-yes — blockers cleared).
BLOCKERS = {
    "D1": "off-machine target + key custody unchosen (human)",
    "D2": "counsel/CA sign-off pending; sink-only until then (human)",
    "D8": "D8' protocol approved; H73 candidate cards pending",
}
# D11-D14: verbatim states from master_handout.md §6.2 (2026-12-11);
# H72 ratifications (decision pack #5/#2): D11 (a) APPROVED, D14 IMPLEMENTED (H70).
D11_D14 = [
    {"id": "D11", "title": "D11 (a) per master §6.2", "status": "APPROVED",
     "note": "(a) keep remote public, no rewrite — approved 2026-12-13 (decision pack #5)"},
    {"id": "D12", "title": "Guardrail counting = C (two-part)", "status": "IMPLEMENTED",
     "note": "D12 = C decided; implemented H64 (guardrails_prereg.json)"},
    {"id": "D13", "title": "Module admission = C hybrid", "status": "IMPLEMENTED",
     "note": "D13 = C decided; implemented H62 (admission guard)"},
    {"id": "D14", "title": "Create unit:pie_operator and back-fill unit tags",
     "status": "IMPLEMENTED",
     "note": "unit:pie_operator created + 20 prospects back-filled (H70, 2026-12-13)"},
]


def parse_decisions() -> List[Dict[str, Any]]:
    data = json.loads(DECISIONS_JSON.read_text(encoding="utf-8"))
    out = []
    for did, d in sorted((data.get("decisions") or {}).items()):
        out.append({
            "id": did, "title": str(d.get("title") or did),
            "status": STATE_MAP.get(str(d.get("state") or "OPEN").upper(), "PROPOSED"),
            "date": d.get("decided_at"),
            "owner": d.get("owner") or "UNK",
            "note": str(d.get("note") or ""),
            "evidence_refs": ["decisions.json"],
            "blockers": BLOCKERS.get(did, ""),
            "supersedes": None, "superseded_by": None,
            "verifying_checks": [],
        })
    # H72: decisions.json now also carries D11/D14/SD-037..041 (ratified
    # 2026-12-13) — json-derived entries win; curated/review duplicates
    # for the same id must not overwrite ratified statuses with PROPOSED.
    seen = {d["id"] for d in out}
    for d in D11_D14:
        if d["id"] in seen:
            continue
        seen.add(d["id"])
        out.append({**d, "date": "2026-12-11", "owner": "human",
                    "evidence_refs": ["master_handout.md §6.2"],
                    "blockers": BLOCKERS.get(d["id"], ""),
                    "supersedes": None, "superseded_by": None,
                    "verifying_checks": []})
    if REVIEW.exists():
        text = REVIEW.read_text(encoding="utf-8")
        for m in re.finditer(
                r"\*\*(SD-\d+) NEW(?:\*\*)?\s*—\s*(.*?)"
                r"(?=\*\*SD-\d+|\*\*D14|\Z)", text):
            sid = m.group(1)
            snippet = (m.group(2) or "").strip()[:110]
            if sid in seen:
                continue
            seen.add(sid)
            out.append({
                "id": sid, "title": f"{sid}: {snippet[:80]}",
                "status": "PROPOSED", "date": "2026-12-11", "owner": "strategist",
                "note": snippet,
                "evidence_refs": ["batch5_review_2026-12-11.md §5"],
                "blockers": "", "supersedes": None, "superseded_by": None,
                "verifying_checks": []})
        if "SD-031…SD-035 **implemented**" in text:
            for n in range(31, 36):
                sid = f"SD-{n:03d}"
                if sid in seen:
                    continue
                out.append({
                    "id": sid,
                    "title": f"{sid}: implemented per batch5 review §5"
                             + (" (partial)" if n == 31 else ""),
                    "status": "IMPLEMENTED", "date": "2026-12-11",
                    "owner": "strategist",
                    "note": "SD-031…SD-035 implemented (SD-031 partial) — batch5 review §5",
                    "evidence_refs": ["batch5_review_2026-12-11.md §5"],
                    "blockers": "", "supersedes": None, "superseded_by": None,
                    "verifying_checks": []})
    return out


def _node(dec: Dict[str, Any]) -> dict:
    return {
        "name": f"decision:{dec['id']}",
        "side": "decision",
        "premise": f"{dec['title']} [{dec['status']}] {dec.get('note', '')}".strip(),
        "evidence": dec.get("evidence_refs") or [],
        "examples": [],
        "sources": dec.get("evidence_refs") or [],
        "discipline": "Decision Ledger",
        "confidence": 1.0,
        "metadata": {
            "kind": "decision", "decision_id": dec["id"],
            "status": dec["status"], "date": dec.get("date"),
            "owner": dec.get("owner"), "title": dec["title"],
            "evidence_refs": dec.get("evidence_refs") or [],
            "supersedes": dec.get("supersedes"),
            "superseded_by": dec.get("superseded_by"),
            "verifying_checks": dec.get("verifying_checks") or [],
            "blockers": dec.get("blockers") or "",
        },
    }


def import_decisions(persist: bool = True) -> Dict[str, Any]:
    from argu_god.engine import topic_store as ts
    ts.hydrate()
    added, updated, planned = [], [], []
    for dec in parse_decisions():
        node = _node(dec)
        name = node["name"]
        exists = ts.find_node(TOPIC, name) is not None
        planned.append({"id": dec["id"], "action": "update" if exists else "add",
                        "status": dec["status"]})
        if not persist:
            continue
        if exists:
            ts.update_node(TOPIC, name, metadata=node["metadata"])
            updated.append(dec["id"])
        else:
            res = ts.add_node(TOPIC, node)
            if res.get("kind") == "node_added":
                added.append(dec["id"])
    return {"added": added, "updated": updated, "planned": planned}


def list_open() -> List[Dict[str, Any]]:
    from argu_god.engine import topic_store as ts
    ts.hydrate()
    out = []
    for node in ts._topic_nodes(TOPIC):
        md = getattr(node, "metadata", {}) or {}
        if md.get("kind") == "decision" and md.get("status") in (
                "PROPOSED", "APPROVED", "DEFERRED"):
            out.append({"id": md.get("decision_id"), "status": md.get("status"),
                        "title": md.get("title"), "blockers": md.get("blockers", "")})
    return sorted(out, key=lambda r: str(r["id"]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--list-open", action="store_true")
    args = ap.parse_args(argv)
    if args.list_open:
        rows = list_open()
        for r in rows:
            print(f"{r['id']} [{r['status']}] {r['title']} — blocker: {r['blockers'] or '—'}")
        print(f"open decisions: {len(rows)}")
        return 0
    res = import_decisions(persist=not args.dry_run)
    print(json.dumps({"added": res["added"], "updated": res["updated"],
                      "planned": len(res["planned"])}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
