#!/usr/bin/env python3
"""Artifact consistency ledger: status tokens across run dir + synthesis.

    python scripts/dev/consistency_ledger.py --run-dir <dir> \
        --synthesis <C_SYNTHESIS.md> [--combined <report.md>]

Extracts status claims from YAML front-matter (`AC-X: VALUE`), inline
backticked claims (`` `AC-X` ... VALUE``), and AC count claims
(`` `AC-X` ... N of M``), builds key -> {value -> [files]}, and reports
conflicts where the same key carries different values in different files.
Prints JSON {ok, conflicts, keys}; exits 1 when any conflict exists.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

FRONT_AC_RE = re.compile(r"^\s*(AC-[A-Za-z0-9-]+)\s*:\s*(.+?)\s*$")
STATUS_WORD_RE = re.compile(
    r"`(AC-[A-Za-z0-9-]+)`[^\n]{0,80}?\b"
    r"(NOT EXECUTED|NOT MET|PARTIAL|PARKED|REPORTED|OPEN|MET)\b",
    re.IGNORECASE)
COUNT_RE = re.compile(
    r"`(AC-[A-Za-z0-9-]+)`[^\n]{0,60}?\b(\d+)\s+of\s+(\d+)\b",
    re.IGNORECASE)


def _front_block(text: str) -> str:
    if not text.startswith("---"):
        return ""
    end = text.find("\n---", 3)
    return text[3:end] if end >= 0 else ""


def _norm_status(value: str) -> str:
    raw = str(value).strip().strip("`*\"'")
    up = re.sub(r"\s+", " ", raw).upper()
    return up if up in {"MET", "PARTIAL", "NOT MET", "OPEN", "PARKED",
                        "NOT EXECUTED", "REPORTED"} else raw


def extract_claims(text: str) -> list[tuple[str, str]]:
    """Return [(key, value)] claims extracted from one document."""
    claims: list[tuple[str, str]] = []
    for line in _front_block(text).splitlines():
        m = FRONT_AC_RE.match(line)
        if m:
            claims.append((m.group(1), _norm_status(m.group(2))))
    for m in STATUS_WORD_RE.finditer(text):
        claims.append((m.group(1), _norm_status(m.group(2))))
    # counts live in a separate namespace so they never collide with status
    for m in COUNT_RE.finditer(text):
        claims.append((f"{m.group(1)}#count",
                       f"{int(m.group(2))} of {int(m.group(3))}"))
    return claims


def build_ledger(files: list[tuple[str, Path]]) -> dict:
    keys: dict[str, dict[str, list[str]]] = {}
    missing: list[str] = []
    for label, path in files:
        if not path.is_file():
            missing.append(label)
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for key, value in extract_claims(text):
            bucket = keys.setdefault(key, {}).setdefault(value, [])
            if label not in bucket:
                bucket.append(label)
    for key in keys:
        for value in keys[key]:
            keys[key][value] = sorted(keys[key][value])
    keys = {k: {v: keys[k][v] for v in sorted(keys[k])}
            for k in sorted(keys)}
    conflicts = [{"key": k, "values": vals}
                 for k, vals in keys.items() if len(vals) > 1]
    return {"ok": not conflicts, "conflicts": conflicts, "keys": keys,
            "missing": sorted(set(missing))}


def _collect(run_dir: Path, synthesis: Path,
             combined: Path | None) -> list[tuple[str, Path]]:
    files: dict[Path, str] = {}
    if run_dir.is_dir():
        for p in sorted(run_dir.glob("*.md")):
            files[p.resolve()] = p.name
    for extra in (synthesis, combined):
        if extra is None:
            continue
        rp = extra.resolve()
        if rp not in files:
            files[rp] = str(extra)
    return [(label, path) for path, label in sorted(
        files.items(), key=lambda kv: kv[1])]


def run(run_dir: Path, synthesis: Path,
        combined: Path | None = None) -> dict:
    return build_ledger(_collect(run_dir, synthesis, combined))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--synthesis", required=True)
    ap.add_argument("--combined")
    a = ap.parse_args(argv)
    report = run(Path(a.run_dir), Path(a.synthesis),
                 Path(a.combined) if a.combined else None)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
