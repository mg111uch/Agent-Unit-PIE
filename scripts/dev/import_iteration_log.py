#!/usr/bin/env python3
"""Mirror 04_iteration_log.md entries into the kernel `project_history` topic.

Parses `## Iteration N — YYYY-MM-DD (tag)` headings and emits one node per
iteration through `topic_ops.py batch` (single hydrate/export, SQLite canonical;
graph.json stays derived). Node names are the heading text, so re-runs are
idempotent via topic_store.add_node's duplicate-name skip.

Usage:
  conda run -n myenv python scripts/dev/import_iteration_log.py            # dry run
  conda run -n myenv python scripts/dev/import_iteration_log.py --write \
      [--since 30] [--last 5] [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
LOG = ROOT / "system_devpt_reports" / "04_iteration_log.md"
TOPIC = "project_history"
CLI = ROOT / "scripts" / "kernel" / "topic_ops.py"
HEADING = re.compile(
    r"^## Iteration\s+(\d+)\s+[—–-]\s+(\d{4}-\d{2}-\d{2})(?:\s+\(([^)]*)\))?\s*$")
ID_RE = re.compile(r"\b[A-Z]{2,6}-\d{2}\b")


def _plain(text: str) -> str:
    text = re.sub(r"^\*\*[^*]*:\*\*\s*", "", text.strip())
    text = re.sub(r"^[-*]\s+", "", text)
    return text.strip()


def _field(body: List[str], label: str) -> str:
    for line in body:
        m = re.match(rf"^\*\*{label}[^*]*:\*\*\s*(.+)$", line.strip())
        if m:
            return _plain(m.group(1))
    return ""


def _register_ids(body: List[str]) -> List[str]:
    ids: List[str] = []
    in_section = False
    for line in body:
        if line.startswith("### "):
            in_section = line.strip().lower().startswith("### register changes")
            continue
        if in_section and line.strip().startswith("- "):
            for hit in ID_RE.findall(line):
                if hit not in ids:
                    ids.append(hit)
    return ids


def parse_iterations(path: Path = LOG) -> List[Dict[str, Any]]:
    """Return one batch-spec node per numbered iteration (no DB access)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    out: List[Dict[str, Any]] = []
    i = 0
    while i < len(lines):
        m = HEADING.match(lines[i].strip())
        if not m:
            i += 1
            continue
        number, date, tag = int(m.group(1)), m.group(2), (m.group(3) or "").strip()
        j = i + 1
        body: List[str] = []
        while j < len(lines) and not lines[j].startswith("## "):
            body.append(lines[j])
            j += 1
        goal = _field(body, "Goal")
        outcome = _field(body, "Outcome")
        premise = " ".join(f"{label}: {value}" for label, value in
                           (("Goal", goal), ("Outcome", outcome)) if value)[:500]
        if not premise:
            premise = next((_plain(x) for x in body if x.strip()), f"Iteration {number}")
        loopholes: List[str] = []
        for hit in ID_RE.findall(tag) + _register_ids(body):
            if hit not in loopholes:
                loopholes.append(hit)
        out.append({
            "name": lines[i].strip()[3:],
            "side": "argument",
            "type": "argument",
            "premise": premise,
            "sources": [f"system_devpt_reports/04_iteration_log.md#iteration-{number}"],
            "confidence": 1.0,
            "metadata": {
                "kind": "iteration_log",
                "iteration": number,
                "date": date,
                "tag": tag,
                "outcome_summary": outcome[:200],
                "loopholes": loopholes,
            },
        })
        i = j
    return out


def build_args(argv: List[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true",
                   help="actually write (default is a read-only dry run)")
    p.add_argument("--since", type=int, default=None, help="iterations >= N")
    p.add_argument("--last", type=int, default=None, help="only the last N iterations")
    p.add_argument("--json", action="store_true")
    return p.parse_args(argv)


def emit_timeline_events(names: List[str], nodes: List[Dict[str, Any]]) -> List[str]:
    """Emit one thin dev_change event per newly added node (pointer, not copy).

    `create_episode=False`: an iteration summary is already compressed knowledge,
    not a raw episodic finding, so no duplicate Episode is created.
    """
    from kernel.events.event_engine import event_engine
    from kernel.events.timeline_engine import timeline_engine

    by_name = {n["name"]: n for n in nodes}
    emitted: List[str] = []
    for name in names:
        node = by_name[name]
        md = node["metadata"]
        number = md["iteration"]
        event = event_engine.create_event(
            event_type="dev_change",
            title=f"Iteration {number}: {md['tag'] or 'iteration close'}",
            description=node["premise"],
            source_unit_id="agent",
            category="development",
            subtype="iteration_close",
            importance=0.6,
            tags=["dev", "iteration_log", f"iteration_{number}"],
            metadata={
                "project_history_node": name,
                "iteration": number,
                "date": md["date"],
                "loopholes": md["loopholes"],
                "paths": node["sources"],
            },
            create_episode=False,
        )
        timeline_engine.add_event(event)
        emitted.append(event.event_id)
    return emitted


def main(argv: List[str] | None = None) -> int:
    args = build_args(argv)
    nodes = parse_iterations()
    if args.since is not None:
        nodes = [n for n in nodes if n["metadata"]["iteration"] >= args.since]
    if args.last is not None:
        nodes = nodes[-args.last:]
    spec = {"topic": TOPIC, "nodes": nodes}
    summary = {
        "topic": TOPIC, "source": str(LOG.relative_to(ROOT)),
        "planned": len(nodes), "write": args.write,
        "names": [n["name"] for n in nodes],
    }
    if not args.write:
        if args.json:
            print(json.dumps({**summary, "spec": spec}, indent=2))
        else:
            print(f"DRY RUN — {len(nodes)} iteration node(s) for {TOPIC} "
                  f"(no DB written; graph.json stays derived)")
            for name in summary["names"]:
                print(f"  {name}")
            print("Re-run with --write to persist through topic_ops.py batch.")
        return 0
    with tempfile.TemporaryDirectory(prefix="iter_log_") as tmp:
        spec_file = Path(tmp) / "batch.json"
        spec_file.write_text(json.dumps(spec, indent=2), encoding="utf-8")
        cmd = [sys.executable, str(CLI), "batch", "--file", str(spec_file),
               "--topic", TOPIC, "--json"]
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    emitted: List[str] = []
    emit_error = ""
    if proc.returncode == 0:
        try:
            payload = json.loads(proc.stdout)
            added = [c["name"] for c in payload.get("changes", [])
                     if c.get("kind") == "node_added" and c.get("topic") == TOPIC]
            emitted = emit_timeline_events(added, nodes)
        except Exception as e:
            emit_error = f"timeline event emit failed: {e}"
            print(emit_error, file=sys.stderr)
    summary["timeline_events"] = len(emitted)
    if emit_error:
        summary["error"] = emit_error
    if args.json:
        print(json.dumps({**summary, "stdout": proc.stdout,
                          "stderr": proc.stderr}, indent=2))
    else:
        print(proc.stdout, end="")
        if proc.stderr:
            print(proc.stderr, end="", file=sys.stderr)
        print(f"Mirrored {len(nodes)} iteration node(s) into {TOPIC} "
              f"({len(emitted)} timeline event(s), exit {proc.returncode}).")
    return proc.returncode or (1 if emit_error else 0)


if __name__ == "__main__":
    sys.exit(main())
