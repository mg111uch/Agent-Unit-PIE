"""Read-only documentation helpers for the Operator Console.

The console is a read model over existing canonical artefacts. Nothing here
writes files, opens live stores, or invents state: missing/unreadable sources
return explicit `ok: false` / `unknown` markers.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

WS = Path(__file__).resolve().parents[3]
ROOTS = (
    "generated_reports",
    "system_devpt_reports",
    "organism_architecture",
    "pie_development_intelligence",
)
MAX_BYTES = 512_000
STALE_AFTER_HOURS = 24.0
LABELS = ("DOCUMENTED", "VERIFIED", "INFERRED", "PROPOSED", "UNKNOWN", "CONFLICT")


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


def safe_path(rel: str) -> tuple[Path | None, str | None]:
    """Resolve a workspace-relative path inside the documentation allowlist."""
    if not isinstance(rel, str) or not rel.strip() or "\x00" in rel:
        return None, "invalid path"
    rel = rel.strip()
    if rel.startswith("/") or rel.startswith("\\"):
        return None, "absolute paths are not allowed"
    parts = Path(rel).parts
    if any(p == ".." for p in parts):
        return None, "path traversal is not allowed"
    try:
        resolved = (WS / rel).resolve()
    except OSError:
        return None, "path cannot be resolved"
    for root in ROOTS:
        base = (WS / root).resolve()
        if resolved == base or base in resolved.parents:
            return resolved, None
    return None, "path is outside the documentation allowlist"


def file_meta(path: Path, rel: str, stat: Any | None = None) -> dict:
    if stat is None:
        try:
            stat = path.stat()
        except OSError:
            return {"path": rel, "exists": False, "freshness": "missing",
                    "error": f"missing {rel}"}
    age_h = max(0.0, (time.time() - stat.st_mtime) / 3600.0)
    return {
        "path": rel,
        "exists": True,
        "mtime": _iso(stat.st_mtime),
        "mtime_epoch": stat.st_mtime,
        "age_hours": round(age_h, 2),
        "size_bytes": stat.st_size,
        "freshness": "fresh" if age_h <= STALE_AFTER_HOURS else "stale",
    }


def source_meta(rel: str) -> dict:
    path, err = safe_path(rel)
    if err:
        return {"path": rel, "exists": False, "freshness": "missing", "error": err}
    return file_meta(path, rel)


def read_text(rel: str, max_bytes: int = MAX_BYTES) -> dict:
    path, err = safe_path(rel)
    if err:
        return {"ok": False, "error": err, "path": rel}
    try:
        stat = path.stat()
    except OSError:
        return {"ok": False, "error": f"missing {rel}", "path": rel,
                "meta": file_meta(path, rel)}
    if not path.is_file():
        return {"ok": False, "error": f"not a file: {rel}", "path": rel,
                "meta": file_meta(path, rel)}
    meta = file_meta(path, rel, stat)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return {"ok": False, "error": f"unreadable {rel}: {exc}", "path": rel,
                "meta": meta}
    meta["sha256"] = hashlib.sha256(raw).hexdigest()
    text = raw[:max_bytes].decode("utf-8", errors="replace")
    return {
        "ok": True,
        "path": rel,
        "content": text,
        "truncated": len(raw) > max_bytes,
        "line_count": text.count("\n") + (1 if text else 0),
        "meta": meta,
    }


def load_json(rel: str) -> tuple[Any | None, dict]:
    out = read_text(rel)
    if not out.get("ok"):
        return None, out
    try:
        return json.loads(out["content"]), out
    except ValueError as exc:
        return None, {"ok": False, "error": f"invalid json in {rel}: {exc}",
                      "path": rel, "meta": out.get("meta")}


def _clean(cell: str) -> str:
    return cell.strip().replace("**", "").strip()


def _split_row(line: str) -> list[str]:
    return [_clean(c) for c in line.strip().strip("|").split("|")]


def _is_sep(line: str) -> bool:
    s = line.strip()
    return bool(s.startswith("|") and re.fullmatch(r"[\s|:\-]+", s))


def parse_tables(text: str) -> list[dict]:
    lines = text.splitlines()
    tables: list[dict] = []
    i = 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and _is_sep(lines[i + 1]):
            headers = _split_row(lines[i])
            rows: list[dict] = []
            i += 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                if _is_sep(lines[i]):
                    i += 1
                    continue
                cells = _split_row(lines[i])
                if len(cells) < len(headers):
                    cells += [""] * (len(headers) - len(cells))
                rows.append(dict(zip(headers, cells)))
                i += 1
            tables.append({"headers": headers, "rows": rows})
        else:
            i += 1
    return tables


def _find_table(tables: list[dict], needles: tuple[str, ...]) -> dict | None:
    for table in tables:
        heads = [h.lower() for h in table["headers"]]
        if all(any(n in h for h in heads) for n in needles):
            return table
    return None


def _col(row: dict, *needles: str) -> str:
    for key, val in row.items():
        low = key.lower()
        if any(n in low for n in needles):
            return val
    return ""


def evidence_label(text: str) -> str:
    found = [label for label in LABELS if label in (text or "")]
    return "/".join(found) if found else "UNKNOWN"


def parse_decision_backlog() -> list[dict]:
    out = read_text("organism_architecture/decision_backlog.md")
    if not out.get("ok"):
        return []
    text = out["content"]
    tables = parse_tables(text)
    summary = _find_table(tables, ("id", "pri", "decision question")) or \
        _find_table(tables, ("id", "decision question"))
    items: dict[str, dict] = {}
    for row in (summary or {}).get("rows", []):
        item_id = _col(row, "id")
        if not item_id.startswith("ORG-D"):
            continue
        items[item_id] = {
            "id": item_id,
            "priority": _col(row, "pri"),
            "question": _col(row, "question"),
            "recommendation": _col(row, "recommended"),
            "human_owner": _col(row, "human owner"),
            "gap_refs": _col(row, "gap refs"),
            "status": "PROPOSED",
            "evidence_label": "PROPOSED",
            "source": "decision_backlog",
            "source_path": "organism_architecture/decision_backlog.md",
        }
    pattern = re.compile(r"^### (ORG-D\d+) — (.+)$", re.M)
    matches = list(pattern.finditer(text))
    for idx, match in enumerate(matches):
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        block = text[match.end():end]
        item = items.setdefault(match.group(1), {
            "id": match.group(1), "status": "PROPOSED",
            "evidence_label": "PROPOSED", "source": "decision_backlog",
            "source_path": "organism_architecture/decision_backlog.md",
        })
        item["title"] = match.group(2).strip()
        fields: dict[str, str] = {}
        for line in block.splitlines():
            m = re.match(r"^- \*\*(.+?):\*\*\s*(.+)$", line.strip())
            if m:
                fields[m.group(1).strip().lower()] = m.group(2).strip()
        if fields:
            item["details"] = fields
            item["question"] = item.get("question") or fields.get("question/proposal", "")
            item["recommendation"] = item.get("recommendation") or \
                fields.get("recommended disposition", "")
    return sorted(items.values(), key=lambda x: x["id"])


def parse_decision_register() -> list[dict]:
    out = read_text("pie_development_intelligence/governance/DECISION_REGISTER.md")
    if not out.get("ok"):
        return []
    table = _find_table(parse_tables(out["content"]), ("id", "decision", "status"))
    cards = []
    for row in (table or {}).get("rows", []):
        item_id = _col(row, "id")
        if not item_id.startswith("MAD-"):
            continue
        cards.append({
            "id": item_id,
            "question": _col(row, "decision"),
            "status": _col(row, "status"),
            "source_owner": _col(row, "source/owner", "source"),
            "note": _col(row, "note"),
            "source": "decision_register",
            "source_path": "pie_development_intelligence/governance/DECISION_REGISTER.md",
            "evidence_label": "DOCUMENTED",
        })
    return cards


def parse_canonical_decisions() -> list[dict]:
    data, _ = load_json("system_devpt_reports/sim_twn/decisions.json")
    if not isinstance(data, dict):
        return []
    cards = []
    for item_id, item in (data.get("decisions") or {}).items():
        if not isinstance(item, dict):
            continue
        cards.append({
            "id": item_id,
            "question": item.get("title", ""),
            "status": item.get("state", "UNKNOWN"),
            "decided_at": item.get("decided_at"),
            "owner": item.get("owner"),
            "note": item.get("note"),
            "source": "canonical_decisions",
            "source_path": "system_devpt_reports/sim_twn/decisions.json",
            "evidence_label": "DOCUMENTED",
            "needs_human": str(item.get("state", "")).upper() in {"PENDING", "OPEN"},
        })
    return cards


def parse_gaps() -> list[dict]:
    out = read_text("organism_architecture/gaps_uncertainties.md")
    if not out.get("ok"):
        return []
    rows: list[dict] = []
    for table in parse_tables(out["content"]):
        heads = [h.lower() for h in table["headers"]]
        if not (any("id" in h for h in heads) and
                any("description" in h for h in heads) and
                any("disposition" in h for h in heads)):
            continue
        for row in table["rows"]:
            gap_id = _col(row, "id")
            if not gap_id.startswith("ORG-G"):
                continue
            evidence = _col(row, "evidence")
            rows.append({
                "id": gap_id,
                "description": _col(row, "description"),
                "evidence": evidence,
                "impact": _col(row, "impact"),
                "disposition": _col(row, "disposition"),
                "minimum_evidence": _col(row, "minimum"),
                "evidence_label": evidence_label(evidence),
                "source": "gaps_uncertainties",
                "source_path": "organism_architecture/gaps_uncertainties.md",
            })
    return rows


def parse_arch_map() -> list[dict]:
    out = read_text("organism_architecture/architecture_map.md")
    if not out.get("ok"):
        return []
    text = out["content"]
    details: dict[str, str] = {}
    for match in re.finditer(r"^- \*\*([HCAM]\d+)\b[^\n]*?\*\*\s+—\s+(.+)$",
                             text, re.M):
        details[match.group(1)] = match.group(2).strip()
    table = _find_table(parse_tables(text), ("id", "responsibility", "maturity"))
    rows = []
    for row in (table or {}).get("rows", []):
        item_id = _col(row, "id")
        if not re.fullmatch(r"[HCAM]\d+", item_id):
            continue
        detail = details.get(item_id, "")
        pointers = [p.strip().strip("`") for p in _col(row, "evidence").split(";")
                    if p.strip()]
        rows.append({
            "id": item_id,
            "responsibility": _col(row, "responsibility"),
            "status": _col(row, "maturity"),
            "evidence": _col(row, "evidence"),
            "evidence_pointers": pointers,
            "evidence_label": _col(row, "label") or
            evidence_label(_col(row, "evidence")),
            "detail": detail,
            "refs": list(dict.fromkeys(re.findall(r"ORG-[GD]\d+", detail))),
            "source_path": "organism_architecture/architecture_map.md",
        })
    return rows


def parse_ownership() -> dict:
    out = read_text("organism_architecture/ownership_interfaces.md")
    if not out.get("ok"):
        return {"ok": False, "error": out.get("error")}
    tables = parse_tables(out["content"])
    module_rows = []
    table = _find_table(tables, ("module", "class", "descriptor owner"))
    for row in (table or {}).get("rows", []):
        module_rows.append({
            "module": _col(row, "module"),
            "class": _col(row, "class"),
            "owner": _col(row, "descriptor owner"),
            "state_ownership": _col(row, "canonical data"),
            "responsibility": _col(row, "logical responsibility"),
        })
    return {
        "ok": True,
        "modules": module_rows,
        "table_count": len(tables),
        "source_path": "organism_architecture/ownership_interfaces.md",
    }


def parse_handout_sequence() -> dict:
    out = read_text("system_devpt_reports/sim_twn/PLAN_STATE.md")
    if not out.get("ok"):
        return {"rows": [], "counts": {"complete": 0, "partial": 0, "other": 0},
                "total": 0, "error": out.get("error")}
    table = _find_table(parse_tables(out["content"]), ("id", "title", "status"))
    rows = []
    counts = {"complete": 0, "partial": 0, "other": 0}
    for row in (table or {}).get("rows", []):
        item_id = _col(row, "id")
        status = _col(row, "status")
        low = status.lower()
        if low.startswith("complete"):
            counts["complete"] += 1
        elif low.startswith("partial"):
            counts["partial"] += 1
        else:
            counts["other"] += 1
        rows.append({
            "id": item_id,
            "title": _col(row, "title"),
            "status": status,
            "date": _col(row, "date"),
            "notes": _col(row, "notes"),
        })
    return {"rows": rows, "counts": counts, "total": len(rows)}


def parse_next_turn() -> dict:
    out = read_text("pie_development_intelligence/state/NEXT_TURN.md")
    if not out.get("ok"):
        return {"ok": False, "error": out.get("error"),
                "sections": [], "next_steps": []}
    sections: list[dict] = []
    current = {"heading": "", "lines": []}
    for line in out["content"].splitlines():
        if line.startswith("## "):
            if current["heading"] or current["lines"]:
                sections.append(current)
            current = {"heading": line[3:].strip(), "lines": []}
        elif line.strip():
            current["lines"].append(line.strip())
    if current["heading"] or current["lines"]:
        sections.append(current)
    next_steps: list[str] = []
    for sec in sections:
        if not sec["heading"].lower().startswith("next steps"):
            continue
        for line in sec["lines"]:
            m = re.match(r"^(?:\d+\.|-)\s*(.+)$", line)
            if m:
                next_steps.append(m.group(1).strip())
            elif next_steps:
                next_steps[-1] = f"{next_steps[-1]} {line.strip()}"
    return {"ok": True, "sections": sections, "next_steps": next_steps}
