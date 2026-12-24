"""Shared kernel-development-history helpers (single source = `project_history`).

Parses markdown logs into canonical topic nodes, writes them through
`topic_ops.py batch`, emits thin timeline events, reads nodes back from SQLite,
and renders `04_iteration_log.md` as a derived view.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT / "codebase"), str(ROOT / "codebase" / "modules")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

TOPIC = "project_history"
LOG = ROOT / "system_devpt_reports" / "04_iteration_log.md"
PLAN_STATE = ROOT / "system_devpt_reports" / "sim_twn" / "PLAN_STATE.md"
CLI = ROOT / "scripts" / "kernel" / "topic_ops.py"
HEADING = re.compile(
    r"^## Iteration\s+(\d+)\s+[—–-]\s+(\d{4}-\d{2}-\d{2})(?:\s+\(([^)]*)\))?\s*$")
HANDOUT = re.compile(r"^##\s+(H\d{2})\b(?::|\s|—|-)?\s*(.*)$")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
ID_RE = re.compile(r"\b[A-Z]{2,6}-\d{2}\b")


def _plain(text: str) -> str:
    text = re.sub(r"^\*\*[^*]*:\*\*\s*", "", text.strip())
    return re.sub(r"^[-*]\s+", "", text)


def _field(body: List[str], label: str) -> str:
    for line in body:
        m = re.match(rf"^\*\*{label}[^*]*:\*\*\s*(.+)$", line.strip())
        if m:
            return _plain(m.group(1))
    return ""


def _sections(path: Path, pattern: re.Pattern):
    lines = path.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        m = pattern.match(lines[i].strip())
        if not m:
            i += 1
            continue
        j = i + 1
        body: List[str] = []
        while j < len(lines) and not lines[j].startswith("## "):
            body.append(lines[j])
            j += 1
        yield lines[i].strip(), m, body
        i = j


def parse_iterations(path: Path = LOG) -> List[Dict[str, Any]]:
    out = []
    for heading, m, body in _sections(path, HEADING):
        number, date, tag = int(m.group(1)), m.group(2), (m.group(3) or "").strip()
        goal, outcome = _field(body, "Goal"), _field(body, "Outcome")
        premise = " ".join(f"{k}: {v}" for k, v in
                           (("Goal", goal), ("Outcome", outcome)) if v)[:500]
        if not premise:
            premise = next((_plain(x) for x in body if x.strip()), f"Iteration {number}")
        ids = []
        for hit in ID_RE.findall(tag) + ID_RE.findall("\n".join(body)):
            if hit not in ids:
                ids.append(hit)
        out.append({
            "name": heading[3:], "side": "argument", "type": "argument",
            "premise": premise, "confidence": 1.0,
            "sources": [f"system_devpt_reports/04_iteration_log.md#iteration-{number}"],
            "metadata": {"kind": "iteration_log", "iteration": number,
                         "date": date, "tag": tag,
                         "outcome_summary": outcome[:200],
                         "loopholes": ids[:20],
                         "body": "\n".join(body).strip()},
        })
    return out


def parse_handouts(path: Path = PLAN_STATE) -> List[Dict[str, Any]]:
    out = []
    for heading, m, body in _sections(path, HANDOUT):
        hid, rest = m.group(1), m.group(2).strip()
        date_m = DATE.search(rest)
        date = date_m.group(0) if date_m else ""
        title = re.sub(r"\(\s*\)", "", DATE.sub("", rest)).strip(" :-—–")
        premise = " ".join(_plain(x) for x in body
                           if x.strip().startswith(("- ", "* ")))[:500]
        if not premise:
            premise = next((_plain(x) for x in body if x.strip()), f"Handout {hid}")
        out.append({
            "name": f"Handout {hid} — {title}" if title else f"Handout {hid}",
            "side": "argument", "type": "argument", "premise": premise,
            "confidence": 1.0,
            "sources": [f"system_devpt_reports/sim_twn/PLAN_STATE.md#{hid.lower()}"],
            "metadata": {"kind": "handout_log", "handout": hid, "date": date,
                         "title": title, "body": "\n".join(body).strip()},
        })
    # Table-row format (current PLAN_STATE): | H85 | Title | status | date | detail |
    seen = {n["metadata"]["handout"] for n in out}
    text = path.read_text(encoding="utf-8", errors="ignore") \
        if hasattr(path, "read_text") else Path(path).read_text(encoding="utf-8", errors="ignore")
    for m in re.finditer(r"^\| (H\d+|D_\d+) \| ([^|]+) \| ([^|]*) \| ([^|]*) \|", text, flags=re.M):
        hid, title, _status, date = m.group(1), m.group(2).strip(), m.group(3), m.group(4).strip()
        if hid in seen:
            continue
        seen.add(hid)
        out.append({
            "name": f"Handout {hid} — {title}" if title else f"Handout {hid}",
            "side": "argument", "type": "argument",
            "premise": _plain(m.group(0))[:500] or f"Handout {hid}",
            "confidence": 1.0,
            "sources": [f"system_devpt_reports/sim_twn/PLAN_STATE.md#{hid.lower()}"],
            "metadata": {"kind": "handout_log", "handout": hid, "date": date,
                         "title": title, "body": m.group(0).strip()},
        })
    return out


def emit_timeline_events(names: List[str], nodes: List[Dict[str, Any]]) -> List[str]:
    """Thin dev_change event per added node; pointer, never a duplicate copy."""
    from kernel.events.event_engine import event_engine
    from kernel.events.timeline_engine import timeline_engine

    by_name = {n["name"]: n for n in nodes}
    emitted = []
    for name in names:
        node = by_name[name]
        md = node["metadata"]
        label = md.get("iteration") or md.get("handout") or "entry"
        event = event_engine.create_event(
            event_type="dev_change", title=f"{md['kind']}: {label}",
            description=node["premise"], source_unit_id="agent",
            category="development", subtype="history_entry", importance=0.6,
            tags=["dev", md["kind"], str(label)],
            metadata={"project_history_node": name, "kind": md["kind"],
                      "key": label, "date": md.get("date", ""),
                      "loopholes": md.get("loopholes", []),
                      "paths": node["sources"]},
            create_episode=False,
        )
        timeline_engine.add_event(event)
        emitted.append(event.event_id)
    return emitted


def write_nodes(nodes: List[Dict[str, Any]], emit: bool = True,
                edges: List[Dict[str, Any]] | None = None) -> Dict[str, Any]:
    """Batch-write nodes (and optional edges) through topic_ops."""
    spec = {"topic": TOPIC, "nodes": nodes, "edges": edges or []}
    with tempfile.TemporaryDirectory(prefix="kernel_history_") as tmp:
        path = Path(tmp) / "batch.json"
        path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(CLI), "batch", "--file", str(path),
             "--topic", TOPIC, "--json"],
            cwd=ROOT, capture_output=True, text=True)
    result = {"returncode": proc.returncode, "planned": len(nodes),
              "stderr": proc.stderr.strip()}
    if proc.returncode == 0:
        changes = json.loads(proc.stdout).get("changes", [])
        added = [c["name"] for c in changes if c.get("kind") == "node_added"]
        result["added"] = len(added)
        result["edges_added"] = sum(1 for c in changes
                                    if c.get("kind") == "edge_added")
        result["skipped"] = sum(1 for c in changes
                                if c.get("kind") not in ("node_added", "edge_added"))
        result["events"] = len(emit_timeline_events(added, nodes)) if emit else 0
    return result


def nodes_from_kernel(kinds: set | None = None) -> List[Dict[str, Any]]:
    """Read canonical nodes back from kernel.db (read-only)."""
    from kernel.memory.memory_engine import memory_engine
    out = []
    for oid in memory_engine.list_objects_ro("semantic"):
        data = memory_engine.load_object_ro("semantic", oid)
        if (not isinstance(data, dict) or data.get("topic_id") != TOPIC
                or not data.get("node_id")):
            continue  # edges also carry topic_id
        md = data.get("metadata") or {}
        if kinds and md.get("kind") not in kinds:
            continue
        out.append(data)
    return out


def render_iteration_sections(iterations: List[Dict[str, Any]]) -> List[str]:
    """Format iteration sections only — shared by full and scoped regeneration."""
    lines: List[str] = []
    for n in sorted(iterations, key=lambda d: d["metadata"].get("iteration", 0)):
        lines += [f"## {n['title']}", "",
                  n["metadata"].get("body", "").strip(), ""]
    return lines


def render_iteration_log(iterations: List[Dict[str, Any]],
                         seeds: List[Dict[str, Any]]) -> str:
    head = [
        "# Iteration Log (Level 1) — generated view",
        "",
        "> **GENERATED** from the kernel `project_history` topic by "
        "`scripts/dev/render_iteration_log.py` — do not hand-edit.",
        "> Active source: `data/kernel.db` (`project_history` nodes, "
        "`kind=iteration_log`) + `dev_change` timeline events.",
        "> Add an entry with `scripts/dev/record_iteration.py --spec <file.json>`.",
        "",
    ]
    lines = list(head)
    if seeds:
        lines += ["## Seed entries (migrated from the pre-kernel log)", ""]
        for s in sorted(seeds, key=lambda d: d["metadata"].get("date", "")):
            lines += [f"### {s['title']}", "", s["metadata"].get("body", ""), ""]
    lines += render_iteration_sections(iterations)
    return "\n".join(lines).rstrip() + "\n"
