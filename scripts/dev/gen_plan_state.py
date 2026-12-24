#!/usr/bin/env python3
"""GENERATED non-authoritative PLAN_STATE sidecar renderer (ARCH-D01).

Renders `kernel.db` `project_history` nodes with metadata `kind=handout_log`
to a markdown table sidecar. `PLAN_STATE.md` remains authoritative until the
migration decision; this script never writes PLAN_STATE.md.

    python scripts/dev/gen_plan_state.py [--out PATH]
        [--strict-compare] [--strict]

`--strict-compare` parses current PLAN_STATE.md table rows and reports
cell-level diffs (report-only, exit 0). `--strict` additionally exits 1 when
diffs are non-zero.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "data/kernel.db"
PLAN_STATE = ROOT / "system_devpt_reports/sim_twn/PLAN_STATE.md"
DEFAULT_OUT = PLAN_STATE.with_name("PLAN_STATE.generated.md")
TOPIC = "project_history"
HANDOUT_RE = re.compile(r"^(H\d+|D_\d+)$")
H_RE = re.compile(r"^H(\d+)$")
D_RE = re.compile(r"^D_(\d+)$")
DETAIL_MAX = 200
COLUMNS = ("ID", "Title", "Status-ish", "Date", "Detail")


def _truncate(text: str, limit: int = DETAIL_MAX) -> str:
    flat = " ".join(str(text or "").split())
    if len(flat) <= limit:
        return flat
    return flat[: max(0, limit - 1)].rstrip() + "…"


def _first_line(body: str) -> str:
    for line in str(body or "").splitlines():
        if line.strip():
            return _truncate(line.strip())
    return ""


def _parse_table_body(body: str):
    """Return stripped cells if body is a pipe-delimited PLAN_STATE row."""
    s = str(body or "").strip()
    if not (s.startswith("|") and s.endswith("|")):
        return None
    inner = s[1:-1]
    cells = [c.strip() for c in inner.split("|", 4)]
    if len(cells) >= 4 and HANDOUT_RE.match(cells[0]):
        return cells
    return None


def _id_key(hid: str, date: str, node_id: str):
    m = H_RE.match(hid)
    if m:
        return (0, int(m.group(1)), hid, date, node_id)
    m = D_RE.match(hid)
    if m:
        return (1, int(m.group(1)), hid, date, node_id)
    return (2, 0, hid, date, node_id)


def load_handout_nodes(db_path: Path | str = DEFAULT_DB) -> list[dict]:
    """Read handout_log nodes from kernel.db in strict read-only mode."""
    path = Path(db_path)
    uri = f"file:{path.resolve()}?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    try:
        rows = con.execute(
            "SELECT node_id, title, metadata_json FROM semantic_nodes "
            "WHERE topic_id = ?", (TOPIC,)).fetchall()
    finally:
        con.close()
    out = []
    for node_id, title, metadata_json in rows:
        try:
            md = json.loads(metadata_json or "{}")
        except (TypeError, ValueError):
            continue
        if not isinstance(md, dict) or md.get("kind") != "handout_log":
            continue
        hid = str(md.get("handout") or "").strip()
        if not HANDOUT_RE.match(hid):
            continue
        out.append({
            "node_id": str(node_id),
            "handout": hid,
            "title": str(md.get("title") or title or ""),
            "date": str(md.get("date") or ""),
            "status": str(md.get("status") or ""),
            "body": str(md.get("body") or ""),
        })
    return out


def row_cells(node: dict) -> list[str]:
    """Return the five rendered cells for one handout_log node."""
    hid = str(node.get("handout") or "").strip()
    title = str(node.get("title") or "").strip()
    date = str(node.get("date") or "").strip()
    status = str(node.get("status") or "").strip()
    body = str(node.get("body") or "").strip()
    parsed = _parse_table_body(body)

    # Full PLAN_STATE row: reuse its five cells verbatim.
    if parsed is not None and len(parsed) >= 5:
        return parsed[:5]

    # Partial imported row: body cell 3 supplies status; cell 5 unavailable.
    if parsed is not None:
        if parsed[2]:
            status = parsed[2]
        if not date and parsed[3]:
            date = parsed[3]
        if not title and parsed[1]:
            title = parsed[1]
        detail = _truncate(body)
    else:
        # Section-era note: metadata title/date + body first line.
        detail = _first_line(body)
    if not status:
        status = "—"
    if not detail:
        detail = "—"
    # Keep ordinary markdown table cells valid.
    title = title.replace("|", "\\|")
    status = status.replace("|", "\\|")
    detail = detail.replace("|", "\\|")
    return [hid, title, status, date, detail]


def build_rows(nodes: list[dict]) -> list[dict]:
    rows = []
    for node in nodes:
        cells = row_cells(node)
        hid = str(node.get("handout") or cells[0])
        rows.append({
            "id": hid,
            "cells": cells,
            "node_id": str(node.get("node_id") or ""),
            "date": str(node.get("date") or ""),
        })
    rows.sort(key=lambda r: _id_key(r["id"], r["date"], r["node_id"]))
    return rows


def render_markdown(rows: list[dict]) -> str:
    lines = [
        "# PLAN_STATE.generated",
        "",
        "> **GENERATED sidecar — non-authoritative.** Rendered from "
        "`data/kernel.db` (`project_history` / `handout_log` nodes) by "
        "`scripts/dev/gen_plan_state.py`. `PLAN_STATE.md` remains "
        "authoritative until the migration decision.",
        "",
        f"Rows: {len(rows)} · sorted by numeric handout id (H first, then D_###).",
        "",
        "| " + " | ".join(COLUMNS) + " |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        cells = [str(c).replace("|", "\\|") if "\\|" not in str(c) else str(c)
                 for c in row["cells"]]
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    return "\n".join(lines)


def parse_plan_state_rows(path: Path | str = PLAN_STATE) -> dict[str, list[list[str]]]:
    rows: dict[str, list[list[str]]] = {}
    try:
        text = Path(path).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return rows
    for line in text.splitlines():
        s = line.strip()
        if not (s.startswith("|") and s.endswith("|")):
            continue
        inner = s[1:-1]
        cells = [c.strip() for c in inner.split("|", 4)]
        if len(cells) >= 5 and HANDOUT_RE.match(cells[0]):
            rows.setdefault(cells[0], []).append(cells[:5])
    return rows


def compare_rows(rows: list[dict],
                 plan_rows: dict[str, list[list[str]]]) -> dict:
    pending = {hid: list(cells) for hid, cells in plan_rows.items()}
    cell_diffs: list[dict] = []
    missing_in_plan: list[str] = []
    for row in rows:
        hid = row["id"]
        cells = row["cells"]
        candidates = pending.get(hid)
        if not candidates:
            missing_in_plan.append(hid)
            continue
        plan_cells = candidates.pop(0)
        for col, gen_val, plan_val in zip(COLUMNS, cells, plan_cells):
            if gen_val != plan_val:
                cell_diffs.append({
                    "id": hid, "column": col,
                    "generated": gen_val, "plan_state": plan_val})
    missing_in_generated = [hid for hid, left in pending.items() if left]
    diff_count = (len(cell_diffs) + len(missing_in_plan)
                  + len(missing_in_generated))
    return {
        "diff_count": diff_count,
        "cell_diffs": len(cell_diffs),
        "missing_in_plan": missing_in_plan,
        "missing_in_generated": missing_in_generated,
        "diffs": cell_diffs[:20],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", default=str(DEFAULT_DB),
                    help="kernel SQLite database (read-only)")
    ap.add_argument("--out", default=str(DEFAULT_OUT),
                    help="generated sidecar path")
    ap.add_argument("--plan-state", default=str(PLAN_STATE),
                    help="authoritative PLAN_STATE.md path for compare")
    ap.add_argument("--strict-compare", action="store_true",
                    help="report cell-level diffs vs PLAN_STATE.md (exit 0)")
    ap.add_argument("--strict", action="store_true",
                    help="compare and exit 1 when any diff is reported")
    a = ap.parse_args(argv)
    try:
        nodes = load_handout_nodes(a.db)
        rows = build_rows(nodes)
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_markdown(rows), encoding="utf-8")
        summary = {
            "ok": True,
            "out": str(out),
            "rows": len(rows),
            "db": str(a.db),
        }
        rc = 0
        if a.strict_compare or a.strict:
            cmp = compare_rows(rows, parse_plan_state_rows(a.plan_state))
            summary.update({
                "strict_compare": True,
                "diffs": cmp["diff_count"],
                "cell_diffs": cmp["cell_diffs"],
                "missing_in_plan": len(cmp["missing_in_plan"]),
                "missing_in_generated": len(cmp["missing_in_generated"]),
                "missing_in_plan_ids": cmp["missing_in_plan"],
                "missing_in_generated_ids": cmp["missing_in_generated"],
            })
            if a.strict and cmp["diff_count"] > 0:
                rc = 1
    except Exception as exc:
        summary = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        rc = 1
    print(json.dumps(summary, indent=2, sort_keys=True))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
