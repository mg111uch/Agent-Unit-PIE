#!/usr/bin/env python3
"""Council turn clock: cooldowns + duplicate-question guard (2026-12-22).

    conda run -n myenv python scripts/dev/council_turn_clock.py check --member H
    conda run -n myenv python scripts/dev/council_turn_clock.py check \
        --member H --module stock_analyser --topic strategy-improvement --question <QUESTION.md>
    conda run -n myenv python scripts/dev/council_turn_clock.py record \
        --member H --module stock_analyser --topic strategy-improvement \
        --question <QUESTION.md> --run-dir batch_authoring/runs/<run>
    conda run -n myenv python scripts/dev/council_turn_clock.py backfill [--dry-run]

Ledger: kernel.db generic_memory rows (type council_turn) via
kernel.session_log.record_council_turn — the single persistence path, no
new store. Windows come from batch_authoring/member_limits.json (null =
unknown/manual, never invented). Exit codes for gating: 0 ready,
2 cooldown, 3 duplicate question, 4 unknown member. Eligible-at is
advisory (web walls reset in ways we cannot observe) — confirm in the UI.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))

DEFAULT_CONFIG = ROOT / "batch_authoring/member_limits.json"
BACKFILL_MODULES = (  # run-name prefix -> (module, topic)
    ("stock_strategy", "stock_analyser", "strategy-improvement"),
    ("batch11", "batch_authoring", "batch11-blind-reviews"),
    ("batch12", "batch_authoring", "batch12-blind-reviews"),
)
LEGACY_MEMBERS = {"CLAUDE_OUTPUT.md": "H", "CHATGPT_OUTPUT.md": "C",
                  "DEEPSEEK_OUTPUT.md": "D", "C_BLIND_ASSESSMENT.md": "C"}
MARKERS = ("TURN COMPLETE", "END OF", "CONSOLIDATION COMPLETE")


def load_limits(config_path: Path | None = None) -> dict:
    path = config_path or DEFAULT_CONFIG
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def question_sha(question_path: str | Path | None) -> str:
    if not question_path:
        return ""
    try:
        return hashlib.sha256(Path(question_path).read_bytes()).hexdigest()[:16]
    except OSError:
        return ""


def _is_filled(path: Path) -> bool:
    """Filled reply vs blank template: marker without sentinel, or a large
    file (Claude pastes kept the sentinel but are far bigger than templates)."""
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False
    if len(text) > 1500:
        return True
    return any(m in text for m in MARKERS) and "<!-- TEMPLATE:BLANK -->" not in text


def _backfill_member(path: Path) -> str:
    if path.parent.name == "20_opinions" and path.name.endswith("_OUTPUT.md"):
        return path.name[: -len("_OUTPUT.md")].upper()
    if path.name in LEGACY_MEMBERS:
        return LEGACY_MEMBERS[path.name]
    if path.name.endswith("_ARCH_REVIEW.md"):
        return path.name[0].upper()
    return ""


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def backfill_rows(runs_root: Path) -> list[dict]:
    """Seed rows derived from run artifacts (mtime = approximate fill time)."""
    rows = []
    for run_dir in sorted(p for p in runs_root.iterdir() if p.is_dir()):
        module, topic = "batch_authoring", run_dir.name
        for prefix, mod, top in BACKFILL_MODULES:
            if run_dir.name.startswith(prefix):
                module, topic = mod, top
        candidates = list(run_dir.glob("20_opinions/*_OUTPUT.md")) + \
            list(run_dir.glob("*_OUTPUT.md")) + \
            list(run_dir.glob("*_ARCH_REVIEW.md")) + \
            [run_dir / "C_BLIND_ASSESSMENT.md"]
        for path in sorted({c for c in candidates if c.is_file()}):
            member = _backfill_member(path)
            if not member or not _is_filled(path):
                continue
            rows.append({
                "ts": path.stat().st_mtime, "member": member,
                "module": module, "topic": topic, "question_sha": "",
                "pack_id": "", "run_dir": _rel(run_dir),
                "output": _rel(path),
                "kind": "filled", "source": "backfill-mtime"})
    return sorted(rows, key=lambda r: r["ts"])


def build_check(member: str, module: str, topic: str, qsha: str,
                rows: list[dict], limits: dict, now_ts: float) -> dict:
    """Pure check: last turn per member, cooldown math, duplicate guard."""
    member = (member or "").upper()
    mine = [r for r in rows if (r.get("member") or "").upper() == member]
    last = max(mine, key=lambda r: float(r.get("ts") or 0), default=None)
    window_h = (limits.get(member) or {}).get("window_h")
    known = member in limits
    duplicates = [r for r in mine
                  if (module and topic and r.get("module") == module
                      and r.get("topic") == topic)
                  or (qsha and r.get("question_sha") == qsha)]
    out: dict = {"member": member, "known_member": known,
                 "window_h": window_h, "now": now_ts,
                 "last_turn_at": last.get("ts") if last else None,
                 "last_kind": last.get("kind") if last else None,
                 "duplicates": len(duplicates),
                 "duplicate_turns": duplicates[:5]}
    if last is None:
        out.update(status="READY", elapsed_h=None, eligible_at=None,
                   remaining_h=None)
    elif window_h is None:
        out.update(status="READY", elapsed_h=round((now_ts - last["ts"]) / 3600, 2),
                   eligible_at=None, remaining_h=None,
                   note="no known window for this member — confirm in UI")
    else:
        eligible = float(last["ts"]) + float(window_h) * 3600
        out.update(elapsed_h=round((now_ts - float(last["ts"])) / 3600, 2),
                   eligible_at=eligible,
                   remaining_h=round(max(0.0, eligible - now_ts) / 3600, 2),
                   status="COOLDOWN" if now_ts < eligible else "READY")
    if not known and last is not None:
        out["status"] = "UNKNOWN"
    return out


def _exit_code(result: dict) -> int:
    if result.get("duplicates"):
        return 3
    if result.get("status") == "COOLDOWN":
        return 2
    if result.get("status") == "UNKNOWN":
        return 4
    return 0


def _auto_pack(run_dir: str) -> str:
    if not run_dir:
        return ""
    ctx = Path(run_dir)
    if not ctx.is_absolute():
        ctx = ROOT / ctx
    hits = sorted(ctx.glob("00_context/PIE-CTX-*.md")) or \
        sorted(ctx.glob("PIE-CTX-*.md"))
    return hits[0].stem if hits else ""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=None)
    ap.add_argument("--now", type=float, default=None,
                    help="epoch override (tests)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("check", "record"):
        p = sub.add_parser(name)
        p.add_argument("--member", required=True)
        p.add_argument("--module", default="")
        p.add_argument("--topic", default="")
        p.add_argument("--question", default="")
        p.add_argument("--run-dir", default="")
        p.add_argument("--pack-id", default="")
        p.add_argument("--output", default="")
        p.add_argument("--kind", default="intent")
    bf = sub.add_parser("backfill")
    bf.add_argument("--runs-root", default="batch_authoring/runs")
    bf.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    from kernel.session_log import list_council_turns, record_council_turn
    limits = load_limits(Path(args.config) if args.config else None)
    now = float(args.now or time.time())

    if args.cmd == "backfill":
        root = Path(args.runs_root)
        root = root if root.is_absolute() else ROOT / root
        existing = {(r.get("member"), r.get("output"))
                    for r in list_council_turns()}
        seed = [r for r in backfill_rows(root)
                if (r["member"], r["output"]) not in existing
                and not any(e[0] == r["member"] and e[1] and
                            r["output"].endswith(e[1].split("/")[-2] + "/" + e[1].split("/")[-1])
                            for e in existing)]
        if not args.dry_run:
            for r in seed:
                record_council_turn(**r)
        print(json.dumps({"ok": True, "dry_run": args.dry_run,
                          "would_record": len(seed), "rows": seed}, indent=2))
        return 0

    qsha = question_sha(args.question) if args.question else ""
    if args.cmd == "record":
        member = args.member.upper()
        output = args.output or (f"{args.run_dir}/20_opinions/{member}_OUTPUT.md"
                                 if args.run_dir else "")
        row = record_council_turn(
            member=member, module=args.module, topic=args.topic,
            question_sha=qsha, pack_id=args.pack_id or _auto_pack(args.run_dir),
            run_dir=args.run_dir, output=output, kind=args.kind, source="manual")
        print(json.dumps({"ok": True, "recorded": row}, indent=2))
        return 0

    result = build_check(args.member, args.module, args.topic, qsha,
                         list_council_turns(), limits, now)
    result["ok"] = result["status"] == "READY" and not result["duplicates"]
    print(json.dumps(result, indent=2))
    return _exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
