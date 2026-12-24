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
        --prompt batch_authoring/CLAUDE_PROMPT.md \
        --out batch_authoring/runs/batch11/CLAUDE_INPUT.md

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


import re as _re2  # noqa: E402

_ID_RE = _re2.compile(r"\b(H\d{2,4}|D_\d{3})\b")
_EXCERPT_RE = _re2.compile(r"excerpt only:\s*`([^`]+)`\s*includes\s*(\d+)\s*of\s*(\d+)\s*lines")


def _extract_sources(text: str) -> list[dict]:
    """Bundle source headings in both renderer formats (shared by
    verify + manifest, NOV-G01). Returns [{path, sha, line_index}]."""
    out = []
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        ma = _re2.match(r"^## Source: `([^`]+)` \(sha256:([0-9a-f]+)", ln)
        if ma:
            out.append({"path": ma.group(1), "sha": ma.group(2), "line": i})
            continue
        m = _re2.match(r"^#{2,4}\s+`([^`]+)`\s*$", ln)
        if not m:
            continue
        for nxt in lines[i + 1:i + 8]:
            sm = _re2.search(r"sha256:\s*`([0-9a-f]{64})`", nxt)
            if sm:
                out.append({"path": m.group(1), "sha": sm.group(1), "line": i})
                break
    return out


def _handout_ids(text: str) -> set:
    return set(_ID_RE.findall(text))


def _id_sort_key(hid: str):
    return (0, int(hid[1:])) if hid.startswith("H") else (1, int(hid[2:]))


def pack_manifest(bundle_path: Path, root: Path = ROOT) -> dict:
    """NOV-G01: MANIFEST for a pack/bundle — per-section sha status,
    excerpt flags, omitted handout IDs (the H27-H33 tail-slice bug),
    highest H/D IDs present, est. tokens. Pure-ish (reads sources)."""
    import hashlib
    text = bundle_path.read_text(encoding="utf-8", errors="ignore")
    lines = text.splitlines()
    sources = _extract_sources(text)
    excerpts = {p: (int(a), int(b)) for p, a, b in _EXCERPT_RE.findall(text)}
    sections, omitted_total, drift = [], [], []
    for j, src in enumerate(sources):
        start = src["line"]
        end = sources[j + 1]["line"] if j + 1 < len(sources) else len(lines)
        segment = "\n".join(lines[start:end])
        f = root / src["path"]
        entry = {"path": src["path"], "declared_sha12": src["sha"][:12],
                 "excerpt": excerpts.get(src["path"])}
        if not f.exists():
            entry.update(status="MISSING", omitted_ids=[])
            drift.append(src["path"])
        else:
            raw = f.read_bytes()
            actual = hashlib.sha256(raw).hexdigest()
            seg_ids = _handout_ids(segment)
            if actual.startswith(src["sha"]):
                entry["status"] = "OK"
            else:
                entry["status"] = "DRIFT"
                drift.append(src["path"])
            entry["actual_sha12"] = actual[:12]
            if src["path"] in excerpts or len(segment.splitlines()) < raw.count(b"\n") * 0.6:
                omitted = sorted(_handout_ids(raw.decode(
                    "utf-8", errors="ignore")) - seg_ids, key=_id_sort_key)
            else:
                omitted = []
            entry["omitted_ids"] = omitted
            omitted_total += omitted
            hs = [i for i in seg_ids if i.startswith("H")]
            ds = [i for i in seg_ids if i.startswith("D_")]
            entry["highest_h"] = max(hs, key=_id_sort_key) if hs else None
            entry["highest_d"] = max(ds, key=_id_sort_key) if ds else None
        sections.append(entry)
    return {"ok": not drift and not omitted_total,
            "bundle": str(bundle_path), "sections": sections,
            "omitted_ids": sorted(set(omitted_total), key=_id_sort_key),
            "est_tokens": len(text) // 4, "checked": len(sources)}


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

    man = sub.add_parser(
        "manifest",
        help="NOV-G01 pack manifest: per-section sha, excerpt flags, "
             "omitted handout IDs, highest IDs, est. tokens")
    man.add_argument("--bundle", required=True, help="pack/bundle Markdown")
    man.add_argument("--check", action="store_true",
                     help="exit 1 on drift/missing/omitted IDs")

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

    mq = sub.add_parser(
        "module-question",
        help="build a shared module-question pack (and optional run templates) "
             "from a JSON config")
    mq.add_argument("--config", required=True,
                    help="module-question JSON config (workspace-relative)")
    mq.add_argument("--out-dir", required=True, help="run/output directory")
    mq.add_argument("--members", default="",
                    help="comma list of council members (e.g. H,D)")
    mq.add_argument("--question", default="",
                    help="override the config's council question")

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
        pairs = [(s["path"], s["sha"]) for s in _extract_sources(text)]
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

    if args.cmd == "manifest":
        _bp = Path(args.bundle) if Path(args.bundle).is_absolute() else ROOT / args.bundle
        if not _bp.exists():
            _print({"ok": False, "error": f"bundle not found: {args.bundle}"})
            return 2
        result = pack_manifest(_bp)
        _print(result)
        return 1 if (args.check and not result["ok"]) else 0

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

    if args.cmd == "module-question":
        from agent_core.server import council_module_pack as mqp
        try:
            cfg_path = Path(args.config)
            if not cfg_path.is_absolute():
                cfg_path = ROOT / cfg_path
            config = mqp.load_config(cfg_path)
            pack = mqp.build_module_pack(config, args.question or "")
            out_dir = Path(args.out_dir)
            if not out_dir.is_absolute():
                out_dir = ROOT / out_dir
            out_dir.mkdir(parents=True, exist_ok=True)
            ctx_dir = out_dir / "00_context"  # canonical run structure
            ctx_dir.mkdir(parents=True, exist_ok=True)
            ctx = ctx_dir / f"{pack['pack_id']}.md"
            ctx.write_text(pack["markdown"], encoding="utf-8")
            man = ctx_dir / f"{pack['pack_id']}.MANIFEST.json"
            man.write_text(json.dumps({
                "pack_id": pack["pack_id"], "module": pack["module"],
                "config": str(cfg_path), "out": str(ctx),
                "stats": pack["stats"], "sources": pack["sources"],
                "warnings": pack["warnings"],
                "name_only_count": len(pack["name_only"]),
                "generated_at": pack["generated_at"],
            }, indent=2), encoding="utf-8")
            stale_removed = mqp.prune_stale_contexts(ctx_dir, pack["pack_id"])
            members = [m for m in (args.members or "").split(",") if m.strip()]
            run = mqp.init_run(out_dir, members,
                               config.get("label") or config["module"],
                               pack["pack_id"]) if members else None
            _print({"ok": True, "pack_id": pack["pack_id"],
                    "module": pack["module"], "context": str(ctx),
                    "manifest": str(man), "stats": pack["stats"],
                    "warnings": pack["warnings"],
                    "name_only_count": len(pack["name_only"]),
                    "stale_contexts_removed": stale_removed, "run": run})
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
