"""Harness tools batch 4 (2026-12-15, Batch 10 session-optimization pass).

Novel tools from batch10_session_optimization_suggestions (cross-checked vs
the agent_core README catalog — none duplicates an existing name):
- job_once: generalized orchestrator one-shot (submit raw entrypoint with
  flag-only args -> worker --once -> status/log tail). gates_run covers the
  gates job only; custom analysis jobs kept hitting the template-override
  and argv-duplication traps by hand.
- ci_run: execute a ci_local tier and return failed steps + nodeids +
  slowest steps only (gate_triage classifies existing records; nothing
  executed CI before).
- symbol_body: fresh on-disk AST body fetch (file_skeleton gives ranges,
  get_symbol reads the possibly-stale code_rag atlas).
- db_logical_hash: sqlite iterdump sha256 (store-untouched proofs).
- graph_validate: workflow contract validation in one call.
- handout_close_prep: assemble a close_handout payload from compact
  structured fields (criteria verdicts etc.) — the boilerplate assembly
  was the largest repeated token sink of the H83-H87 session.
Not adopted-but-existing tools are nudged via hooks instead (see
.opencode/plugins/tool-guard): handout_drive, structured_read, gate_triage.
"""
from __future__ import annotations

import ast
import datetime
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

from agent_core.tools.harness_tools import ROOT, _abs, _err, _ok
from agent_core.tools.harness_tools3 import _loads_json


def _params(input_data) -> Dict[str, Any]:
    return input_data if isinstance(input_data, dict) else (input_data or {})


# ---------------------------------------------------------------- job_once

def job_once(input_data=None):
    """Submit a raw orchestrator job (no --type: templates override
    entrypoint/args), run worker --once, return status + log tail.

    args are flag-only strings (e.g. ["--n", "512", "--json"]); the harness
    owns argv construction (--arg=--flag form) so the entrypoint-prepend
    duplication trap cannot occur. Honest about FIFO: worker may run an
    older queued job first — worker_job_id reports which job actually ran.
    """
    p = _params(input_data)
    entry = str(p.get("entrypoint") or "")
    if not entry:
        return _err("job_once needs entrypoint", "e.g. scripts/sim/engine/run_regimes.py")
    args = [str(a) for a in (p.get("args") or [])]
    submit = [sys.executable, "scripts/ops/orchestrator.py", "submit",
              "--entrypoint", entry]
    if p.get("force"):
        submit.append("--force")
    for a in args:
        submit.append(f"--arg={a}" if a.startswith("-") else "--arg")
        if not a.startswith("-"):
            submit.append(a)
    if p.get("dry_run"):
        return _ok({"plan": submit, "ran": False})
    timeout = int(p.get("timeout_s") or 900)
    try:
        s = subprocess.run(submit, cwd=str(ROOT), capture_output=True,
                           text=True, timeout=180)
        info = _loads_json(s.stdout or "")
    except Exception as e:
        return _err(f"orchestrator submit failed: {e}")
    job_id = info.get("job_id")
    if not job_id:
        return _err(f"submit returned no job_id: {info}")
    worker: dict = {}
    try:
        w = subprocess.run([sys.executable, "scripts/ops/orchestrator.py",
                            "worker", "--once"], cwd=str(ROOT),
                           capture_output=True, text=True, timeout=timeout)
        worker = _loads_json(w.stdout or "")
    except Exception as e:
        worker = {"error": str(e)}
    state = info.get("state")
    log_tail: List[str] = []
    logp = ROOT / "data/orchestrator_logs" / f"{job_id}.log"
    if logp.exists():
        log_tail = logp.read_text(errors="ignore").splitlines()[-15:]
    return _ok({"job_id": job_id, "deduped": bool(info.get("deduped")),
                "worker_ran_job": worker.get("job_id"),
                "worker_state": worker.get("state"),
                "submitted_state": state, "log_tail": log_tail,
                "fifo_note": "worker --once is FIFO; worker_ran_job may differ "
                             "from job_id when older jobs were queued"})


# ---------------------------------------------------------------- ci_run

def ci_run(input_data=None):
    """Execute a ci_local tier; return failures + nodeids + slowest steps only."""
    p = _params(input_data)
    tier = str(p.get("tier") or "delta")
    cmd = [sys.executable, "scripts/ops/ci_local.py", "--tier", tier]
    changed = [str(c) for c in (p.get("changed") or [])]
    if changed:
        cmd += ["--changed", *changed]
    if p.get("dry_run"):
        return _ok({"plan": cmd, "ran": False})
    timeout = int(p.get("timeout_s") or 1500)
    try:
        r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,
                           timeout=timeout)
    except subprocess.TimeoutExpired:
        return _err(f"ci_run tier={tier} timed out after {timeout}s")
    rec_name = "ci_local_run.delta.json" if tier == "delta" else "ci_local_run.json"
    rec_path = ROOT / "system_devpt_reports/sim_twn" / rec_name
    failed, slowest, skipped_tests = [], [], []
    skipped_reasons: Dict[str, int] = {}
    overall = "unknown"
    if rec_path.exists():
        try:
            rec = json.loads(rec_path.read_text())
            overall = rec.get("overall", "unknown")
            for st in rec.get("steps", []):
                if st.get("status") != "pass":
                    failed.append({
                        "step": st.get("name"),
                        "nodeids": re.findall(r"FAILED (\S+)", st.get("summary") or ""),
                        "tail": (st.get("summary") or "").strip().splitlines()[-3:]})
                if st.get("duration_s"):
                    slowest.append({"step": st.get("name"),
                                    "duration_s": st.get("duration_s")})
                for sk in st.get("skipped_tests") or []:
                    reason = str(sk.get("reason") or "unknown")
                    skipped_tests.append({"test": sk.get("test"),
                                          "reason": reason,
                                          "step": st.get("name")})
                    skipped_reasons[reason] = skipped_reasons.get(reason, 0) + 1
            slowest.sort(key=lambda s: -(s["duration_s"] or 0))
        except Exception:
            pass
    return _ok({"tier": tier, "overall": overall, "rc": r.returncode,
                "failed_steps": failed, "slowest": slowest[:5],
                "skipped_tests": skipped_tests[:100],
                "skipped_count": len(skipped_tests),
                "skipped_reasons": dict(sorted(skipped_reasons.items())),
                "record": str(rec_path.relative_to(ROOT)) if rec_path.exists() else None})


# ---------------------------------------------------------------- symbol_body

def symbol_body(input_data=None):
    """Return one symbol's exact source lines from the on-disk file (AST).

    Supports dotted `Class.method`. Fresh-parse based — no atlas staleness."""
    p = _params(input_data)
    rel, sym = str(p.get("path") or ""), str(p.get("symbol") or "")
    if not rel or not sym:
        return _err("symbol_body needs path + symbol")
    fp = _abs(rel)
    if not fp.is_file():
        return _err(f"file not found: {rel}")
    try:
        tree = ast.parse(fp.read_text(encoding="utf-8"))
    except SyntaxError as e:
        return _err(f"parse error in {rel}: {e}")
    lines = fp.read_text(encoding="utf-8").splitlines()
    parts = sym.split(".")

    def find(nodes, name):
        for n in nodes:
            if getattr(n, "name", None) == name and isinstance(
                    n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                return n
        return None

    node = find(tree.body, parts[0])
    if node is not None and len(parts) == 2:
        child = find(node.body, parts[1]) if isinstance(node, ast.ClassDef) else None
        if child is not None:
            node = child
    if node is None:
        return _err(f"symbol {sym} not found at top level of {rel}",
                    "use file_skeleton for the symbol inventory")
    src = "\n".join(lines[node.lineno - 1:node.end_lineno])
    truncated = len(src) > 12000
    return _ok({"path": rel, "symbol": sym, "start_line": node.lineno,
                "end_line": node.end_lineno, "kind": type(node).__name__,
                "source": src[:12000] + ("\n[... truncated ...]" if truncated else "")})


# ---------------------------------------------------------------- db hash

def db_logical_hash(input_data=None):
    """Logical-content sha256 of a sqlite store (sorted iterdump)."""
    p = _params(input_data)
    rel = str(p.get("path") or "")
    if not rel:
        return _err("db_logical_hash needs path")
    fp = _abs(rel)
    if not fp.is_file():
        return _err(f"db not found: {rel}")
    con = sqlite3.connect(f"file:{fp}?mode=ro", uri=True)
    try:
        h = hashlib.sha256()
        tables = {}
        for line in con.iterdump():
            h.update(line.encode() + b"\n")
        for (t,) in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
            tables[t] = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        return _ok({"path": rel, "sha256": h.hexdigest(), "tables": tables})
    finally:
        con.close()


# ---------------------------------------------------------------- graph validate

def graph_validate(input_data=None):
    """Validate a workflow graph JSON against development.contracts."""
    p = _params(input_data)
    rel = str(p.get("path") or "")
    if not rel:
        return _err("graph_validate needs path")
    fp = _abs(rel)
    if not fp.is_file():
        return _err(f"graph not found: {rel}")
    try:
        data = json.loads(fp.read_text())
    except ValueError as e:
        return _err(f"graph JSON unreadable: {e}")
    try:
        from development.contracts import validate_workflow
    except Exception as e:
        return _err(f"contracts import failed: {e}")
    ok, errs = validate_workflow(data)
    return _ok({"path": rel, "ok": bool(ok), "errors": list(errs),
                "nodes": len(data.get("nodes") or [])})


# ---------------------------------------------------------------- close prep

def handout_close_prep(input_data=None):
    """Assemble a close_handout payload from compact structured fields.

    The §10/PLAN_STATE/spec boilerplate is mechanical; supply only substance:
    criteria=[{id, verdict, evidence}], sections=[{heading, body}],
    open_items=[...], plus title/status/date/detail for the PLAN_STATE row
    and an iteration_spec dict (passed through, skeleton-filled defaults).
    Returns {payload, warnings} ready for close_handout(dry_run) -> confirm.
    """
    p = _params(input_data)
    handout = str(p.get("handout") or "")
    if not handout:
        return _err("handout_close_prep needs handout (e.g. 'H88')")
    num = handout.lstrip("H")
    date = str(p.get("date") or datetime.date.today().isoformat())
    verdict = str(p.get("verdict") or "PASS")
    warnings: List[str] = []
    crit_bits = []
    for c in p.get("criteria") or []:
        crit_bits.append(f"{c.get('id')} {c.get('verdict', 'MET')} ({c.get('evidence', '')})")
    lines = [f"### {handout} — {verdict} — {date}", ""]
    if crit_bits:
        lines.append(f"Criteria {num}-1…{num}-{len(crit_bits)}: " + " · ".join(crit_bits))
        lines.append("")
    for sec in p.get("sections") or []:
        lines.append(str(sec.get("heading") or "").strip())
        lines.append("")
        lines.append(str(sec.get("body") or "").strip())
        lines.append("")
    oi = p.get("open_items") or []
    if oi:
        lines.append("Open items: " + "; ".join(str(x) for x in oi) + ".")
        lines.append("")
    dev = p.get("deviations") or []
    if dev:
        lines.append("Deviations: " + "; ".join(str(x) for x in dev) + ".")
        lines.append("")
    section10 = "\n".join(lines).strip() + "\n"
    row = (f"| {handout} | {p.get('title', '')} | **{p.get('status_line', 'complete')}** "
           f"| {date} | {p.get('detail', '')} |") if p.get("title") else None
    if not row:
        warnings.append("no title given: plan_state_row omitted")
    spec = dict(p.get("iteration_spec") or {})
    # record_iteration.build_node hard-requires iteration+date (KeyError
    # mid-transaction, 2026-12-17 H90 close); date defaults to the close
    # date, the rest warn here instead of failing after writes apply.
    spec.setdefault("date", date)
    for key in ("iteration", "goal", "outcome"):
        if key not in spec:
            warnings.append(f"iteration_spec missing '{key}' (close_handout may reject)")
    payload: Dict[str, Any] = {
        "handout_path": p.get("handout_path"),
        "section10": section10,
        "plan_state_row": row,
        "plan_state_after": p.get("plan_state_after"),
        "iteration_spec": spec,
        "regen_brief": True, "parity_check": True, "dry_run": True,
    }
    return _ok({"payload": payload, "warnings": warnings,
                "next": "call close_handout(payload) dry-run, then confirm with draft_token"})
