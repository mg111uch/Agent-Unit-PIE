"""Deterministic, read-only Council Context Pack builder.

Curates the allowlisted manifest in `council_manifest.py` into one Markdown
pack an external planning agent (Claude/GPT/Gemini/Grok/Muse/...) can consume
without repository access. This module never writes files, opens live stores,
or invents state: missing sources are reported explicitly in the pack.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

from agent_core.server.council_manifest import DEFAULT_QUESTION, PRESETS

WS = Path(__file__).resolve().parents[3]
ROOT_FILES = frozenset({"HANDOVER.md", "README.md"})
ROOTS = (
    "generated_reports",
    "system_devpt_reports",
    "organism_architecture",
    "pie_development_intelligence",
    "data/workflows",
    "batch_authoring",  # authoring kit moved to project root 2026-12-22
    "legacy_project_docs",  # archived handout batches (density references)
)
MAX_FILE_BYTES = 2_000_000
STALE_AFTER_HOURS = 24.0


def _resolve(rel: str, extra_roots: tuple[str, ...] = ()) -> tuple[Path | None, str | None]:
    """Resolve a workspace-relative path inside the documentation allowlist.

    `extra_roots` (2026-12-22 module-question packs): additional workspace
    roots a trusted repo config may read (e.g. codebase/modules/<mod> for
    code). Empty by default — preset behaviour is unchanged.
    """
    if not isinstance(rel, str) or not rel.strip() or "\x00" in rel:
        return None, "invalid path"
    rel = rel.strip()
    if rel.startswith(("/", "\\")):
        return None, "absolute paths are not allowed"
    if ".." in Path(rel).parts:
        return None, "path traversal is not allowed"
    try:
        resolved = (WS / rel).resolve()
    except OSError:
        return None, "path cannot be resolved"
    if rel in ROOT_FILES:
        if resolved.parent == WS:
            return resolved, None
        return None, "root file resolved outside the workspace"
    for root in (*ROOTS, *extra_roots):
        base = (WS / root).resolve()
        if resolved == base or base in resolved.parents:
            return resolved, None
    return None, "path is outside the documentation allowlist"


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


def _read_spec(spec: dict, extra_roots: tuple[str, ...] = ()) -> dict:
    rel = spec["path"]
    path, err = _resolve(rel, extra_roots=extra_roots)
    if err:
        return {"path": rel, "ok": False, "error": err}
    try:
        stat = path.stat()
    except OSError:
        return {"path": rel, "ok": False, "error": f"missing {rel}"}
    if not path.is_file():
        return {"path": rel, "ok": False, "error": f"not a file: {rel}"}
    if stat.st_size > MAX_FILE_BYTES:
        return {"path": rel, "ok": False,
                "error": f"file too large ({stat.st_size} bytes)"}
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return {"path": rel, "ok": False, "error": f"unreadable {rel}: {exc}"}

    text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()
    total_lines = len(lines)
    truncated = False
    if spec.get("tail") and total_lines > int(spec["tail"]):
        lines = lines[-int(spec["tail"]):]
        truncated = True
    if spec.get("head") and total_lines > int(spec["head"]):
        lines = lines[:int(spec["head"])]
        truncated = True

    age_h = max(0.0, (datetime.now(timezone.utc).timestamp() - stat.st_mtime) / 3600.0)
    content = "\n".join(lines)
    if content and not content.endswith("\n"):
        content += "\n"
    note = spec.get("note")
    if truncated:
        kept = len(lines)
        trunc_note = (f"Included an excerpt: {kept} of {total_lines} lines. "
                      "Earlier content remains in the repository.")
        note = f"{note} {trunc_note}" if note else trunc_note
    # IMP-D09: head-excerpt self-check — a PLAN_STATE excerpt that drops the
    # newest handout rows silently misleads every later reviewer (the AC-G03
    # tail-excerpt defect). Flag when the newest H## row is outside it.
    excerpt_newest = None
    excerpt_stale = False
    if truncated and rel.endswith("PLAN_STATE.md"):
        import re as _re
        ids = _re.findall(r"^\| (H\d+) \|", text, flags=_re.M)
        if ids:
            excerpt_newest = max(ids, key=lambda s: int(s[1:]))
            excerpt_stale = f"| {excerpt_newest} |" not in content
    return {
        "path": rel,
        "ok": True,
        "group": spec.get("group", ""),
        "content": content,
        "byte_size": len(content.encode("utf-8")),
        "total_lines": total_lines,
        "line_count": len(lines),
        "truncated": truncated,
        "note": note,
        "excerpt_stale": excerpt_stale,
        "excerpt_newest": excerpt_newest,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "mtime": _iso(stat.st_mtime),
        "age_hours": round(age_h, 2),
        "freshness": "fresh" if age_h <= STALE_AFTER_HOURS else "stale",
    }


def _expand_specs(spec: dict) -> list[dict]:
    """Expand a `glob` entry into concrete allowlisted file specs.

    Globs are static manifest constants, never user input; every match still
    passes the same allowlist resolver before it can enter a pack.
    """
    pattern = spec.get("glob")
    if not pattern:
        return [spec]
    out: list[dict] = []
    for path in sorted(WS.glob(pattern)):
        try:
            rel = path.relative_to(WS).as_posix()
        except ValueError:
            continue
        resolved, err = _resolve(rel)
        if err or resolved is None or not resolved.is_file():
            continue
        item = dict(spec)
        item.pop("glob", None)
        item["path"] = rel
        out.append(item)
    return out


def _unique_files(groups: list[dict]) -> list[dict]:
    seen: set[str] = set()
    out = []
    for group in groups:
        for spec in group["files"]:
            for expanded in _expand_specs(spec):
                if expanded["path"] in seen:
                    continue
                seen.add(expanded["path"])
                item = dict(expanded)
                item["group"] = group["title"]
                out.append(item)
    return out


def _pack_id(preset: str, sources: list[dict]) -> str:
    h = hashlib.sha256()
    h.update(preset.encode())
    for src in sources:
        h.update(b"\0" + src["path"].encode())
        if src.get("ok"):
            h.update(b"\0" + src["sha256"].encode())
            h.update(f"\0{src['line_count']}".encode())
    prefix = PRESETS[preset]["prefix"]
    return f"PIE-CTX-{prefix}-{h.hexdigest()[:10].upper()}"


def _kb(n: int) -> str:
    return f"{n / 1024.0:.1f} KB"


def _render(preset: str, question: str, generated_at: str,
            sources: list[dict], warnings: list[str], pack_id: str) -> str:
    meta = PRESETS[preset]
    ok = [s for s in sources if s.get("ok")]
    total_bytes = sum(s["byte_size"] for s in ok)
    total_lines = sum(s["line_count"] for s in ok)
    est_tokens = max(1, int(total_bytes / 4))

    out: list[str] = []
    out.append("# PIE Council Context Pack\n")
    out.append("A deterministic, read-only snapshot of the documents an "
               "external planning agent needs to reason about PIE.\n")
    out.append("## Pack metadata\n")
    out.append(f"- pack_id: `{pack_id}`")
    out.append(f"- preset: `{preset}` ({meta['label']})")
    out.append(f"- generated_at: {generated_at}")
    out.append(f"- audience: {meta['audience']}")
    out.append(f"- purpose: {meta['purpose']}")
    out.append(f"- sources: {len(ok)} included, {len(sources) - len(ok)} missing")
    out.append(f"- size: {_kb(total_bytes)}, {total_lines} lines, "
               f"~{est_tokens:,} tokens (estimated)")
    out.append(f"- reading_order: {meta['reading_order']}\n")

    out.append("## How to use this pack\n")
    out.append("You are acting as an external PIE Development Council member. "
               "Every council member reviewing this version receives the same "
               "corpus and pack_id.\n")
    out.append("Rules:\n")
    out.append("1. Treat only statements labelled DOCUMENTED or VERIFIED as "
               "facts. Treat INFERRED, PROPOSED, UNKNOWN and CONFLICT as "
               "unverified claims.")
    out.append("2. Do not assume access to source code, runtime state, live "
               "stores or files not contained in this pack.")
    out.append("3. Cite file paths and the pack_id when making claims. Call out "
               "contradictions between documents explicitly.")
    out.append("4. Prefer concrete, scoped recommendations over generic advice; "
               "respect the recorded ownership and decision gates.")
    out.append("5. Never propose edits to canonical decisions or live stores "
               "without human approval.\n")
    out.append("Expected response shape: verdict, top risks, contradictions or "
               "doc drift, concrete recommendations, open questions, and any "
               "files you would request in a follow-up.\n")

    out.append("## Council question\n")
    out.append(question.strip() or DEFAULT_QUESTION)
    out.append("")

    if warnings:
        out.append("## Freshness and completeness warnings\n")
        for warning in warnings:
            out.append(f"- {warning}")
        out.append("")

    # IMP-D10: artifacts reviewers historically cited but were never given —
    # listed explicitly so UNK claims resolve without follow-up requests.
    absent = meta.get("absent") or []
    if absent:
        out.append("## Cited but absent — not in this pack\n")
        out.append("These are NOT included. Treat claims depending on them "
                   "as UNK and name them explicitly.\n")
        for item in absent:
            out.append(f"- {item}")
        out.append("")

    out.append("## Contents and reading order\n")
    n = 0
    for group in meta["groups"]:
        group_sources = [s for s in sources if s.get("group") == group["title"]]
        if not group_sources:
            continue
        out.append(f"### {group['title']}\n")
        if group.get("intro"):
            out.append(f"{group['intro']}\n")
        for src in group_sources:
            if not src.get("ok"):
                out.append(f"- `{src['path']}` — MISSING "
                           f"({src.get('error', 'unavailable')})")
                continue
            n += 1
            note = f" — {src['note']}" if src.get("note") else ""
            out.append(f"{n}. `{src['path']}` — {_kb(src['byte_size'])}, "
                       f"{src['line_count']} lines, {src['freshness']}{note}")
        out.append("")

    out.append("## Source documents\n")
    out.append("Each section below is reproduced verbatim from the repository "
               "snapshot identified in its header.\n")

    for group in meta["groups"]:
        group_sources = [s for s in sources
                         if s.get("group") == group["title"] and s.get("ok")]
        if not group_sources:
            continue
        out.append(f"## {group['title']}\n")
        for src in group_sources:
            out.append(f"### `{src['path']}`\n")
            out.append(f"- group: {group['title']}")
            out.append(f"- bytes: {src['byte_size']}")
            out.append(f"- lines: {src['line_count']} of {src['total_lines']}")
            out.append(f"- modified: {src['mtime']} ({src['freshness']}, "
                       f"{src['age_hours']}h old)")
            out.append(f"- sha256: `{src['sha256']}`")
            if src.get("note"):
                out.append(f"- note: {src['note']}")
            out.append("")
            out.append(f"<!-- BEGIN {src['path']} -->")
            out.append(src["content"].rstrip("\n"))
            out.append(f"<!-- END {src['path']} -->")
            out.append("")

    out.append("---\n")
    out.append(f"End of `{pack_id}`. Generated read-only by the PIE Operator "
               "Console; no canonical document was modified.")
    return "\n".join(out) + "\n"


def build_pack(preset: str = "architecture", question: str = "") -> dict:
    """Build one pack. Raises KeyError for an unknown preset."""
    if preset not in PRESETS:
        raise KeyError(preset)
    specs = _unique_files(PRESETS[preset]["groups"])
    sources = [_read_spec(spec) for spec in specs]

    warnings: list[str] = []
    for src in sources:
        if not src.get("ok"):
            warnings.append(f"missing source: `{src['path']}` "
                            f"({src.get('error', 'unavailable')})")
        elif src.get("truncated"):
            warnings.append(f"excerpt only: `{src['path']}` includes "
                            f"{src['line_count']} of {src['total_lines']} lines")
        elif src.get("freshness") != "fresh":
            warnings.append(f"stale source: `{src['path']}` is "
                            f"{src['age_hours']}h old")
        if src.get("ok") and src.get("excerpt_stale"):
            warnings.append(f"stale excerpt: `{src['path']}` excerpt lacks "
                            f"newest handout row {src.get('excerpt_newest')} "
                            "— widen the manifest head excerpt")

    total_bytes = sum(s["byte_size"] for s in sources if s.get("ok"))
    if total_bytes > 600_000:
        warnings.append(f"large pack: {_kb(total_bytes)} may exceed a small "
                        "context window; prefer the Handout Context preset.")
    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    pack_id = _pack_id(preset, sources)
    markdown = _render(preset, question, generated_at, sources, warnings, pack_id)

    return {
        "ok": True,
        "pack_id": pack_id,
        "preset": preset,
        "label": PRESETS[preset]["label"],
        "generated_at": generated_at,
        "question": question.strip() or DEFAULT_QUESTION,
        "stats": {
            "included": sum(1 for s in sources if s.get("ok")),
            "missing": sum(1 for s in sources if not s.get("ok")),
            "bytes": total_bytes,
            "lines": sum(s["line_count"] for s in sources if s.get("ok")),
            "estimated_tokens": max(1, int(total_bytes / 4)),
        },
        "sources": [
            {k: v for k, v in s.items() if k != "content"} for s in sources
        ],
        "warnings": warnings,
        "markdown": markdown,
    }


def _bundle_id(preset: str, prompt: dict, extras: list[dict],
               sources: list[dict]) -> str:
    h = hashlib.sha256()
    h.update(preset.encode())
    for src in [prompt] + extras + sources:
        h.update(b"\0" + src["path"].encode())
        if src.get("ok"):
            h.update(b"\0" + src["sha256"].encode())
    return f"PIE-BNDL-{h.hexdigest()[:10].upper()}"


def _source_block(src: dict, level: int) -> list[str]:
    out = [f"{'#' * level} `{src['path']}`", ""]
    if not src.get("ok"):
        out.append(f"- MISSING: {src.get('error', 'unavailable')}")
        return out
    out.append(f"- bytes: {src['byte_size']}")
    out.append(f"- lines: {src['line_count']} of {src['total_lines']}")
    out.append(f"- modified: {src['mtime']} ({src['freshness']}, "
               f"{src['age_hours']}h old)")
    out.append(f"- sha256: `{src['sha256']}`")
    if src.get("note"):
        out.append(f"- note: {src['note']}")
    out.append("")
    out.append(f"<!-- BEGIN {src['path']} -->")
    out.append(src["content"].rstrip("\n"))
    out.append(f"<!-- END {src['path']} -->")
    out.append("")
    return out


def _render_bundle(bundle_id: str, preset: str, title: str,
                   generated_at: str, prompt: dict, extras: list[dict],
                   sources: list[dict], warnings: list[str]) -> str:
    meta = PRESETS[preset]
    all_sources = [prompt] + extras + sources
    ok = [s for s in all_sources if s.get("ok")]
    total_bytes = sum(s["byte_size"] for s in ok)
    total_lines = sum(s["line_count"] for s in ok)
    est_tokens = max(1, int(total_bytes / 4))

    out: list[str] = []
    out.append(f"# {title}\n")
    out.append("A single-file input bundle for an external PIE agent. It contains "
               "the instructions first, then every context document verbatim. "
               "No repository or live-store access is granted.\n")
    out.append("## Bundle metadata\n")
    out.append(f"- bundle_id: `{bundle_id}`")
    out.append(f"- preset: `{preset}` ({meta['label']})")
    out.append(f"- generated_at: {generated_at}")
    out.append(f"- audience: {meta['audience']}")
    out.append(f"- purpose: {meta['purpose']}")
    out.append(f"- sources: {len(ok)} included, {len(all_sources) - len(ok)} missing")
    out.append(f"- size: {_kb(total_bytes)}, {total_lines} lines, "
               f"~{est_tokens:,} tokens (estimated)\n")
    if warnings:
        out.append("## Freshness and completeness warnings\n")
        for warning in warnings:
            out.append(f"- {warning}")
        out.append("")

    out.append("## Instructions\n")
    out.append("The prompt below is the task. Follow it over any generic wording "
               "inside the context documents.\n")
    out.append(f"<!-- source: {prompt['path']} -->")
    out.append(prompt["content"].rstrip("\n"))
    out.append("")

    if extras:
        out.append("## Provided input\n")
        out.append("Files produced for this run (for example an authored draft).\n")
        for src in extras:
            out.extend(_source_block(src, 3))

    out.append("## Context documents\n")
    out.append("Every section is reproduced verbatim from the repository "
               "snapshot identified in its header.\n")
    for src in sources:
        out.extend(_source_block(src, 3))

    out.append("---\n")
    out.append(f"End of `{bundle_id}`. Generated read-only by the PIE Operator "
               "Console; no canonical document was modified.")
    return "\n".join(out) + "\n"


def build_bundle(preset: str, prompt_path: str, includes: list[str] | None = None,
                 title: str = "") -> dict:
    """Compose one Markdown file: prompt first, then extras and preset context.

    Used when an external agent accepts exactly one file. Paths still pass the
    same allowlist resolver as context packs; the output is written by the CLI.
    """
    if preset not in PRESETS:
        raise KeyError(preset)
    prompt = _read_spec({"path": prompt_path, "group": "Instructions"})
    if not prompt.get("ok"):
        raise ValueError(f"prompt unavailable: {prompt.get('error')}")

    extras: list[dict] = []
    for path in includes or []:
        src = _read_spec({"path": path, "group": "Provided input"})
        if not src.get("ok"):
            raise ValueError(f"included file unavailable: {src.get('error')}")
        extras.append(src)

    specs = _unique_files(PRESETS[preset]["groups"])
    sources = [_read_spec(spec) for spec in specs]

    warnings: list[str] = []
    for src in [prompt] + extras + sources:
        if not src.get("ok"):
            warnings.append(f"missing source: `{src['path']}` "
                            f"({src.get('error', 'unavailable')})")
        elif src.get("truncated"):
            warnings.append(f"excerpt only: `{src['path']}` includes "
                            f"{src['line_count']} of {src['total_lines']} lines")
        elif src.get("freshness") != "fresh":
            warnings.append(f"stale source: `{src['path']}` is "
                            f"{src['age_hours']}h old")
        if src.get("ok") and src.get("excerpt_stale"):
            warnings.append(f"stale excerpt: `{src['path']}` excerpt lacks "
                            f"newest handout row {src.get('excerpt_newest')} "
                            "— widen the manifest head excerpt")

    total_bytes = sum(s["byte_size"] for s in sources if s.get("ok"))
    if total_bytes > 600_000:
        warnings.append(f"large bundle: {_kb(total_bytes)} may exceed a small "
                        "context window.")

    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    bundle_id = _bundle_id(preset, prompt, extras, sources)
    bundle_title = title or f"PIE {PRESETS[preset]['label']}"
    markdown = _render_bundle(bundle_id, preset, bundle_title, generated_at,
                              prompt, extras, sources, warnings)
    all_sources = [prompt] + extras + sources
    return {
        "ok": True,
        "bundle_id": bundle_id,
        "preset": preset,
        "title": bundle_title,
        "generated_at": generated_at,
        "stats": {
            "included": sum(1 for s in all_sources if s.get("ok")),
            "missing": sum(1 for s in all_sources if not s.get("ok")),
            "bytes": sum(s["byte_size"] for s in all_sources if s.get("ok")),
            "lines": sum(s["line_count"] for s in all_sources if s.get("ok")),
            "estimated_tokens": max(1, int(sum(
                s["byte_size"] for s in all_sources if s.get("ok")) / 4)),
        },
        "warnings": warnings,
        "sources": [
            {k: v for k, v in s.items() if k != "content"} for s in all_sources
        ],
        "markdown": markdown,
    }


def preset_summaries() -> list[dict]:
    out = []
    for preset, meta in PRESETS.items():
        specs = _unique_files(meta["groups"])
        out.append({
            "id": preset,
            "label": meta["label"],
            "purpose": meta["purpose"],
            "audience": meta["audience"],
            "file_count": len(specs),
            "files": [
                {
                    "path": spec["path"],
                    "group": spec.get("group", ""),
                    "note": spec.get("note", ""),
                }
                for spec in specs
            ],
        })
    return out
