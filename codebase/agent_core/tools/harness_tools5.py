"""Harness tools batch 5 (2026-12-17, session-optimization suggestions doc).

- sm_overview: every active workflow state (handout/council_cycle/
  batch_authoring/context_pack/auto_improvement) in ONE compact call —
  replaces per-graph `handout_sm status` shell round-trips at session start
  and mid-flight checks. `session_delta` covers handouts/CI/closures but
  no SM graph states.
- rename_refactor: reference-count plan -> exact replace-all apply ->
  zero-hit verify, over workspace text trees. Hand-rolled twice as
  throwaway scripts in the Batch 11 council session (ARCH_REVIEW and
  IMPL_REPORT renames); the chain composes grep/edit primitives so the
  plan/apply/verify loop is one call with dry-run by default.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict

from agent_core.tools.harness_tools import ROOT, _abs, _err, _ok

_GRAPH_BY_PREFIX = {
    "handout": "handout_implementation.json",
    "council_cycle": "council_cycle.json",
    "batch_authoring": "batch_authoring.json",
    "context_pack": "context_pack.json",
    "auto_improvement": "auto_improvement.json",
}
_DEFAULT_PREFIXES = ["handout", "council_cycle", "batch_authoring",
                     "context_pack", "auto_improvement"]
_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".opencode"}
_TEXT_EXTS = {".py", ".md", ".ts", ".js", ".json", ".txt", ".yaml", ".yml", ".css", ".html"}


def _params(input_data) -> Dict[str, Any]:
    return input_data if isinstance(input_data, dict) else (input_data or {})


def sm_overview(input_data=None):
    """Compact status of all active SM states across known workflow graphs."""
    p = _params(input_data)
    prefixes = p.get("prefixes") or _DEFAULT_PREFIXES
    db_path = _abs(str(p.get("db_path") or "data/kernel.db"))
    if not db_path.exists():
        return _err(f"kernel db not found: {db_path}")
    rows = []
    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            allrows = con.execute(
                "SELECT simulator, current, history_json, outputs_json "
                "FROM workflow_states").fetchall()
        finally:
            con.close()
    except sqlite3.Error as exc:
        return _err(f"workflow_states unreadable: {exc}")
    from development.workflow_engine import WorkflowEngine
    for sim, current, hist_json, out_json in sorted(allrows):
        prefix = sim.split(":", 1)[0]
        if prefix not in prefixes:
            continue
        history = json.loads(hist_json or "[]")
        outputs = json.loads(out_json or "{}")
        entry = {"key": sim, "current": current,
                 "history_len": len(history),
                 "last_token": outputs.get("last_token"),
                 "produced_keys": sorted(outputs.keys())}
        graph_name = _GRAPH_BY_PREFIX.get(prefix)
        if graph_name:
            gp = ROOT / "data/workflows" / graph_name
            if gp.exists():
                eng = WorkflowEngine(simulator=sim, persist=False)
                eng.load_json(gp)
                eng.current = current
                eng.history = history
                eng.outputs = outputs
                entry["allowed"] = eng.allowed()
                entry["graph"] = graph_name
        rows.append(entry)
    return _ok({"states": rows, "total": len(rows)})


def _rename_in_tree(base: Path, old: str, new: str, dry_run: bool) -> Dict[str, int]:
    """Count (and optionally apply) exact replacements under base. Shared by
    the tool wrapper and tests (tmp dirs)."""
    counts: Dict[str, int] = {}
    bases = [base] if base.is_file() else sorted(
        q for q in base.rglob("*") if q.is_file()
        and q.suffix in _TEXT_EXTS
        and not (set(q.parts) & _SKIP_DIRS))
    for f in bases:
        try:
            text = f.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        n = text.count(old)
        if not n:
            continue
        counts[str(f)] = n
        if not dry_run:
            f.write_text(text.replace(old, new), encoding="utf-8")
    return counts


def rename_refactor(input_data=None):
    """Plan/apply/verify a literal rename across workspace text trees.

    dry_run=true (default) returns per-file occurrence counts only.
    Apply rewrites files, then re-counts to prove zero remaining hits.
    """
    p = _params(input_data)
    old = str(p.get("old") or "")
    new = str(p.get("new") or "")
    if (len(old) < 4 and not p.get("allow_short")) or not new or old == new:
        return _err("rename_refactor needs old (len>=4, or allow_short=true "
                    "with explicit paths) != new (both non-empty)")
    dry_run = bool(p.get("dry_run", True))
    rel_paths = p.get("paths") or ["."]
    if p.get("allow_short") and not p.get("paths"):
        return _err("allow_short requires explicit paths (short-token mode "
                    "must be scoped, never workspace-wide)")
    counts: Dict[str, int] = {}
    for rel in rel_paths:
        base = _abs(str(rel))
        if not base.exists():
            return _err(f"path not found: {rel}")
        sub = _rename_in_tree(base, old, new, dry_run)
        for f, n in sub.items():
            try:
                counts[str(Path(f).relative_to(ROOT))] = n
            except ValueError:
                counts[f] = n
    result = {"dry_run": dry_run, "old": old, "new": new,
              "files": counts, "total_replacements": sum(counts.values()),
              "files_touched": len(counts)}
    if not dry_run:
        remaining = 0
        for rel in rel_paths:
            remaining += sum(_rename_in_tree(_abs(str(rel)), old, new, True).values())
        result["remaining_hits"] = remaining
    return _ok(result)
