"""Harness tools batch 7: replay/UI probes and digest helpers.

Tools: ui_round, js_probe_tool, timeline_query, kernel_node_check,
log_digest, receipt_sample, prereg_verify.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict

from agent_core.tools.harness_tools import ROOT, _abs, _err, _ok

# Filter payload fields stripped from public timeline events.
_DROP = frozenset(("filter_verdict", "filter_reasons", "filter_metrics",
                   "filter_actual"))
# Common English stopwords for the shared-token diagnostic.
_STOP = frozenset("""
a an and are as at be been being but by can could did do does for from had has
have he her here him his how i if in into is it its just may me might more most
must my no nor not now of off on once only or other our out over same she should
so some such than that the their them then there these they this those through
to too under until up very was we were what when where which while who why will
with would you your
""".split())
def _params(input_data) -> Dict[str, Any]:
    return input_data if isinstance(input_data, dict) else (input_data or {})


def _dev_import(name):
    dev = ROOT / "scripts" / "dev"
    if str(dev) not in sys.path:
        sys.path.insert(0, str(dev))
    return __import__(name)



def ui_round(input_data=None):
    """One-call UI round: skeleton -> exact edits -> node check -> smoke -> digest."""
    p = _params(input_data)
    if not str(p.get("file") or ""):
        return _err("ui_round needs file")
    if not p.get("edits"):
        return _err("ui_round needs edits (non-empty list of {old,new})")
    try:
        mod = _dev_import("ui_round")
        digest_path = Path(p["digest_path"]) if p.get("digest_path") else mod.round_digest.DIGEST_PATH
        return _ok(mod.run_ui_round(p, digest_path))
    except Exception as e:
        return _err(f"ui_round failed: {type(e).__name__}: {e}")


def js_probe_tool(input_data=None):
    """Run pure JS helpers from classic-script files under node's vm."""
    p = _params(input_data)
    if not p.get("files") or not p.get("calls"):
        return _err("js_probe needs files[] and calls[]")
    try:
        mod = _dev_import("js_probe")
        return _ok(mod.probe(p))
    except Exception as e:
        return _err(f"js_probe failed: {type(e).__name__}: {e}")



def _timeline_env() -> tuple[str, str, str, str]:
    bhav = os.environ.get("PIE_BHAV_DB", str(ROOT / "data" / "bhav_copy.db"))
    chunks = os.environ.get("PIE_TIMELINE_CHUNKS_DB", str(ROOT / "data" / "pattern_timeline_chunks.db"))
    tl_json = os.environ.get("PIE_PATTERN_TIMELINE", str(ROOT / "data" / "pattern_timeline.json"))
    tl_db = os.environ.get("PIE_PATTERN_TIMELINE_DB", str(Path(tl_json).with_suffix(".db")))
    return bhav, chunks, tl_json, tl_db


def _public(events: list[dict]) -> list[dict]:
    return [{k: v for k, v in e.items() if k not in _DROP} for e in events]


def timeline_query(input_data=None):
    """Indexed timeline window query (lazy chunks first, then DB/JSON)."""
    p = _params(input_data)
    date = str(p.get("date") or "")[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        return _err("timeline_query needs date=YYYY-MM-DD")
    source = str(p.get("source") or "lazy")
    if source not in ("lazy", "full", "auto"):
        return _err("timeline_query source must be lazy|full|auto")
    bhav, chunks, tl_json, tl_db = _timeline_env()
    stock = str(ROOT / "codebase" / "modules" / "stock_analyser")
    if stock not in sys.path:
        sys.path.insert(0, stock)
    events, used = None, source
    try:
        if source in ("lazy", "auto"):
            from research.pattern_timeline_lazy import get_chunk_events
            out = get_chunk_events(bhav, chunks, date)
            if out is not None:
                events, generated_to, cs, ce = out
                used = f"lazy:{cs}..{ce}"
        if events is None and source in ("full", "auto"):
            from research.pattern_timeline import query_timeline_index
            hit = query_timeline_index(tl_db, date)
            if hit is not None:
                events, generated_to = hit
                used = "full-db"
            elif Path(tl_json).is_file():
                all_events = json.loads(Path(tl_json).read_text(encoding="utf-8"))
                events = [e for e in all_events
                          if e.get("from_date", "") <= date <= e.get("to_date", "")]
                generated_to = max((e.get("to_date", "") for e in all_events), default="")
                used = "full-json"
    except Exception as e:
        return _err(f"timeline_query failed: {type(e).__name__}: {e}")
    if events is None:
        return _ok({"date": date, "source_used": None, "visible": 0, "events": []})
    sym = str(p.get("symbol") or "").upper()
    pat = str(p.get("pattern") or "").upper()
    state = str(p.get("state") or "")
    filtered = [e for e in events
                if (not sym or str(e.get("symbol") or "").upper() == sym)
                and (not pat or str(e.get("pattern") or "")[:2].upper() == pat)
                and (not state or e.get("state") == state)]
    counts: Dict[str, int] = {}
    for e in filtered:
        key = f"{e.get('pattern')}:{e.get('state')}"
        counts[key] = counts.get(key, 0) + 1
    if p.get("counts_only"):
        return _ok({"date": date, "source_used": used, "visible": len(filtered),
                    "by_pattern_state": dict(sorted(counts.items())),
                    "generated_to": generated_to})
    cap = 200
    return _ok({"date": date, "source_used": used, "visible": len(filtered),
                "truncated": len(filtered) > cap,
                "events": _public(filtered[:cap]),
                "generated_to": generated_to})








def _tokens(*texts: str) -> set[str]:
    out: set[str] = set()
    for text in texts:
        for tok in re.findall(r"[a-z0-9_]+", str(text).lower()):
            if len(tok) > 3 and tok not in _STOP:
                out.add(tok)
    return out


def kernel_node_check(input_data=None):
    """Contradiction-gate dry-run with shared-token diagnosis (no writes)."""
    p = _params(input_data)
    topic = str(p.get("topic") or "")
    name = str(p.get("name") or "")
    premise = str(p.get("premise") or "")
    if not topic or not name or not premise:
        return _err("kernel_node_check needs topic, name, premise")
    meta = p.get("metadata") if isinstance(p.get("metadata"), dict) else None
    try:
        from kernel.hypothesis.contradiction_gate import check_topic_contradiction
        would_block, conflicts = check_topic_contradiction(topic, name, premise, meta)
    except Exception as e:
        return _err(f"kernel_node_check gate import/run failed: {type(e).__name__}: {e}")
    mine = _tokens(name, premise)
    out_conflicts = []
    for c in conflicts or []:
        theirs = _tokens(str(c.get("title") or ""), str(c.get("premise") or c.get("content") or ""))
        shared = sorted(mine & theirs)
        entry = {"node_id": c.get("node_id"), "title": c.get("title"),
                 "similarity": c.get("similarity"), "shared_tokens": shared[:12],
                 "suggestion": ("shorten premise; drop/avoid: " + ", ".join(shared[:5]))
                 if shared else "see conflict"}
        out_conflicts.append(entry)
    cs_effective = None
    if meta and meta.get("claim_strength"):
        try:
            from kernel.hypothesis import claim_strength as _ladder
            cs_effective = _ladder.check(meta)["effective"]
        except Exception:
            cs_effective = None
    return _ok({"topic": topic, "name": name, "would_block": bool(would_block),
                "conflicts": out_conflicts, "claim_strength_effective": cs_effective})



def _parse_md_rows(path: Path):
    rows, skipped = [], 0
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.startswith("| 20"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4:
            skipped += 1
            continue
        rows.append(cells)
    return rows, skipped


def log_digest(input_data=None):
    """Counts/dedupe analytics over a markdown-table dump (filter-dump style)."""
    p = _params(input_data)
    rel = str(p.get("path") or "")
    f = _abs(rel) if rel else None
    if f is None or not f.is_file():
        return _err(f"log_digest file not found: {rel}")
    columns = [str(c) for c in (p.get("columns") or [])] or [
        "recorded_at", "cursor", "symbol", "pattern", "verdict",
        "reasons", "entry", "inv", "target", "replaces"]
    idx = {name: i for i, name in enumerate(columns)}
    rows, skipped = _parse_md_rows(f)

    def cell(cells, name):
        i = idx.get(name)
        return cells[i] if i is not None and i < len(cells) else ""

    by_verdict = Counter(cell(r, "verdict") for r in rows)
    by_pattern = Counter(cell(r, "pattern") for r in rows)
    reasons = Counter()
    for r in rows:
        for code in filter(None, (c.strip() for c in cell(r, "reasons").split(";"))):
            reasons[code] += 1
    cursors = [cell(r, "cursor") for r in rows if cell(r, "cursor")]
    key_counts = Counter()
    for r in rows:
        replaces = cell(r, "replaces")
        tail = replaces.split()[-1] if replaces.split() else ""
        key_counts[(cell(r, "cursor"), cell(r, "symbol"), cell(r, "verdict"),
                    cell(r, "entry"), cell(r, "target"), tail)] += 1
    dups = [(k, v) for k, v in key_counts.items() if v > 1]
    dups.sort(key=lambda kv: -kv[1])
    return _ok({
        "path": rel, "sha256_16": hashlib.sha256(f.read_bytes()).hexdigest()[:16],
        "bytes": f.stat().st_size, "rows": len(rows), "skipped_lines": skipped,
        "by_verdict": dict(by_verdict), "by_pattern": dict(by_pattern),
        "top_reasons": [{"code": c, "count": n} for c, n in reasons.most_common(12)],
        "cursor_range": [min(cursors), max(cursors)] if cursors else None,
        "cursor_unique": len(set(cursors)),
        "duplicates": {"keys_gt1": len(dups),
                       "max_repeat": dups[0][1] if dups else 0,
                       "examples": [{"key": list(k), "count": v} for k, v in dups[:5]]},
    })



def receipt_sample(input_data=None):
    """Sample-verify a subagent report instead of re-running everything.

    Params: {files:[paths], cmd:str|list (one claimed check cmd, optional),
             expect_rc:int=0}
    Hashes each file (sha16; missing -> listed), optionally re-runs ONE
    claimed command via argv (no shell) with a 300s cap, and returns a
    compact verdict. This is the enforcement half of the verify node's
    receipt-sampling rule: trust = sampled, not re-run wholesale.
    """
    import subprocess as _sp
    p = _params(input_data)
    files = [str(x) for x in (p.get("files") or [])]
    hashed = []
    for rel in files:
        f = _abs(rel)
        if f.is_file():
            hashed.append({"path": rel, "sha16_16": hashlib.sha256(f.read_bytes()).hexdigest()[:16]})
        else:
            hashed.append({"path": rel, "missing": True})
    cmd = p.get("cmd")
    rerun = None
    if cmd:
        argv = cmd if isinstance(cmd, list) else None
        if argv is None:
            import shlex as _shlex
            argv = _shlex.split(str(cmd))
        try:
            r = _sp.run([str(a) for a in argv], cwd=str(ROOT), capture_output=True,
                        text=True, timeout=int(p.get("timeout_s") or 300))
            rerun = {"argv": [str(a) for a in argv], "rc": r.returncode,
                     "expect_rc": int(p.get("expect_rc") or 0),
                     "match": r.returncode == int(p.get("expect_rc") or 0),
                     "tail": (r.stdout or r.stderr or "")[-400:]}
        except Exception as e:
            rerun = {"argv": argv, "error": f"{type(e).__name__}: {e}"}
    ok = all(not h.get("missing") for h in hashed) and (rerun is None or rerun.get("match"))
    return _ok({"files": hashed, "rerun": rerun,
                "verdict": "SAMPLED-OK" if ok else "SAMPLED-FAIL"})



def _diff_keys(a, b, prefix="", out=None, cap=20):
    out = [] if out is None else out
    if len(out) >= cap:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            _diff_keys(a.get(k), b.get(k), f"{prefix}.{k}" if prefix else str(k), out, cap)
    elif a != b:
        out.append(prefix)
    return out


def prereg_verify(input_data=None):
    """Key-level drift diff for hash-locked filter trial preregistrations."""
    p = _params(input_data)
    rel = str(p.get("prereg_path") or p.get("path") or "")
    f = _abs(rel) if rel else None
    if f is None or not f.is_file():
        return _err(f"prereg_verify file not found: {rel}")
    try:
        prereg = json.loads(f.read_text(encoding="utf-8"))
    except ValueError as e:
        return _err(f"prereg_verify unreadable JSON: {e}")
    stock = str(ROOT / "codebase" / "modules" / "stock_analyser")
    if stock not in sys.path:
        sys.path.insert(0, stock)
    pid = str(prereg.get("prereg_id") or "")
    try:
        if pid.startswith("filter-gaprisk"):
            from research import filter_backtest_v3 as _bt
        elif pid.startswith("filter-actual-entry"):
            from research import filter_backtest as _bt
        else:
            return _err(f"prereg_verify: unsupported prereg family {pid!r}")
        now_snap = _bt._thresholds_snapshot()
        now_sha = _bt._params_sha()
        errors = list(_bt.verify_prereg(prereg))
    except Exception as e:
        return _err(f"prereg_verify failed: {type(e).__name__}: {e}")
    diffs = _diff_keys(prereg.get("thresholds_snapshot") or {}, now_snap)
    return _ok({"prereg_id": pid, "ok": not errors, "errors": errors,
                "params_sha256_file": prereg.get("params_sha256"),
                "params_sha256_now": now_sha, "diff_keys": diffs[:20]})
