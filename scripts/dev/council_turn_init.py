#!/usr/bin/env python3
"""Council turn initializer: blank output templates + one-file pass bundles.

    conda run -n myenv python scripts/dev/council_turn_init.py --cycle batch11

Creates, under batch_authoring/runs/<cycle>/:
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
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))
sys.path.insert(0, str(ROOT / "scripts/dev"))

RUNS_ROOT = ROOT / "batch_authoring/runs"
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
    return {"out": str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out),
            "exposed": sum(len(v) for v in exposed_names.values()),
            "hidden": sum(len(v) for v in hidden_names.values())}


def write_run_manifest(run_dir: Path) -> dict:
    """Write RUN_MANIFEST.md: per-run artifact paths, paste-target rule,
    status front-matter skeleton, required probe command and evidence
    snapshot commands. Always regenerated so it never goes stale."""
    artifacts = list(BLANKS.keys()) + ["TOOL_CARD.md"] + [
        "X_INPUT_PASS1.md", "X_INPUT_PASS2.md", "X_INPUT_PASS2B.md",
        "C_INPUT_PASS1.md", "C_INPUT_PASS2.md", "D_INPUT_PASS.md"]
    run_disp = str(run_dir.relative_to(ROOT)) if run_dir.is_relative_to(ROOT) else str(run_dir)
    lines = [
        "# RUN_MANIFEST — GENERATED by council_turn_init (do not hand-edit)",
        "",
        f"Run dir: `{run_disp}`",
        "",
        "## Artifact paths",
        "",
        "| Artifact (path relative to run dir) | Kind |",
        "|---|---|",
    ]
    for name in artifacts:
        if name in BLANKS:
            kind = "blank paste target"
        elif name == "TOOL_CARD.md":
            kind = "generated tool card"
        else:
            kind = "generated input bundle"
        lines.append(f"| `{name}` | {kind} |")
    lines += [
        "",
        "## Paste-target rule",
        "",
        "- Blank paste targets start with `<!-- TEMPLATE:BLANK -->`; keep the "
        "header and paste the reply below the sentinel, ending with the "
        "expected marker in the last three non-blank lines (`TURN COMPLETE …`, "
        "`END OF BATCH …`, or `END OF CHATGPT …`).",
        "- A target counts as filled via `kernel.dev_artifacts.is_filled`: "
        "either the sentinel is gone or the end-marker tail is present. "
        "Never overwrite a filled target.",
        "",
        "## Status front-matter skeleton",
        "",
        "---",
        "AC-X08: MET",
        "AC-G02: PARTIAL",
        "---",
        "",
        "Allowed status values: MET, PARTIAL, NOT MET, OPEN, PARKED, "
        "NOT EXECUTED, REPORTED.",
        "",
        "## Required probe command",
        "",
        "    python scripts/dev/packet_probe.py --artifact <artifact.md> "
        "--canonical batch_authoring/"
        "H88_CANONICAL.md",
        "",
        "## Evidence snapshot command",
        "",
        "    python scripts/dev/council_turn_init.py --manifest-out "
        "<snapshot.json> --manifest-paths <dirs>",
        "    python scripts/dev/council_turn_init.py --manifest-check "
        "<snapshot.json> --manifest-paths <dirs>",
        "",
    ]
    out = run_dir / "RUN_MANIFEST.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return {"out": str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out),
            "artifacts": len(artifacts)}


def append_imp_status(path: Path, lines: list[str]) -> dict:
    """Append status lines under an existing '## Status' section (or create
    the section at EOF); existing bytes are preserved, never rewritten."""
    path = Path(path)
    block = [str(ln).rstrip("\n") for ln in lines]
    if not block:
        return {"ok": False, "error": "no lines to append"}
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    raw_lines = existing.splitlines(keepends=True)
    heading_idx = None
    for i, line in enumerate(raw_lines):
        if re.match(r"^##\s+Status(?:\b.*)?$", line.rstrip("\r\n")):
            heading_idx = i
    inserted = [f"{ln}\n" for ln in block]
    if heading_idx is None:
        prefix = existing
        if prefix and not prefix.endswith("\n"):
            prefix += "\n"
        if prefix and not prefix.endswith("\n\n"):
            prefix += "\n"
        new_text = prefix + "## Status\n" + "".join(inserted)
        section_created = True
    else:
        end_idx = len(raw_lines)
        for j in range(heading_idx + 1, len(raw_lines)):
            if re.match(r"^#{1,2}\s+", raw_lines[j]):
                end_idx = j
                break
        before = raw_lines[:end_idx]
        after = raw_lines[end_idx:]
        if before and not before[-1].endswith("\n"):
            before[-1] += "\n"
        insert = "".join(inserted)
        if after and not insert.endswith("\n\n"):
            insert += "\n"
        new_text = "".join(before) + insert + "".join(after)
        section_created = False
    path.write_text(new_text, encoding="utf-8")
    return {"ok": True, "path": str(path), "appended": len(block),
            "section_created": section_created}


PROMPT_TEMPLATES = {
    "author": (
        "Author the assigned handout/artifact from the inputs listed in "
        "RUN_MANIFEST.md. Evidence only; do not invent peer opinions.",
        [
            "Fill the assigned handout/artifact in the run directory.",
            "Cite evidence as `path.md` §Section using the heading template.",
            "End the reply with the required marker from RUN_MANIFEST.md.",
        ],
    ),
    "implement": (
        "Implement ONLY the approved scoped items assigned to this turn.",
        [
            "One file per edit; keep each file under 500 lines.",
            "Record exact test commands and counts verbatim in the report.",
            "Append status lines with `--imp-append`; never rewrite history.",
        ],
    ),
    "verify": (
        "Verify the artifact independently against criteria and evidence.",
        [
            "Run `packet_probe.py` before reporting; report its ok/rc verbatim.",
            "Report PASS/PARTIAL/FAIL per criterion with file+section citations.",
            "Re-stamp artifacts via `probe_stamp.py --stamp` before close.",
        ],
    ),
}


def emit_prompt(run_dir: Path, stage: str, cycle: str | None = None) -> dict:
    """Generate DELEGATE_PROMPT_<stage>.md with run-dir paths + constraints."""
    key = str(stage or "").strip().lower()
    if key not in PROMPT_TEMPLATES:
        return {"ok": False, "error": f"unknown stage {stage!r}; choose "
                                       f"{sorted(PROMPT_TEMPLATES)}"}
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    cycle = cycle or run_dir.name
    focus, bullets = PROMPT_TEMPLATES[key]
    try:
        shown = str(run_dir.resolve().relative_to(ROOT))
    except ValueError:
        shown = str(run_dir.resolve())
    lines = [
        f"# Delegated prompt — {key} ({cycle})",
        "",
        f"Run directory: `{shown}`",
        "",
        "## Task",
        "",
        focus,
        "",
        "## Constraints",
        "",
        "- No git commands and no git mutations.",
        "- Edit only files assigned to this stage; one logical file per edit.",
        "- Keep headings in the run-dir artifact template; use `##` sections.",
        "- Token conventions: `UNK-not-observed(<reason>)`, "
        "`HUMAN-FILL(<field>)`, typed `HASH(recorded|observed, <source>)`.",
        "- Never overwrite a filled paste-target; append below the sentinel.",
    ]
    lines += [f"- {b}" for b in bullets]
    lines += [
        "",
        "## Run-dir paths",
        "",
        f"- Manifest: `{shown}/RUN_MANIFEST.md`",
        f"- Tool card: `{shown}/TOOL_CARD.md`",
        f"- Probe stamp: `{shown}/.probe_stamp.json`",
        "",
        "## Probe command",
        "",
        "    python scripts/dev/packet_probe.py --artifact "
        f"{shown}/<artifact.md> --canonical "
        "batch_authoring/H88_CANONICAL.md",
        "",
        "## Scope commands",
        "",
        "    python scripts/dev/council_turn_init.py --scope-start "
        "<snapshot.json> --scope-paths <paths>",
        "    python scripts/dev/council_turn_init.py --scope-check "
        "<snapshot.json> --scope-paths <paths> [--allow-added <substr>]",
        "",
    ]
    out = run_dir / f"DELEGATE_PROMPT_{key}.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return {"ok": True, "stage": key, "out": str(out),
            "bytes": len("\n".join(lines).encode("utf-8"))}


def scope_start(snapshot_path: Path, paths: list[Path]) -> dict:
    """Write a delegated-turn pre-scope snapshot (paths + file hashes)."""
    snapshot_path = Path(snapshot_path)
    snap = snapshot_manifest(paths)
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot_path.write_text(json.dumps(
        {"paths": [str(p) for p in paths], "files": snap},
        indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {"ok": True, "out": str(snapshot_path), "files": len(snap),
            "paths": [str(p) for p in paths]}


def scope_check(snapshot_path: Path, paths: list[Path],
                allow_added: list[str] | None = None) -> dict:
    """Compare workspace scope against snapshot; report out-of-scope diffs."""
    snapshot_path = Path(snapshot_path)
    stored = json.loads(snapshot_path.read_text(encoding="utf-8"))
    files = stored["files"] if isinstance(stored, dict) else stored
    targets = paths or [Path(p) for p in (stored.get("paths", [])
                                           if isinstance(stored, dict) else [])]
    allow = allow_added or []
    now = snapshot_manifest(targets)
    added = sorted(set(now) - set(files))
    removed = sorted(set(files) - set(now))
    changed = sorted(k for k in set(now) & set(files) if now[k] != files[k])
    allowed_added = [p for p in added if any(s in p for s in allow)]
    out_of_scope_added = [p for p in added if p not in allowed_added]
    ok = not (removed or changed or out_of_scope_added)
    return {"ok": ok, "snapshot": str(snapshot_path),
            "added": added, "allowed_added": allowed_added,
            "out_of_scope_added": out_of_scope_added,
            "out_of_scope": sorted(set(out_of_scope_added + changed)),
            "removed": removed, "changed": changed}


def kickoff_gate(run_dir: Path) -> dict:
    """Batch-12 kickoff gate: OPEN_ACTIONS.md with non-empty Operator ack/
    Waiver, IMP_INDEX.md with applied/open marker row, TOOL_CARD.md."""
    checks: dict = {}
    missing: list[str] = []
    oa = run_dir / "OPEN_ACTIONS.md"
    ack = False
    if oa.exists():
        for line in oa.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.match(r"^\s*(?:Operator ack|Waiver)\s*:\s*(.+?)\s*$",
                         line, flags=re.I)
            # HUMAN-FILL(...) placeholder is NOT an ack (gate integrity:
            # strip placeholder tokens before testing non-emptiness).
            if m and re.sub(r"HUMAN-FILL\([^)]*\)|<!--.*?-->", "",
                            m.group(1)).strip(" ,;-"):
                ack = True
                break
    checks["open_actions"] = {"ok": oa.exists() and ack, "exists": oa.exists(),
                              "ack_or_waiver": ack}
    if not checks["open_actions"]["ok"]:
        missing.append("OPEN_ACTIONS.md")

    imp = run_dir / "IMP_INDEX.md"
    marker = False
    if imp.exists():
        for line in imp.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            has_word = bool(re.search(r"\b(?:applied|open)\b", s, flags=re.I))
            rowish = ("|" in s or s.startswith(("-", "*"))
                      or bool(re.search(r"\bIMP-[A-Za-z0-9]+\b", s)))
            if has_word and rowish:
                marker = True
                break
    checks["imp_index"] = {"ok": imp.exists() and marker, "exists": imp.exists(),
                           "marker_row": marker}
    if not checks["imp_index"]["ok"]:
        missing.append("IMP_INDEX.md")

    card = run_dir / "TOOL_CARD.md"
    checks["tool_card"] = {"ok": card.exists(), "exists": card.exists()}
    if not checks["tool_card"]["ok"]:
        missing.append("TOOL_CARD.md")
    return {"ok": all(c["ok"] for c in checks.values()),
            "checks": checks, "missing": missing}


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
    ap.add_argument("--imp-append", metavar="FILE",
                    help="append --imp-line lines under a Status section (never rewrites)")
    ap.add_argument("--imp-line", action="append", default=[],
                    help="status line for --imp-append (repeatable)")
    ap.add_argument("--kickoff-gate", action="store_true",
                    help="gate Batch-12 kickoff: OPEN_ACTIONS ack/waiver, IMP_INDEX marker, TOOL_CARD")
    ap.add_argument("--emit-prompt", metavar="STAGE",
                    help="write DELEGATE_PROMPT_<stage>.md for author|implement|verify")
    ap.add_argument("--scope-start", metavar="FILE",
                    help="write delegated-turn scope snapshot JSON")
    ap.add_argument("--scope-check", metavar="FILE",
                    help="diff current scope against snapshot (exit 1 on out-of-scope)")
    ap.add_argument("--scope-paths", default="",
                    help="comma-separated files/dirs for --scope-start/--scope-check")
    ap.add_argument("--allow-added", action="append", default=[],
                    help="substring allowed for added paths in --scope-check")
    a = ap.parse_args(argv)
    scope_targets = [Path(p) for p in a.scope_paths.split(",") if p.strip()]
    if a.emit_prompt:
        result = emit_prompt(Path(a.runs_root) / a.cycle, a.emit_prompt, a.cycle)
        print(json.dumps(result, indent=2))
        return 0 if result["ok"] else 1
    if a.scope_start:
        result = scope_start(Path(a.scope_start), scope_targets)
        print(json.dumps(result, indent=2))
        return 0 if result["ok"] else 1
    if a.scope_check:
        result = scope_check(Path(a.scope_check), scope_targets, a.allow_added)
        print(json.dumps(result, indent=2))
        return 0 if result["ok"] else 1
    if a.kickoff_gate:
        result = kickoff_gate(Path(a.runs_root) / a.cycle)
        print(json.dumps(result, indent=2))
        return 0 if result["ok"] else 1
    if a.imp_append:
        if not a.imp_line:
            print(json.dumps({"ok": False,
                              "error": "--imp-append requires at least one --imp-line"}, indent=2))
            return 1
        result = append_imp_status(Path(a.imp_append), a.imp_line)
        print(json.dumps(result, indent=2))
        return 0 if result["ok"] else 1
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
    result["run_manifest"] = write_run_manifest(run_dir)
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
