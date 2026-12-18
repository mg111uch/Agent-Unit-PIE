#!/usr/bin/env python3
"""Assemble a batch combined completion report from handout §10 blocks.

Generalized revival (2026-12-14, Batch 8 suggestions §4.2) of the dead
H26-H29 script: finds handout files by id under system_devpt_reports/**,
extracts each completion block (### H<id> — PASS|PARTIAL|FAIL|ABANDONED
to EOF), prepends a summary table from PLAN_STATE rows + the latest
ci_local full record, and scaffolds the authored sections for the agent
to fill. The §10 text is extracted verbatim, never retyped.

Usage:
  python combine_reports.py --range H75-H79 --out <path>
  python combine_reports.py --files <handout.md> [<handout.md> ...] --out <path>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "system_devpt_reports" / "sim_twn"
MARKER = re.compile(r"^### H(\d+) — (PASS|PARTIAL|FAIL|ABANDONED)\b")


def find_handout(num: int) -> Path | None:
    # Batch 8 handouts were archived to legacy_project_docs/Handouts by a
    # parallel session (H80); search both roots (2026-12-15 fix).
    roots = [REPORTS, ROOT / "legacy_project_docs" / "Handouts"]
    cands = [p for root in roots if root.is_dir()
             for p in sorted(root.rglob(f"H{num}_*.md"))
             if "combined" not in p.name.lower()]
    # Prefer actual handout files (pie_batch* dirs / Handouts archive) over
    # same-numbered reports, and require the §10 verdict marker to be present.
    cands.sort(key=lambda p: (0 if any(part.startswith("pie_batch") or part == "Handouts"
                                       for part in p.parts) else 1, str(p)))
    for p in cands:
        text = p.read_text(encoding="utf-8", errors="ignore")
        if any(MARKER.match(ln) and int(MARKER.match(ln).group(1)) == num
               for ln in text.splitlines()):
            return p
    return cands[0] if cands else None


def extract_block(path: Path, num: int) -> str:
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    for i, ln in enumerate(lines):
        m = MARKER.match(ln)
        if m and int(m.group(1)) == num:
            return "".join(lines[i:]).rstrip() + "\n"
    return f"<!-- WARNING: no §10 verdict block (### H{num} — ...) in {path.name} -->\n"


def plan_state_rows(nums: list[int]) -> dict[int, list[str]]:
    plan = REPORTS / "PLAN_STATE.md"
    out: dict[int, list[str]] = {}
    if not plan.is_file():
        return out
    for ln in plan.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*H(\d+)\s*\|(.*)\|\s*$", ln)
        if m and int(m.group(1)) in nums:
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            out[int(m.group(1))] = cells[1:5]
    return out


def ci_summary() -> str:
    rec_path = REPORTS / "ci_local_run.json"
    try:
        rec = json.loads(rec_path.read_text())
    except Exception:
        return "ci_local_run.json absent/unreadable (run full tier first)"
    parts = [f"overall={rec.get('overall')} at={rec.get('generated_at')}"]
    for s in rec.get("steps") or []:
        if "tier" in s.get("name", "") or "suite" in s.get("name", ""):
            parts.append(f"{s['name']}: {s.get('summary', '')[:120]}")
    return "; ".join(parts)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--range", dest="range", help="e.g. H75-H79")
    ap.add_argument("--files", nargs="+", help="explicit handout files")
    ap.add_argument("--out", required=True, help="output markdown path")
    args = ap.parse_args(argv)
    if args.range:
        m = re.match(r"H(\d+)-H(\d+)$", args.range)
        if not m:
            print(f"bad --range {args.range!r} (want H<lo>-H<hi>)", file=sys.stderr)
            return 2
        nums = list(range(int(m.group(1)), int(m.group(2)) + 1))
        files = []
        for n in nums:
            f = find_handout(n)
            if f is None:
                print(f"WARNING: handout file H{n} not found", file=sys.stderr)
            files.append((n, f))
    elif args.files:
        files = []
        for f in args.files:
            p = Path(f)
            m = re.search(r"H(\d+)_", p.name)
            files.append((int(m.group(1)) if m else 0, p))
        nums = [n for n, _ in files if n]
    else:
        print("need --range or --files", file=sys.stderr)
        return 2
    rows = plan_state_rows(nums)
    out = Path(args.out)
    lines = [f"# COMBINED COMPLETION REPORT — H{nums[0]}–H{nums[-1]}", "",
             "## Summary", "",
             "| ID | Title | Status | Date |", "|---|---|---|---|"]
    for n in nums:
        cells = rows.get(n) or [f"H{n}", "?", "?", "?"]
        title = (cells[0] if len(cells) > 0 else f"H{n}").replace("|", "/")
        status = (cells[1] if len(cells) > 1 else "?").replace("|", "/")
        date = cells[2] if len(cells) > 2 else "?"
        lines.append(f"| H{n} | {title} | {status} | {date} |")
    lines += ["", f"Latest full CI record: {ci_summary()}", "",
              "## Inter-handout changes", "",
              "<!-- author: user-directed changes, execution modes, approvals -->", "",
              "## Per-handout completion blocks (§10 verbatim)", ""]
    for n, f in files:
        if f is None:
            lines.append(f"### H{n} — <file not found>\n")
            continue
        lines.append(f"<!-- Source: {f.relative_to(ROOT) if str(f).startswith(str(ROOT)) else f} -->")
        lines.append(extract_block(f, n))
    lines += ["## Decisions made/pending · Human actions", "",
              "<!-- author -->", "",
              "## Deviations roll-up", "",
              "<!-- author -->", "",
              "## Re-prioritisation requests (next batch candidates, PRO)", "",
              "<!-- author -->", ""]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size:,} bytes, handouts={nums})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
