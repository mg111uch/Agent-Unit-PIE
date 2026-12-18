#!/usr/bin/env python3
"""Drive the context_pack workflow: draft -> human approval -> publish.

    conda run -n myenv python scripts/dev/context_pack_sm.py draft \
        --preset batch10 --question "Plan the next handout batch"
    conda run -n myenv python scripts/dev/context_pack_sm.py status \
        --pack-id PIE-CTX-B10-XXXXXXXXXX
    conda run -n myenv python scripts/dev/context_pack_sm.py publish \
        --pack-id PIE-CTX-B10-XXXXXXXXXX --approved-by "human-owner" \
        --confirm-publish
    conda run -n myenv python scripts/dev/context_pack_sm.py reject \
        --pack-id PIE-CTX-B10-XXXXXXXXXX --reason "superseded"
    conda run -n myenv python scripts/dev/context_pack_sm.py list
    conda run -n myenv python scripts/dev/context_pack_sm.py validate
    conda run -n myenv python scripts/dev/context_pack_sm.py bundle \
        --preset authoring \
        --prompt system_devpt_reports/sim_twn/batch_authoring/CLAUDE_PROMPT.md \
        --out system_devpt_reports/sim_twn/batch_authoring/runs/batch11/CLAUDE_INPUT.md

`bundle` writes one self-contained Markdown file: prompt first, then preset
context and any `--include` files. It is the input format for agents that accept
exactly one file.

`draft` is agent-safe (writes only to drafts/). `publish` and `reject` are the
human gate: `publish` requires both --approved-by and --confirm-publish.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))

from agent_core.server.council_pack import build_pack, build_bundle  # noqa: E402
from agent_core.server.council_manifest import PRESETS  # noqa: E402
from agent_core.server import council_publish as publish  # noqa: E402


def _print(obj) -> None:
    print(json.dumps(obj, indent=2, default=str))


def _status(args) -> int:
    try:
        _print(publish.status(args.pack_id))
        return 0
    except Exception as exc:
        _print({"ok": False, "error": str(exc)})
        return 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    draft = sub.add_parser("draft", help="build a draft and stop at human_approval")
    draft.add_argument("--preset", required=True, choices=list(PRESETS))
    draft.add_argument("--question", default="")
    draft.add_argument("--force", action="store_true",
                       help="reset an existing workflow and rebuild the draft")

    st = sub.add_parser("status", help="show workflow state for one pack")
    st.add_argument("--pack-id", required=True)

    pub = sub.add_parser("publish", help="human gate: publish an approved draft")
    pub.add_argument("--pack-id", required=True)
    pub.add_argument("--approved-by", required=True)
    pub.add_argument("--confirm-publish", action="store_true")

    rej = sub.add_parser("reject", help="human gate: close a draft as rejected")
    rej.add_argument("--pack-id", required=True)
    rej.add_argument("--reason", default="rejected")

    sub.add_parser("list", help="list draft and published pack files")
    sub.add_parser("validate", help="validate the workflow contract")

    ver = sub.add_parser(
        "verify",
        help="hash-check a bundle/pack file against current sources "
             "(drift detection without rebuilding, 2026-12-17)")
    ver.add_argument("--bundle", required=True, help="bundle Markdown to verify")

    bundle = sub.add_parser(
        "bundle",
        help="one self-contained Markdown file: prompt first, then --include "
             "files and preset context (for agents accepting exactly one file)")
    bundle.add_argument("--preset", required=True, choices=list(PRESETS))
    bundle.add_argument("--prompt", required=True,
                        help="prompt Markdown to place first (the instruction)")
    bundle.add_argument("--include", action="append", default=[],
                        help="extra input file, repeatable (e.g. CLAUDE_OUTPUT.md "
                             "for the review preset)")
    bundle.add_argument("--out", required=True, help="output bundle path")
    bundle.add_argument("--title", default="")

    args = ap.parse_args(argv)

    if args.cmd == "validate":
        from development.contracts import validate_workflow
        data = json.loads((ROOT / "data/workflows/context_pack.json").read_text())
        ok, errs = validate_workflow(data)
        _print({"valid": ok, "errors": errs,
                "nodes": len(data.get("nodes") or [])})
        return 0 if ok else 1
    if args.cmd == "verify":
        import hashlib as _hl
        import re as _re
        _bp = Path(args.bundle) if Path(args.bundle).is_absolute() else ROOT / args.bundle
        if not _bp.exists():
            _print({"ok": False, "error": f"bundle not found: {args.bundle}"})
            return 2
        text = _bp.read_text(encoding="utf-8", errors="ignore")
        pairs = []
        lines = text.splitlines()
        for i, ln in enumerate(lines):
            # Format A (council evidence renderer): ## Source: `p` (sha256:12…)
            ma = _re.match(r"^## Source: `([^`]+)` \(sha256:([0-9a-f]+)", ln)
            if ma:
                pairs.append((ma.group(1), ma.group(2)))
                continue
            # Format B (pack _source_block): heading line, sha256 line below
            m = _re.match(r"^#{2,4}\s+`([^`]+)`\s*$", ln)
            if not m:
                continue
            for nxt in lines[i + 1:i + 8]:
                sm = _re.search(r"sha256:\s*`([0-9a-f]{64})`", nxt)
                if sm:
                    pairs.append((m.group(1), sm.group(1)))
                    break
        drifted, missing = [], []
        for path, expected in pairs:
            f = ROOT / path
            if not f.exists():
                missing.append(path)
            elif not _hl.sha256(f.read_bytes()).hexdigest().startswith(expected):
                drifted.append(path)
        prompt_src = _re.search(r"<!-- source: ([^>]+) -->", text)
        _print({"ok": not drifted and not missing, "bundle": args.bundle,
                "checked": len(pairs), "drifted": drifted, "missing": missing,
                "prompt_unverified": prompt_src.group(1).strip() if prompt_src else None})
        return 0 if not drifted and not missing else 1

    if args.cmd == "list":
        _print({"ok": True, "items": publish.list_packs()})
        return 0
    if args.cmd == "status":
        return _status(args)

    if args.cmd == "draft":
        try:
            pack = build_pack(args.preset, args.question)
            _print(publish.create_draft(pack, force=args.force))
            return 0
        except Exception as exc:
            _print({"ok": False, "error": str(exc)})
            return 1

    if args.cmd == "publish":
        if not args.confirm_publish:
            _print({"ok": False,
                    "error": "publish requires --confirm-publish after human review"})
            return 2
        try:
            _print(publish.publish_draft(args.pack_id, args.approved_by))
            return 0
        except Exception as exc:
            _print({"ok": False, "error": str(exc)})
            return 1

    if args.cmd == "bundle":
        try:
            bundle = build_bundle(args.preset, args.prompt, args.include,
                                  args.title)
            out_path = ROOT / args.out
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(bundle["markdown"], encoding="utf-8")
            import hashlib
            try:
                out_rel = str(out_path.relative_to(ROOT))
            except ValueError:
                out_rel = str(out_path)
            _print({
                "ok": True, "bundle_id": bundle["bundle_id"],
                "preset": bundle["preset"], "title": bundle["title"],
                "out": out_rel,
                "sha256": hashlib.sha256(
                    bundle["markdown"].encode()).hexdigest()[:16],
                "stats": bundle["stats"], "warnings": bundle["warnings"],
            })
            return 0
        except Exception as exc:
            _print({"ok": False, "error": str(exc)})
            return 1

    if args.cmd == "reject":
        try:
            _print(publish.reject_draft(args.pack_id, args.reason))
            return 0
        except Exception as exc:
            _print({"ok": False, "error": str(exc)})
            return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
