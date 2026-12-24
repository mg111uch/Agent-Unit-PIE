#!/usr/bin/env python3
"""Artifact probe (IMP-D25 + R4 D29–D34): canonical fractions, path/section
citation resolution, status-block parity, placeholder/hash conventions,
register row completeness.

    conda run -n myenv python scripts/dev/packet_probe.py \
        --artifact <file.md> --canonical <a.md> [--canonical <b.md> ...] \
        [--status-source <synthesis.md>] \
        [--require-field "ORG-D01=<register.md>"] ...

Exit 1 when any check reports findings. Mechanical only — judgement stays
with the verifier. Conventions (COMMON_INSTRUCTION): placeholder tokens
`UNK-not-observed(<reason>)` / `HUMAN-FILL(<field>)` (bare `___` flagged);
hash citations typed `HASH(recorded, <source>)` / `HASH(observed, <run>)`
(bare hash prefixes flagged).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRACTION_RE = re.compile(r"\b\d+/\d+\b")
BACKTICK_RE = re.compile(r"`([^`]+)`")
PATH_SUFFIXES = (".md", ".py", ".json", ".yaml", ".yml", ".txt")
BARE_PATH_RE = re.compile(r"(?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+\.(?:md|py|json|yaml|yml|txt)")
SECTION_RE = re.compile(r"([A-Za-z0-9_./-]+\.md)`?\s*§\s*([0-9]+(?:\.[0-9]+)*|[A-Za-z][A-Za-z0-9_-]*)")
HASH_PREFIX_RE = re.compile(r"^[0-9a-f]{8,16}…?$")
BARE_FILL_RE = re.compile(r"_{3,}")
STATUS_ENUM = {"MET", "PARTIAL", "NOT MET", "OPEN", "PARKED",
               "NOT EXECUTED", "REPORTED"}


def _as_list(x) -> list:
    return x if isinstance(x, list) else [x]


def parse_status_block(text: str) -> dict:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    block = {}
    for line in text[3:end].splitlines():
        m = re.match(r"\s*(AC-[A-Za-z0-9-]+)\s*:\s*(.+?)\s*$", line)
        if m:
            block[m.group(1)] = m.group(2)
    return block


def probe_text(text: str, canonical, root: Path = ROOT,
               status_source_text: str | None = None) -> dict:
    canon_texts = _as_list(canonical)
    admitted_by: dict[str, list[str]] = {}
    for ct in canon_texts:
        label = ct.get("_label", "?") if isinstance(ct, dict) else "canonical"
        body = ct.get("_text", "") if isinstance(ct, dict) else ct
        for frac in FRACTION_RE.findall(body or ""):
            admitted_by.setdefault(frac, []).append(label)
    found = set(FRACTION_RE.findall(text))
    strays = sorted(found - set(admitted_by))
    admitted = {f: admitted_by[f] for f in sorted(found & set(admitted_by))}

    unresolved = []
    for span in BACKTICK_RE.findall(text):
        ref = span.strip()
        if "/" not in ref or not ref.endswith(PATH_SUFFIXES):
            continue
        if "://" in ref or "*" in ref:
            continue
        if not (root / ref).exists():
            unresolved.append(ref)

    # IMP-D29: bare-prose path mentions (outside backticks)
    bare_unresolved = []
    stripped = BACKTICK_RE.sub(" ", text)
    for m in BARE_PATH_RE.finditer(stripped):
        ref = m.group(0)
        if "://" in stripped[max(0, m.start() - 3):m.start()]:
            continue
        if not (root / ref).exists():
            bare_unresolved.append(ref)

    # IMP-D29: section anchors resolve to a heading in the cited file
    unresolved_sections = []
    for fname, sec in SECTION_RE.findall(text):
        fpath = root / fname
        if not fpath.exists():
            continue
        headings = re.findall(r"^#{1,6}\s+(.*)$", fpath.read_text(
            encoding="utf-8", errors="ignore"), flags=re.M)
        ok = any(h.strip().startswith(sec) or sec.lower() in h.lower()
                 for h in headings)
        if not ok:
            unresolved_sections.append(f"{fname} §{sec}")

    # IMP-D32: YAML status block vs enum (+ optional synthesis parity)
    status_block = parse_status_block(text)
    status_bad = [f"{k}: {v}" for k, v in status_block.items()
                  if v.upper() not in STATUS_ENUM]
    status_mismatch = []
    if status_source_text:
        for k, v in status_block.items():
            i = status_source_text.find(k)
            window = status_source_text[i:i + 100] if i >= 0 else ""
            if i < 0 or v.upper().split()[0] not in window.upper():
                status_mismatch.append(f"{k}: {v}")

    # IMP-D33: bare underscore placeholders (HUMAN-FILL exempt)
    bare_fills = [{"line": no, "text": ln.strip()[:80]}
                  for no, ln in enumerate(text.splitlines(), 1)
                  if BARE_FILL_RE.search(ln) and "HUMAN-FILL" not in ln]

    # IMP-D31: untyped hash prefixes in backticks
    untyped_hashes = sorted({s.strip() for s in BACKTICK_RE.findall(text)
                             if HASH_PREFIX_RE.match(s.strip())})

    result = {
        "ok": not (strays or unresolved or bare_unresolved
                   or unresolved_sections or status_bad or status_mismatch
                   or bare_fills or untyped_hashes),
        "stray_fractions": strays,
        "admitted_fractions": admitted,
        "unresolved_refs": sorted(set(unresolved)),
        "unresolved_bare_refs": sorted(set(bare_unresolved)),
        "unresolved_sections": sorted(set(unresolved_sections)),
        "status_block": status_block,
        "status_bad_enum": status_bad,
        "status_mismatch": status_mismatch,
        "bare_placeholders": bare_fills,
        "untyped_hashes": untyped_hashes,
    }
    return result


_STDLIB_METHODS = {"dumps", "loads", "values", "keys", "items", "get",
                   "commit", "append", "extend", "split", "join", "strip",
                   "lower", "upper", "read_text", "write_text", "exists",
                   "rglob", "glob", "sha256", "hexdigest", "dumps", "update"}


def unresolved_symbols(text: str, root: Path) -> list[str]:
    """IMP-D56 opt-in: dotted-call claims (`mod.fn(...)`) whose first segment
    resolves in-codebase (def/class/module/assignment) but whose last segment
    has no def/class under <root>/codebase/**/*.py. Stdlib methods and
    path-like spans are ignored (false-positive control)."""
    candidates: set[tuple[str, str]] = set()
    for span in BACKTICK_RE.findall(text):
        if span.strip().endswith(PATH_SUFFIXES):
            continue
        for m in re.finditer(r"([A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*)+)\s*\(", span):
            parts = m.group(1).split(".")
            if parts[-1] not in _STDLIB_METHODS:
                candidates.add((parts[0], parts[-1]))
    if not candidates:
        return []
    base = root / "codebase"
    defined: set[str] = set()
    defpat = re.compile(r"(?:def|class)\s+([A-Za-z_][\w]*)\b")
    assignpat = re.compile(r"^([A-Za-z_][\w]*)\s*=", flags=re.M)
    for py in base.rglob("*.py"):
        if "__pycache__" in py.parts:
            continue
        try:
            body = py.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        defined.add(py.stem)
        defined.update(defpat.findall(body))
        defined.update(assignpat.findall(body))
    return sorted(last for first, last in candidates
                  if first in defined and last not in defined)


def check_requirements(root: Path, pairs: list[tuple[str, str]]) -> dict:
    """IMP-D34: each required id appears as a table row; no blank cells
    unless the cell carries HUMAN-FILL. IMP-D35: token census + column
    restrictions (no UNK in Status, no HUMAN-FILL in Evidence). IMP-D36:
    near-duplicate row warnings (report only)."""
    missing_rows, blank_cells = [], []
    census: dict[str, dict[str, int]] = {}
    violations, dup_warnings = [], []
    by_file: dict[str, list[str]] = {}
    for rid, rel in pairs:
        by_file.setdefault(rel, []).append(rid)
    for rel, ids in by_file.items():
        p = root / rel
        if not p.exists():
            missing_rows += [f"{i} (file missing: {rel})" for i in ids]
            continue
        lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
        table = [ln for ln in lines if ln.strip().startswith("|")]
        header = ([c.strip() for c in table[0].split("|")[1:-1]]
                  if table else [])
        col = {name: i for i, name in enumerate(header)}
        file_census: dict[str, int] = {"HUMAN-FILL": 0, "UNK-not-observed": 0,
                                       "substantive": 0}
        row_words: list[tuple[str, set]] = []
        for rid in ids:
            rows = [ln for ln in table if rid in ln]
            if not rows:
                missing_rows.append(rid)
                continue
            cells = [c.strip() for c in rows[0].split("|")[1:-1]]
            if any(not c and "HUMAN-FILL" not in c for c in cells):
                blank_cells.append(rid)
            for c in cells:
                if "HUMAN-FILL" in c:
                    file_census["HUMAN-FILL"] += 1
                elif "UNK-not-observed" in c:
                    file_census["UNK-not-observed"] += 1
                elif c:
                    file_census["substantive"] += 1
            if "Status" in col and col["Status"] < len(cells) \
                    and "UNK-not-observed" in cells[col["Status"]]:
                violations.append(f"{rid}: UNK token in Status column")
            if "Evidence" in col and col["Evidence"] < len(cells) \
                    and "HUMAN-FILL" in cells[col["Evidence"]]:
                violations.append(f"{rid}: HUMAN-FILL token in Evidence column")
            words = {w for w in re.sub(r"[^a-z0-9 ]", " ",
                                       rows[0].lower()).split()
                     if w not in {rid.lower()} and len(w) > 2}
            row_words.append((rid, words))
        census[rel] = file_census
        for i in range(len(row_words)):
            for j in range(i + 1, len(row_words)):
                a, b = row_words[i][1], row_words[j][1]
                if a and b and len(a & b) / len(a | b) > 0.85:
                    dup_warnings.append(
                        f"{row_words[i][0]} ~ {row_words[j][0]} (near-duplicate)")
    return {"ok": not missing_rows and not blank_cells and not violations,
            "missing_rows": missing_rows, "blank_cells": blank_cells,
            "token_census": census, "token_violations": violations,
            "duplicate_warnings": dup_warnings}


def _resolve_json_path(doc, expr: str):
    cur = doc
    for tok in re.findall(r"[A-Za-z0-9_]+|\[[^\]]+\]", expr):
        if tok.startswith("["):
            inner = tok[1:-1]
            if inner.isdigit():
                cur = cur[int(inner)]
            elif "=" in inner:
                k, v = inner.split("=", 1)
                cur = next((it for it in cur
                            if isinstance(it, dict) and str(it.get(k)) == v), None)
                if cur is None:
                    return None
            else:
                cur = cur[inner.strip("\"'")]
        elif isinstance(cur, dict):
            cur = cur.get(tok)
        elif isinstance(cur, list):
            cur = next((it for it in cur
                        if isinstance(it, dict) and str(it.get("id")) == tok), None)
        if cur is None:
            return None
    return cur


def check_ledger(root: Path, specs: list[str]) -> list[dict]:
    """OPT: --ledger-check FILE#path.expr=expected (numeric-tolerant)."""
    out = []
    for spec in specs:
        target, _, expected = spec.rpartition("=")
        fpath, _, expr = target.partition("#")
        try:
            doc = json.loads((root / fpath).read_text(encoding="utf-8", errors="ignore"))
            actual = _resolve_json_path(doc, expr)
        except Exception as exc:
            out.append({"spec": spec, "ok": False, "error": str(exc)})
            continue
        try:
            ok = actual is not None and abs(float(actual) - float(expected)) < 1e-12
        except (TypeError, ValueError):
            ok = str(actual) == expected
        out.append({"spec": spec, "ok": bool(ok), "actual": actual})
    return out


def build_digest(root: Path, specs: list[str],
                 prev_root: Path | None = None) -> dict:
    """NOV-G02: compact DIGEST block (<2 KiB) for web agents without repo
    access — key | value | path | sha[:12] | delta_vs_prev per spec.
    Spec format FILE#path.expr (same grammar as --ledger-check)."""
    import hashlib
    rows, md = [], ["| Key | Value | Path | Sha[:12] | Delta vs prev |",
                    "|---|---|---|---|---|"]
    for spec in specs:
        fpath, _, expr = spec.partition("#")
        target = root / fpath
        try:
            raw = target.read_bytes()
            doc = json.loads(raw.decode("utf-8", errors="ignore"))
            value = _resolve_json_path(doc, expr)
            sha12 = hashlib.sha256(raw).hexdigest()[:12]
            err = None
        except Exception as exc:
            value, sha12, err = None, "", str(exc)
        status = "NO_PREV"
        if prev_root is not None and err is None:
            prev = prev_root / fpath
            if prev.exists():
                try:
                    pdoc = json.loads(prev.read_text(encoding="utf-8", errors="ignore"))
                    pval = _resolve_json_path(pdoc, expr)
                    status = "SAME" if pval == value else f"CHANGED {pval!r} -> {value!r}"
                except Exception:
                    status = "NO_PREV"
        rows.append({"spec": spec, "path": fpath, "expr": expr,
                     "value": value, "sha12": sha12, "delta": status,
                     "error": err})
        md.append(f"| {expr} | {value} | {fpath} | {sha12} | {status} |")
    return {"rows": rows, "markdown": "\n".join(md),
            "ok": all(r["error"] is None for r in rows)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--artifact", required=True)
    ap.add_argument("--canonical", action="append", required=True,
                    help="canonical source (repeatable, IMP-D30)")
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--status-source",
                    help="synthesis file whose §6 lines the status block must match")
    ap.add_argument("--require-field", action="append", default=[],
                    metavar="ID=PATH", help="register row requirement (IMP-D34)")
    ap.add_argument("--check-symbols", action="store_true",
                    help="resolve dotted symbol claims against codebase defs (IMP-D56)")
    ap.add_argument("--ledger-check", action="append", default=[],
                    metavar="FILE#PATH=VALUE",
                    help="JSON-path value assertion e.g. rows[id=R-05].required.100x=0.998")
    ap.add_argument("--digest", action="append", default=[],
                    metavar="FILE#PATH",
                    help="NOV-G02 compact digest row(s) for web agents (repeatable)")
    ap.add_argument("--digest-prev-root",
                    help="prev snapshot root for delta_vs_prev (same rel paths)")
    a = ap.parse_args(argv)
    root = Path(a.root)

    def _read(p):
        pp = Path(p)
        return (pp if pp.is_absolute() else ROOT / pp).read_text(
            encoding="utf-8", errors="ignore")

    art = Path(a.artifact)
    if not art.is_absolute():
        art = ROOT / art
    canon = [{"_label": Path(c).name, "_text": _read(c)} for c in a.canonical]
    status_src = _read(a.status_source) if a.status_source else None
    result = probe_text(art.read_text(encoding="utf-8", errors="ignore"),
                        canon, root, status_src)
    if a.check_symbols:
        result["unresolved_symbols"] = unresolved_symbols(
            art.read_text(encoding="utf-8", errors="ignore"), root)
        result["ok"] = result["ok"] and not result["unresolved_symbols"]
    if a.ledger_check:
        result["ledger_checks"] = check_ledger(root, a.ledger_check)
        result["ok"] = result["ok"] and all(c["ok"] for c in result["ledger_checks"])
    if a.digest:
        result["digest"] = build_digest(
            root, a.digest,
            Path(a.digest_prev_root) if a.digest_prev_root else None)
        result["ok"] = result["ok"] and result["digest"]["ok"]
    if a.require_field:
        pairs = []
        for item in a.require_field:
            rid, _, rel = item.partition("=")
            pairs.append((rid, rel))
        result["require_fields"] = check_requirements(root, pairs)
        result["ok"] = result["ok"] and result["require_fields"]["ok"]
    result["artifact"] = (str(art.relative_to(ROOT))
                          if art.is_relative_to(ROOT) else str(art))
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
