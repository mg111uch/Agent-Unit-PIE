"""Harness tools batch 2 (2026-12-13, session-optimization pass).

Novel tools that do not duplicate the existing catalog (116 tools —
see agent_core README): handout_drive (multi-node SM advance),
gate_triage (CI failure classification), artifact_digest (counts-first
caps for big JSON/YAML artifacts), json_patch_lines (format-safe JSON
list edits), fetch_once (download-once cache with PDF text), 
derived_regen (derivative-regeneration chain), harvest_facts
(post-chat mechanical fact extraction into session_summary facts).
Split from harness_tools.py (already >800 lines) per the 500-LOC rule.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

from agent_core.tools.harness_tools import ROOT, _abs, _err, _ok


def _params(input_data) -> Dict[str, Any]:
    return input_data if isinstance(input_data, dict) else (input_data or {})


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


# ---------------------------------------------------------------- handout_drive

def handout_drive(input_data=None):
    """Advance a handout SM through multiple nodes in one call.

    steps=[{target, success, produced}] (or produced_file: JSON list on
    disk). Stops at the first failed advance and returns the compact
    trajectory — the 9-call SM sequence becomes 1 call. Single-step
    needs stay with handout_step.
    """
    from agent_core.tools.harness_tools import handout_step
    p = _params(input_data)
    steps = list(p.get("steps") or [])
    if p.get("produced_file"):
        try:
            steps = json.loads(_abs(str(p["produced_file"])).read_text())
        except (OSError, ValueError) as e:
            return _err(f"produced_file unreadable: {e}")
    if not steps:
        return _err("handout_drive needs steps=[{target,success,produced}] or produced_file",
                    "example: [{target:'intake',success:'entered',produced:{packet:{}}}]")
    base = {"handout": p.get("handout"), "key": p.get("key"), "graph": p.get("graph")}
    done = []
    for i, st in enumerate(steps):
        r = handout_step({**base, "action": "advance",
                          "target": st.get("target"), "success": st.get("success"),
                          "produced": st.get("produced") or {}})
        ok = bool(getattr(r, "ok", False))
        detail = {}
        try:
            detail = json.loads(r.data) if getattr(r, "data", "") else {}
        except ValueError:
            detail = {}
        done.append({"step": i, "target": st.get("target"), "ok": ok,
                     "current": (detail.get("compact") or {}).get("current"),
                     "message": getattr(r, "message", "") or detail.get("error", "")})
        if not ok:
            return _ok({"ok": False, "stopped_at": i, "steps": done,
                        "note": "drive halted; fix the produced payload / token and resume"})
    return _ok({"ok": True, "steps": done,
                "current": done[-1]["current"] if done else None})


# ---------------------------------------------------------------- gate_triage

def _classify_step(step: dict) -> dict:
    name = str(step.get("name") or "")
    summ = str(step.get("summary") or "")
    low = (name + " " + summ).lower()
    nodeids = re.findall(r"FAILED (\S+)", summ)
    if "secret scan" in low and ".env" in summ:
        cls, action = "environmental_local_config", (
            "hit is on gitignored local .env* (server-required config): check "
            "gitignore+mtime vs baseline; do not treat as a code regression")
    elif "containment guard" in low and "block" in low:
        cls, action = "generated_file_growth", (
            "generated/derived file crossed a size cap: add a reasoned allow "
            "entry in commit_guard.json, never raise the global limit")
    elif "as-built" in low or "capability graph" in low or "doc parity" in low:
        cls, action = "stale_derivative", (
            "regenerate derivatives via derived_regen, then rerun this step only")
    elif "rules registry" in low:
        cls, action = "registry_drift", (
            "inspect PROBLEM lines; common causes: missing evidence_metric/"
            "min_evidence fields, descriptor gaps, BROKEN artifacts")
    elif any(k in low for k in ("full not-slow", "delta affected", "fast tier")):
        cls, action = "test_failures", (
            "rerun ONLY the failed nodeids (gate_loop), never the whole suite per fix; "
            "check expectation pins first (expectation_pin_scan)")
    elif "cached" in low:
        cls, action = "cache_artifact", "step was fingerprint-cached; failure is in inputs — inspect fingerprint inputs"
    else:
        cls, action = "unknown", "inspect the step summary/output, then classify manually"
    return {"step": name, "class": cls, "action": action,
            "evidence": summ[:300], "rerun_nodeids": nodeids}


def gate_triage(input_data=None):
    """Classify failures in a ci_local record (mine vs pre-existing vs
    generated-growth vs stale-derivative) with exact rerun nodeids.
    Without record=, picks the newest ci_local_run*.json record."""
    p = _params(input_data)
    reports = ROOT / "system_devpt_reports/sim_twn"
    if p.get("record"):
        path = _abs(str(p["record"]))
    else:
        cands = sorted(reports.glob("ci_local_run*.json"),
                       key=lambda q: q.stat().st_mtime, reverse=True)
        path = cands[0] if cands else None
    if path is None or not path.is_file():
        return _err("no CI record found", "pass record=<path to ci_local_run*.json>")
    try:
        rec = json.loads(path.read_text())
    except (OSError, ValueError) as e:
        return _err(f"CI record unreadable: {e}")
    failures = [_classify_step(s) for s in rec.get("steps") or []
                if s.get("status") != "pass"]
    return _ok({"record": _rel(path),
                "tier": rec.get("tier"), "overall": rec.get("overall"),
                "generated_at": rec.get("generated_at"),
                "failures": failures,
                "rerun_nodeids": sorted({n for f in failures for n in f["rerun_nodeids"]})})


# ---------------------------------------------------------------- artifact_digest

def _digest_value(v: Any, depth: int = 0) -> Any:
    if depth > 3:
        return f"<{type(v).__name__}>"
    if isinstance(v, dict):
        return {k: _digest_value(x, depth + 1) for k, x in list(v.items())[:40]}
    if isinstance(v, list):
        head = _digest_value(v[0], depth + 1) if v else None
        return {"len": len(v), "first": head}
    if isinstance(v, str):
        return v if len(v) <= 160 else v[:157] + f"…<{len(v)} chars>"
    return v


def artifact_digest(input_data=None):
    """Counts-first digest of a big JSON/YAML artifact: sha256+mtime,
    per-key shapes/counts, capped excerpts. Use before structured_read
    to learn select-paths without dumping whole files (gates.json,
    registries, manifests, brief JSON)."""
    p = _params(input_data)
    if not p.get("path"):
        return _err("artifact_digest needs path", "pass a workspace-relative artifact path")
    path = _abs(str(p["path"]))
    if not path.is_file():
        return _err(f"artifact not found: {path}")
    raw = path.read_bytes()
    doc: Any = None
    try:
        doc = json.loads(raw)
    except ValueError:
        try:
            import yaml
            doc = yaml.safe_load(raw)
        except Exception as e:
            return _err(f"not JSON/YAML or unreadable: {e}")
    body: Any = doc
    select = str(p.get("select") or "")
    if select:
        from agent_core.tools.harness_tools import _select
        body = {}
        for expr in [s.strip() for s in select.split(",") if s.strip()]:
            try:
                body[expr] = _select(doc, expr)
            except Exception as e:
                body[expr] = f"<select error: {e}>"
    return _ok({
        "path": _rel(path),
        "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
        "digest": _digest_value(body),
    })


# ---------------------------------------------------------------- json_patch_lines

def _compact_line(obj: Any, indent: str, comma: bool) -> str:
    return indent + json.dumps(obj, ensure_ascii=False) + ("," if comma else "")


def _detect_indent(text: str) -> int:
    for ln in text.splitlines()[1:]:
        if ln.startswith(" "):
            return max(1, len(ln) - len(ln.lstrip()))
    return 1


def _navigate(doc: Any, dotted: str) -> Any:
    node = doc
    for seg in (dotted or "").split("."):
        if not seg:
            continue
        if isinstance(node, dict) and seg in node:
            node = node[seg]
        elif isinstance(node, list) and seg.isdigit() and int(seg) < len(node):
            node = node[int(seg)]
        else:
            return None
    return node


def json_patch_lines(input_data=None):
    """Format-safe JSON edits. Ops:
    - {op:'set_fields', id:'X', id_field:'id', fields:{...}} — update the
      object whose id matches (line-mode for compact one-object-per-line
      files, object-mode otherwise).
    - {op:'set_fields_at', path:'parameters.catch_up_saturation',
      fields:{...}} — update the object at a dotted path (object-mode;
      for dict-keyed entries that carry no id field).
    - {op:'append_entry', list_key:'rules'|'closures'|null, entry:{...}}
      — append to a top-level list (null = root list), dedupe by id.
    - {op:'append_object_entry', path:'parameters', key:'name',
      entry:{...}} — add a key to the dict at a dotted path; duplicates refused.
    The candidate is json.loads-validated BEFORE any write; dry_run
    validates only. Kills the trailing-comma trap from hand-edited JSON.
    Object-mode reserializes with the file's detected indent.
    """
    p = _params(input_data)
    if not p.get("path") or not p.get("ops"):
        return _err("json_patch_lines needs path + ops=[...]")
    path = _abs(str(p["path"]))
    if not path.is_file():
        return _err(f"not found: {path}")
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    line_mode = any(re.match(r'\s*\{\s*"(id|check_id)"\s*:', ln) for ln in lines)
    ops = list(p["ops"])
    dry = bool(p.get("dry_run"))
    if line_mode and all(o.get("op") in ("set_fields", "append_entry") for o in ops):
        return _patch_lines_mode(path, lines, ops, dry)
    # object mode: load, mutate, dump indent=1 (repo style), validate.
    try:
        doc = json.loads(text)
    except ValueError as e:
        return _err(f"input is not valid JSON: {e}")
    applied = []
    for op in ops:
        kind = op.get("op")
        if kind == "set_fields":
            target = _find_by_id(doc, op.get("id"), op.get("id_field") or "id")
            if target is None:
                return _err(f"set_fields: id {op.get('id')!r} not found")
            target.update(op.get("fields") or {})
            applied.append(f"set_fields {op.get('id')} fields={list(op.get('fields') or {})}")
        elif kind == "set_fields_at":
            target = _navigate(doc, op.get("path") or "")
            if not isinstance(target, dict):
                return _err(f"set_fields_at: path {op.get('path')!r} is not an object")
            target.update(op.get("fields") or {})
            applied.append(f"set_fields_at {op.get('path')} fields={list(op.get('fields') or {})}")
        elif kind == "append_object_entry":
            container = _navigate(doc, op.get("path") or "")
            if not isinstance(container, dict):
                return _err(f"append_object_entry: path {op.get('path')!r} is not an object")
            key = op.get("key")
            if not key or key in container:
                return _err(f"append_object_entry: key {key!r} missing or duplicate at {op.get('path')!r}")
            container[key] = op.get("entry") or {}
            applied.append(f"append_object_entry {op.get('path')}.{key}")
        elif kind == "append_entry":
            lst = doc if op.get("list_key") is None else doc.get(op["list_key"])
            if not isinstance(lst, list):
                return _err(f"append_entry: list_key {op.get('list_key')!r} is not a list")
            entry = op.get("entry") or {}
            eid = entry.get("id") or entry.get("check_id")
            if eid and any((x.get("id") or x.get("check_id")) == eid for x in lst if isinstance(x, dict)):
                return _err(f"append_entry: duplicate id {eid!r}")
            lst.append(entry)
            applied.append(f"append_entry -> {op.get('list_key') or '<root>'} id={eid}")
        else:
            return _err(f"unknown op {kind!r}")
    new_text = json.dumps(doc, indent=_detect_indent(text), ensure_ascii=False) + "\n"
    try:
        json.loads(new_text)
    except ValueError as e:
        return _err(f"candidate invalid, nothing written: {e}")
    if not dry:
        path.write_text(new_text, encoding="utf-8")
    return _ok({"path": _rel(path), "mode": "object", "applied": applied,
                "written": not dry})


def _find_by_id(node: Any, target: Any, id_field: str):
    if isinstance(node, dict):
        if node.get(id_field) == target:
            return node
        for v in node.values():
            hit = _find_by_id(v, target, id_field)
            if hit is not None:
                return hit
    elif isinstance(node, list):
        for v in node:
            hit = _find_by_id(v, target, id_field)
            if hit is not None:
                return hit
    return None


def _patch_lines_mode(path: Path, lines: List[str], ops: List[dict], dry: bool):
    applied = []
    lines = list(lines)
    for op in ops:
        if op.get("op") == "set_fields":
            idf = op.get("id_field") or "id"
            needle = f'"{idf}": "{op.get("id")}"'
            idx = [i for i, ln in enumerate(lines) if needle in ln]
            if len(idx) != 1:
                return _err(f"set_fields: expected exactly 1 line with {needle}, found {len(idx)}")
            i = idx[0]
            comma = lines[i].rstrip().endswith(",")
            obj = json.loads(lines[i].strip().rstrip(","))
            obj.update(op.get("fields") or {})
            indent = lines[i][:len(lines[i]) - len(lines[i].lstrip())]
            lines[i] = _compact_line(obj, indent, comma)
            applied.append(f"set_fields {op.get('id')}")
        elif op.get("op") == "append_entry":
            entry = op.get("entry") or {}
            eid = entry.get("id") or entry.get("check_id")
            if eid and any(f'"{eid}"' in ln and ('"id":' in ln or '"check_id":' in ln) for ln in lines):
                return _err(f"append_entry: duplicate id {eid!r}")
            key = op.get("list_key")
            start = 0
            closers = ("}", "},")
            if key:
                # Header must START the (stripped) line: nested same-name keys
                # like {"rules": [...]} inside entries must not count (H79 fix).
                hits = [i for i, ln in enumerate(lines)
                        if ln.strip().startswith(f'"{key}":') and "[" in ln]
                if hits:
                    closers = ("]", "],")
                else:
                    hits = [i for i, ln in enumerate(lines)
                            if ln.strip().startswith(f'"{key}":')
                            and ln.rstrip().endswith("{")]
                if len(hits) != 1:
                    return _err(f"append_entry: list_key {key!r} header found {len(hits)} times")
                start = hits[0]
            end = next((i for i in range(start + 1, len(lines))
                        if lines[i].strip() in closers), None)
            if end is None:
                return _err("append_entry: closing bracket line not found")
            entries = [i for i in range(start + 1, end) if lines[i].strip()]
            indent = "    "
            if entries:
                prev = entries[-1]
                if not lines[prev].rstrip().endswith(","):
                    lines[prev] = lines[prev].rstrip() + ","
                indent = lines[prev][:len(lines[prev]) - len(lines[prev].lstrip())]
            if closers == ("}", "},"):  # dict append: insert "key": entry
                dkey = entry.get("key") or str(
                    entry.get("check_id") or entry.get("id") or "").removeprefix("closure:")
                if not dkey:
                    return _err("append_entry to a dict needs entry.id/check_id/key")
                lines.insert(end, f'{indent}"{dkey}": {json.dumps(entry, ensure_ascii=False)}')
            else:
                lines.insert(end, _compact_line(entry, indent, False))
            applied.append(f"append_entry -> {key or '<root>'} id={eid}")
        else:
            return _err(f"unknown op {op.get('op')!r}")
    new_text = "\n".join(lines) + "\n"
    try:
        json.loads(new_text)
    except ValueError as e:
        return _err(f"candidate invalid, nothing written: {e}")
    if not dry:
        path.write_text(new_text, encoding="utf-8")
    return _ok({"path": _rel(path), "mode": "lines", "applied": applied,
                "written": not dry})


# ---------------------------------------------------------------- derived_regen

_REGEN_STEPS = [
    ("capability_graph_write", ["scripts/kernel/capability_graph.py", "--write"]),
    ("capability_graph_check", ["scripts/kernel/capability_graph.py", "--check"]),
    ("architecture_asbuilt", ["scripts/dev/architecture_asbuilt.py", "--write"]),
    ("rules_doc", ["scripts/dev/rules_registry.py", "--write-doc"]),
    ("mission_map", ["scripts/dev/mission_coverage.py"]),
    # H81 packet (2026-12-14): regenerate counsel brief/checklist/form/
    # walkthrough from live readiness+preflight whenever derivatives regen.
    ("readiness_packet", ["scripts/dev/regen_packet.py"]),
    ("state_brief", ["scripts/dev/state_brief.py"]),
]


def derived_regen(input_data=None):
    """Regenerate derived docs/indexes in dependency order after a source
    edit (capability graph, as-built, rules doc, mission map, brief),
    verifying parity steps. dry_run=true returns the plan only."""
    p = _params(input_data)
    only = [str(s) for s in (p.get("steps") or [])]
    skip_brief = bool(p.get("skip_brief"))
    plan = [(n, cmd) for n, cmd in _REGEN_STEPS
            if (not only or n in only) and not (skip_brief and n == "state_brief")]
    if p.get("dry_run"):
        return _ok({"plan": [{"step": n, "cmd": cmd} for n, cmd in plan], "ran": False})
    results = []
    for name, cmd in plan:
        r = subprocess.run([sys.executable, *cmd], cwd=str(ROOT),
                           capture_output=True, text=True, timeout=600)
        tail = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-3:]
        results.append({"step": name, "rc": r.returncode, "tail": tail})
        if r.returncode != 0:
            return _ok({"ok": False, "stopped_at": name, "steps": results})
    return _ok({"ok": True, "steps": results})


# ---------------------------------------------------------------- fetch_once

def _fetch_cache_dir() -> Path:
    d = Path(os.environ.get("PIE_FETCH_CACHE") or "/tmp/opencode/fetch_cache")
    d.mkdir(parents=True, exist_ok=True)
    return d


def fetch_once(input_data=None):
    """Download URL once into a sha256-manifested cache (PDFs get
    pdftotext extraction); later calls are network-free cache hits.
    Use for source verification/ingestion instead of rediscovering
    curl+pdftotext per source."""
    p = _params(input_data)
    url = str(p.get("url") or "")
    if not url:
        return _err("fetch_once needs url")
    cache = _fetch_cache_dir()
    manifest_path = cache / "fetch_manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}
    key = hashlib.sha256(url.encode()).hexdigest()[:16]
    hit = manifest.get(url)
    if hit and not p.get("force") and (cache / hit["file"]).is_file():
        text_path = cache / hit.get("text_file", "")
        excerpt = text_path.read_text(errors="ignore")[:2000] if text_path.is_file() else ""
        return _ok({**hit, "url": url, "from_cache": True, "excerpt": excerpt})
    name = str(p.get("name") or key)
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    dest = cache / safe
    r = subprocess.run(["curl", "-sL", "--fail", "--max-time", "90", "-o", str(dest), url],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        return _err(f"download failed rc={r.returncode}: {(r.stderr or '')[:200]}",
                    "check the URL is live; PDFs and regular files supported")
    blob = dest.read_bytes()
    entry = {"file": safe, "sha256": hashlib.sha256(blob).hexdigest(),
             "bytes": len(blob), "fetched_from": url}
    excerpt = ""
    if blob[:4] == b"%PDF" and shutil.which("pdftotext"):
        txt = cache / (safe + ".txt")
        subprocess.run(["pdftotext", "-layout", str(dest), str(txt)],
                       capture_output=True, timeout=120)
        if txt.is_file():
            entry["text_file"] = txt.name
            excerpt = txt.read_text(errors="ignore")[:2000]
    manifest[url] = entry
    manifest_path.write_text(json.dumps(manifest, indent=1))
    return _ok({**entry, "url": url, "from_cache": False, "excerpt": excerpt})


# ---------------------------------------------------------------- harvest_facts

_FACT_RES = [
    ("sha256", re.compile(r"\b[0-9a-f]{64}\b")),
    ("test_count", re.compile(r"\b\d+ passed\b")),
    ("coverage", re.compile(r"\b\d+/\d+ (?:observed|checked)\b")),
]


def harvest_facts(input_data=None):
    """POST-CHAT mechanical fact harvest: scan stored session messages
    for tool-asserted numbers (sha256 hashes, test counts, coverage
    fractions) and store them as session_summary facts keyed by the
    co-occurring file path. Numbers only — nothing LLM-asserted.
    Manual trigger today; the loop finally-block is the future hook."""
    from agent_core.tools.harness_tools import _message_store, session_summary
    p = _params(input_data)
    store = _message_store()
    sessions = store.get_all_sessions()
    sid = str(p.get("session_id") or "")
    if not sid and sessions:
        sid = str(sorted(sessions, key=lambda s: str(s.get("updated_at") or
                        s.get("created_at") or ""))[-1].get("session_id") or "")
    if not sid:
        return _err("no sessions in message store to harvest from")
    msgs = store.get_messages(sid, limit=int(p.get("limit") or 200))
    facts: Dict[str, List[str]] = {}
    for m in msgs:
        text = str(m.get("content") or m.get("text") or "")
        path_m = re.search(r"(codebase|scripts|data|tests|system_devpt_reports)/[\w./-]+", text)
        fkey = path_m.group(0) if path_m else "_session"
        for _kind, rx in _FACT_RES:
            for hit in rx.findall(text):
                facts.setdefault(fkey, [])
                if hit not in facts[fkey]:
                    facts[fkey].append(hit)
    stored = []
    for fkey, vals in list(facts.items())[:20]:
        take = vals[:5]
        session_summary({"action": "fact", "file": fkey,
                         "fact": "; ".join(take), "session_id": sid})
        stored.append({"file": fkey, "facts": take})
    return _ok({"session_id": sid, "messages_scanned": len(msgs),
                "facts_stored": stored})
