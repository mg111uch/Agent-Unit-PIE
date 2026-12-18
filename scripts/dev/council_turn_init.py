#!/usr/bin/env python3
"""Council turn initializer: blank output templates + one-file pass bundles.

    conda run -n myenv python scripts/dev/council_turn_init.py --cycle batch11

Creates, under system_devpt_reports/sim_twn/batch_authoring/runs/<cycle>/:
- blank paste-targets for upcoming turns (X_BLIND_REVIEW.md, X_REVIEW.md,
  X001_IMPL_REPORT.md, CONSOLIDATED_REVIEW.md, C_BLIND_ASSESSMENT.md,
  C_SYNTHESIS.md, CLAUDE_OUTPUT.md, CHATGPT_OUTPUT.md) — each headed with its
  inputs + expected end marker and a TEMPLATE:BLANK sentinel. Existing filled
  files are NEVER overwritten (idempotent).
- X_INPUT_PASS1.md: pass-1 blind evidence = authoring context pack ONLY
  (identical corpus to G's input; no peer reviews, no impl evidence).
  X_INPUT_PASS2.md: pass-2a evidence = G review + implementation report +
  lean council_turn preset. Evidence ONLY both — prompt/role is pasted in
  the chat textbox (like Gemini), never embedded in the file.

The operator-console diagram treats a stage as done only when its artifact
exists AND the TEMPLATE:BLANK sentinel is gone (see council_routes).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))
sys.path.insert(0, str(ROOT / "scripts/dev"))

RUNS_ROOT = ROOT / "system_devpt_reports/sim_twn/batch_authoring/runs"
SENTINEL = "<!-- TEMPLATE:BLANK -->"

BLANKS = {
    "X_ARCH_REVIEW.md": ("X (Grok) blind arch review — pass 1",
                            ["context pack ONLY (X_INPUT_PASS1.md)"],
                            "TURN COMPLETE ARCH-X"),
    "X_VERIFY.md": ("X (Grok) verification — pass 2a",
                    ["G_ARCH_REVIEW.md §2 criteria",
                     "G001_IMPL_REPORT.md"],
                    "TURN COMPLETE X-VERIFY"),
    "X_REVIEW.md": ("X (Grok) reconcile — pass 2",
                    ["X_BLIND_REVIEW.md (own, frozen)",
                     "M_ARCH_REVIEW.md", "G001_IMPL_REPORT.md"],
                    "TURN COMPLETE X-REVIEW"),
    "X001_IMPL_REPORT.md": ("Implementation report — X items",
                                      ["X_REVIEW.md AC-Xxx items"],
                                      "TURN COMPLETE IMPL-X001"),
    "CONSOLIDATED_REVIEW.md": ("Consolidation M+G+X (blind-weighted)",
                               ["*_ARCH_REVIEW.md", "X_BLIND_REVIEW.md",
                                "X_REVIEW.md", "implementation reports"],
                               "CONSOLIDATION COMPLETE"),
    "C_BLIND_ASSESSMENT.md": ("C (ChatGPT) blind assessment — pass 1",
                              ["handouts + implementation reports (evidence only)"],
                              "TURN COMPLETE C-BLIND"),
    "C_SYNTHESIS.md": ("C (ChatGPT) synthesis brief for H — pass 2",
                      ["C_BLIND_ASSESSMENT.md", "CONSOLIDATED_REVIEW.md"],
                      "TURN COMPLETE C-SYNTH"),
    "CLAUDE_OUTPUT.md": ("H (Claude) final handouts H90–H94",
                        ["C_SYNTHESIS.md"],
                        "END OF BATCH 11 AUTHORING PACK"),
    "D_REVIEW.md": ("D (DeepSeek) review — late reveal pass (not blind)",
                    ["M_ARCH_REVIEW.md", "G_ARCH_REVIEW.md",
                     "X_ARCH_REVIEW.md", "X_REVIEW.md",
                     "CONSOLIDATED_REVIEW.md", "C_SYNTHESIS.md"],
                    "TURN COMPLETE D-REVIEW"),
    "DEEPSEEK_OUTPUT.md": ("Standby author (D) final handouts D_001–D_005",
                           ["C_SYNTHESIS.md", "D_REVIEW.md"],
                           "TURN COMPLETE D-AUTHOR"),
    "CHATGPT_OUTPUT.md": ("C (ChatGPT) review — legacy batch_authoring track",
                          ["CLAUDE_OUTPUT.md"],
                          "END OF CHATGPT REVIEW"),
}


def is_blank(path: Path) -> bool:
    from kernel.dev_artifacts import is_blank as _is_blank
    return _is_blank(path)


def create_blanks(run_dir: Path) -> tuple[list[str], list[str]]:
    run_dir.mkdir(parents=True, exist_ok=True)
    created, skipped = [], []
    for name, (title, inputs, marker) in BLANKS.items():
        p = run_dir / name
        if p.exists() and not is_blank(p):
            skipped.append(name)
            continue
        body = (f"# {title}\n\n"
                f"Inputs: {', '.join(inputs)}\n"
                f"Expected end marker: `{marker}`\n\n"
                f"{SENTINEL}\n\n"
                f"<!-- Keep the header above. Paste the reply below the "
                f"sentinel and end with the expected marker: the stage "
                f"flips to done on the marker tail (sentinel may stay). -->\n")
        p.write_text(body, encoding="utf-8")
        created.append(name)
    return created, skipped


def pass1_prompt(run_dir: Path) -> Path | None:
    """Legacy helper kept for compatibility: the pass-1 prompt now lives in
    X_TURN.md (pasted in chat); no separate prompt file is generated."""
    return run_dir / "X_TURN.md" if (run_dir / "X_TURN.md").exists() else None


def latest_pack_path() -> str | None:
    try:
        from agent_core.server import council_publish as publish
        items = [i for i in publish.list_packs() if i.get("path")]
        if items:
            items.sort(key=lambda i: i.get("mtime") or "")
            return items[-1]["path"]
    except Exception:
        pass
    return None


def _render_evidence(sources: list[dict],
                     title: str = "PIE X Evidence (Grok verifier)") -> str:
    parts = [f"# {title}", "",
             "Evidence only — instructions were pasted in the chat. "
             "Pass 2a: judge criteria vs implementation evidence; "
             "ignore opinion sections until pass 2b.", ""]
    for s in sources:
        if not s.get("ok"):
            parts.append(f"## MISSING: `{s['path']}` ({s.get('error')})")
            continue
        parts.append(f"## Source: `{s['path']}` "
                     f"(sha256:{str(s.get('sha256'))[:12]}, {s['line_count']} lines)")
        parts.append("")
        parts.append(s["content"].rstrip())
        parts.append("")
    return "\n".join(parts)


def build_x_pass1(run_dir: Path) -> dict:
    """Pass-1 evidence = authoring context pack ONLY (identical corpus to
    G's blind input; no peer reviews, no implementation evidence)."""
    from agent_core.server.council_pack import build_pack
    pack = build_pack("authoring", "")
    out = run_dir / "X_INPUT_PASS1.md"
    out.write_text(pack["markdown"], encoding="utf-8")
    return {"out": str(out.relative_to(ROOT)),
            "pack_id": pack["pack_id"],
            "sha256": hashlib.sha256(pack["markdown"].encode()).hexdigest()[:16],
            "stats": pack["stats"], "warnings": pack.get("warnings", [])}


def build_x_bundle(run_dir: Path) -> dict:
    """Pass-2a evidence (prompt stays in chat): G review + implementation
    report + lean council_turn preset sources. No Instructions block.
    (Historical name; writes X_INPUT_PASS2.md.) """
    from agent_core.server.council_pack import _read_spec, _unique_files
    from agent_core.server.council_manifest import PRESETS

    def rel(p):  # noqa: E731
        try:
            return str(Path(p).relative_to(ROOT))
        except ValueError:
            return str(p)
    paths = []
    for name in ("G_ARCH_REVIEW.md", "G001_IMPL_REPORT.md"):
        if (run_dir / name).exists():
            paths.append(rel(run_dir / name))
    specs = [{"path": p, "group": "Evidence (pass-1 inputs)"} for p in paths]
    specs += _unique_files(PRESETS["council_turn"]["groups"])
    sources = [_read_spec(s) for s in specs]
    missing = [s["path"] for s in sources if not s.get("ok")]
    md = _render_evidence(sources)
    out = run_dir / "X_INPUT_PASS2.md"
    out.write_text(md, encoding="utf-8")
    return {"out": rel(out),
            "sha256": hashlib.sha256(md.encode()).hexdigest()[:16],
            "stats": {"included": sum(1 for s in sources if s.get("ok")),
                      "missing": len(missing),
                      "bytes": sum(s["byte_size"] for s in sources if s.get("ok"))},
            "warnings": [f"missing source: {p}" for p in missing],
            "includes": paths}


def build_x_pass2b(run_dir: Path) -> dict:
    """Pass-2b evidence: M + G blind arch reviews in ONE file (single-
    attachment agents). Evidence only — delta is pasted in chat."""
    from agent_core.server.council_pack import _read_spec

    def rel(p):  # noqa: E731
        try:
            return str(Path(p).relative_to(ROOT))
        except ValueError:
            return str(p)

    paths = [rel(run_dir / n) for n in ("M_ARCH_REVIEW.md", "G_ARCH_REVIEW.md")
             if (run_dir / n).exists()]
    sources = [_read_spec({"path": p, "group": "Reveal (pass 2b)"})
               for p in paths]
    md = _render_evidence(sources)
    out = run_dir / "X_INPUT_PASS2B.md"
    out.write_text(md, encoding="utf-8")
    return {"out": rel(out),
            "sha256": hashlib.sha256(md.encode()).hexdigest()[:16],
            "stats": {"included": sum(1 for s in sources if s.get("ok")),
                      "missing": sum(1 for s in sources if not s.get("ok"))},
            "includes": paths}


def build_c_pass1(run_dir: Path) -> dict:
    """C pass-1 (blind) evidence: handouts + implementation reports ONLY —
    no M/G/X opinions (C assesses blind, reconciles in pass 2)."""
    from agent_core.server.council_pack import _read_spec

    def rel(p):  # noqa: E731
        try:
            return str(Path(p).relative_to(ROOT))
        except ValueError:
            return str(p)

    names = ["G_ARCH_REVIEW.md", "G001_IMPL_REPORT.md",
             "X_REVIEW.md", "X001_IMPL_REPORT.md"]
    paths = [rel(run_dir / n) for n in names if (run_dir / n).exists()]
    sources = [_read_spec({"path": p, "group": "C pass-1 evidence (blind)"})
               for p in paths]
    md = _render_evidence(sources, "PIE C Pass-1 Evidence (blind)")
    out = run_dir / "C_INPUT_PASS1.md"
    out.write_text(md, encoding="utf-8")
    return {"out": rel(out),
            "sha256": hashlib.sha256(md.encode()).hexdigest()[:16],
            "stats": {"included": sum(1 for s in sources if s.get("ok")),
                      "missing": sum(1 for s in sources if not s.get("ok"))},
            "includes": paths}


def build_c_pass2(run_dir: Path) -> dict:
    """C pass-2 (reveal) evidence: all blind arch reviews + X reconcile +
    consolidated review in ONE file (single-attachment chats)."""
    from agent_core.server.council_pack import _read_spec

    def rel(p):  # noqa: E731
        try:
            return str(Path(p).relative_to(ROOT))
        except ValueError:
            return str(p)

    names = ["M_ARCH_REVIEW.md", "G_ARCH_REVIEW.md", "X_ARCH_REVIEW.md",
             "X_REVIEW.md", "CONSOLIDATED_REVIEW.md"]
    # skip only true blanks (sentinel present AND no end marker at tail);
    # a filled reply pasted below the template header still counts.
    paths = [rel(run_dir / n) for n in names
             if (run_dir / n).exists() and not is_blank(run_dir / n)]
    sources = [_read_spec({"path": p, "group": "C pass-2 reveal"})
               for p in paths]
    md = _render_evidence(sources, "PIE C Pass-2 Evidence (reveal)")
    out = run_dir / "C_INPUT_PASS2.md"
    out.write_text(md, encoding="utf-8")
    return {"out": rel(out),
            "sha256": hashlib.sha256(md.encode()).hexdigest()[:16],
            "stats": {"included": sum(1 for s in sources if s.get("ok")),
                      "missing": sum(1 for s in sources if not s.get("ok"))},
            "includes": paths}


def build_d_input(run_dir: Path) -> dict:
    """Standby-author (D) evidence bundle: C synthesis + consolidation +
    all blind/reveal reviews + implementation reports in ONE hash-headed
    file (IMP/M6: native members get the same frozen bundle as X/C)."""
    from agent_core.server.council_pack import _read_spec

    def rel(p):  # noqa: E731
        try:
            return str(Path(p).relative_to(ROOT))
        except ValueError:
            return str(p)

    names = ["C_SYNTHESIS.md", "CONSOLIDATED_REVIEW.md", "M_ARCH_REVIEW.md",
             "G_ARCH_REVIEW.md", "X_ARCH_REVIEW.md", "X_VERIFY.md",
             "X_REVIEW.md", "G001_IMPL_REPORT.md", "X001_IMPL_REPORT.md",
             "C_BLIND_ASSESSMENT.md"]
    paths = [rel(run_dir / n) for n in names
             if (run_dir / n).exists() and not is_blank(run_dir / n)]
    sources = [_read_spec({"path": p, "group": "D standby-author evidence"})
               for p in paths]
    md = _render_evidence(sources, "PIE D Standby-Author Evidence")
    out = run_dir / "D_INPUT_PASS.md"
    out.write_text(md, encoding="utf-8")
    return {"out": rel(out),
            "sha256": hashlib.sha256(md.encode()).hexdigest()[:16],
            "stats": {"included": sum(1 for s in sources if s.get("ok")),
                      "missing": sum(1 for s in sources if not s.get("ok"))},
            "includes": paths}


def check_traceability(run_dir: Path) -> dict:
    """IMP-D12/M8: every AC-* item cited by reviewers must appear in the
    authoring output's traceability table (or be explicitly PARKED there).
    Returns missing ids; used at the draft gate before execution."""
    import re
    src_names = ["M_ARCH_REVIEW.md", "G_ARCH_REVIEW.md", "X_ARCH_REVIEW.md",
                 "X_REVIEW.md", "C_SYNTHESIS.md", "CONSOLIDATED_REVIEW.md"]
    wanted: set[str] = set()
    for n in src_names:
        p = run_dir / n
        if p.exists() and not is_blank(p):
            wanted |= set(re.findall(r"AC-[MGXC][0-9]+", p.read_text(encoding="utf-8", errors="ignore")))
    target = None
    for cand in ("DEEPSEEK_OUTPUT.md", "CLAUDE_OUTPUT.md"):
        p = run_dir / cand
        if p.exists() and not is_blank(p):
            target = p
            break
    if target is None:
        return {"ok": False, "checked": len(wanted), "missing": sorted(wanted),
                "error": "no filled authoring output (DEEPSEEK_OUTPUT.md/CLAUDE_OUTPUT.md)"}
    body = target.read_text(encoding="utf-8", errors="ignore")
    missing = sorted(i for i in wanted if i not in body)
    return {"ok": not missing, "checked": len(wanted), "missing": missing,
            "target": target.name}


def snapshot_manifest(paths: list[Path]) -> dict:
    """IMP-D27: {relative path: sha256[:16]} for files under paths (dirs
    recursed, __pycache__ skipped). Pre/post snapshots around delegated
    authoring prove exactly which paths changed — prose attestations don't."""
    out: dict[str, str] = {}
    for base in paths:
        files = [base] if base.is_file() else sorted(
            q for q in base.rglob("*") if q.is_file() and "__pycache__" not in q.parts)
        for f in files:
            try:
                rel = str(f.relative_to(ROOT)) if f.is_absolute() else str(f)
            except ValueError:
                rel = str(f)
            out[rel] = hashlib.sha256(f.read_bytes()).hexdigest()[:16]
    return out


def check_manifest(manifest: dict, paths: list[Path]) -> dict:
    now = snapshot_manifest(paths)
    added = sorted(set(now) - set(manifest))
    removed = sorted(set(manifest) - set(now))
    changed = sorted(k for k in set(now) & set(manifest) if now[k] != manifest[k])
    return {"ok": not (added or removed or changed),
            "added": added, "removed": removed, "changed": changed}


_SHELL_EQUIVALENTS = [
    ("packet probe (IMP-D25/R4)", "python scripts/dev/packet_probe.py --artifact <f> --canonical <c> [--require-field ID=path]", "read-only"),
    ("blanks/bundles/manifest/traceability", "python scripts/dev/council_turn_init.py --cycle <id> [--check-traceability] [--manifest-out <f> --manifest-paths <dirs>] [--manifest-check <f>]", "writes run-dir artifacts only"),
    ("context bundle verify", "python scripts/dev/context_pack_sm.py verify --bundle <f>", "read-only"),
    ("workflow SM status/advance", "python scripts/dev/handout_sm.py --graph <g.json> --key <sim:id> status", "status read-only; advance mutates SM state"),
    ("freeze check", "python scripts/ops/freeze_manifest.py --check", "read-only"),
    ("doc parity", "python scripts/dev/doc_parity_gate.py --check --min-pass 10", "read-only"),
    ("rules registry check", "python scripts/dev/rules_registry.py --check", "read-only"),
    ("record iteration", "python scripts/dev/record_iteration.py --spec <file> --write --render", "writes kernel iteration node"),
    ("full tool catalog", "system_devpt_reports/agent_core/TOOL_CATALOG.md (generated by scripts/dev/tool_catalog.py)", "read-only reference"),
]


def write_tool_card(run_dir: Path) -> dict:
    """Per-run tool card (IMP-D2/D3/D6): full exposed surface for the
    coordinator + shell equivalents for subagents without pie namespace."""
    exposed_names: dict[str, list[str]] = {}
    hidden_names: dict[str, list[str]] = {}
    note = ""
    try:
        sys.path.insert(0, str(ROOT / "codebase"))
        from agent_core.config import (resolve_active_tool_packs,
                                       resolve_mcp_always_expose)
        from agent_core.tools import registry
        cats = {"search"}
        if resolve_mcp_always_expose() == "meta":
            cats |= {"meta", "chain"}
        cats |= {"kernel", "sim", "git", "code_rag", "observer", "debate",
                 "chain", "develop"} & set(resolve_active_tool_packs())
        for name in sorted(registry._tools):
            bucket = exposed_names if registry._categories.get(name) in cats else hidden_names
            bucket.setdefault(registry._categories.get(name, "?"), []).append(name)
    except Exception as exc:  # card must never block turn init
        note = f"registry introspection unavailable: {exc}"
    parts = ["# Tool card — GENERATED by council_turn_init (do not hand-edit)", ""]
    if note:
        parts.append(f"> {note}")
        parts.append("")
    parts.append("## MCP-exposed tools (coordinator session)")
    parts.append("")
    for cat in sorted(exposed_names):
        parts.append(f"- **{cat}**: " + ", ".join(f"`{n}`" for n in exposed_names[cat]))
    parts.append("")
    parts.append("## Registered but not exposed here (CAT_FILE never; others pack-gated)")
    parts.append("")
    for cat in sorted(hidden_names):
        parts.append(f"- **{cat}**: " + ", ".join(f"`{n}`" for n in hidden_names[cat]))
    parts.append("")
    parts.append("## Subagent shell equivalents (no pie namespace in delegated sessions)")
    parts.append("")
    parts.append("| Need | Shell command | Side effects |")
    parts.append("|---|---|---|")
    for need, cmd, side in _SHELL_EQUIVALENTS:
        parts.append(f"| {need} | `{cmd}` | {side} |")
    parts.append("")
    out = run_dir / "TOOL_CARD.md"
    out.write_text("\n".join(parts) + "\n", encoding="utf-8")
    return {"out": str(out.relative_to(ROOT)) if out.is_absolute() else str(out),
            "exposed": sum(len(v) for v in exposed_names.values()),
            "hidden": sum(len(v) for v in hidden_names.values())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cycle", default="batch11")
    ap.add_argument("--runs-root", default=str(RUNS_ROOT))
    ap.add_argument("--no-bundle", action="store_true",
                    help="create blank templates only (fast/tests)")
    ap.add_argument("--check-traceability", action="store_true",
                    help="verify every reviewer AC-* id appears in the "
                         "authoring output traceability (exit 1 if missing)")
    ap.add_argument("--manifest-out", help="write changed-paths snapshot JSON here (IMP-D27)")
    ap.add_argument("--manifest-check", help="compare workspace against snapshot JSON (exit 1 on diffs)")
    ap.add_argument("--manifest-paths", help="comma-separated files/dirs to snapshot")
    a = ap.parse_args(argv)
    if a.check_traceability:
        run_dir = Path(a.runs_root) / a.cycle
        result = check_traceability(run_dir)
        print(json.dumps(result, indent=2))
        return 0 if result["ok"] else 1
    if a.manifest_out or a.manifest_check:
        targets = [Path(p) for p in (a.manifest_paths or "").split(",") if p.strip()]
        if a.manifest_out:
            snap = snapshot_manifest(targets)
            Path(a.manifest_out).write_text(json.dumps(
                {"paths": [str(t) for t in targets], "files": snap}, indent=2))
            print(json.dumps({"ok": True, "files": len(snap), "out": a.manifest_out}))
            return 0
        stored = json.loads(Path(a.manifest_check).read_text())
        result = check_manifest(stored["files"], targets)
        print(json.dumps(result, indent=2))
        return 0 if result["ok"] else 1
    run_dir = Path(a.runs_root) / a.cycle
    created, skipped = create_blanks(run_dir)
    result = {"ok": True, "cycle": a.cycle, "run_dir": str(run_dir),
              "created": created, "skipped_filled": skipped}
    try:
        result["tool_card"] = write_tool_card(run_dir)
    except Exception as exc:  # card is advisory; blanks/bundles still valid
        result["tool_card_error"] = str(exc)
    if not a.no_bundle:
        try:
            result["pass1"] = build_x_pass1(run_dir)
            result["pass2"] = build_x_bundle(run_dir)
            result["pass2b"] = build_x_pass2b(run_dir)
            result["c_pass1"] = build_c_pass1(run_dir)
            result["c_pass2"] = build_c_pass2(run_dir)
            result["d_pass"] = build_d_input(run_dir)
        except Exception as exc:  # blanks still created; bundles are regenerable
            result["bundle_error"] = str(exc)
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
