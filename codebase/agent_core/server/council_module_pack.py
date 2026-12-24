"""Reusable module-question council pack workflow (2026-12-22).

Builds one shared read-only corpus for a council run from a small JSON config
(module, prefix, question, source groups, name-only manifest) and initialises
per-member output templates: every member gets the SAME corpus and pack_id,
only the pasted prompt/delta differs. All config paths are workspace-relative.
Consumed by `scripts/dev/context_pack_sm.py module-question`.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from agent_core.server import council_pack

WS = council_pack.WS
PREFIX_RE = re.compile(r"^[A-Z0-9]{2,6}$")
REQUIRED = ("module", "prefix", "label", "audience", "purpose",
            "reading_order", "question", "groups")
SENTINEL = "<!-- TEMPLATE:BLANK -->"


def _rel_ok(rel) -> bool:
    if not isinstance(rel, str) or not rel.strip():
        return False
    return not (rel.startswith(("/", "\\")) or Path(rel).is_absolute()
                or ".." in Path(rel).parts)


def load_config(path: str | Path) -> dict:
    """Load and validate a module-question JSON config. Raises ValueError."""
    p = Path(path)
    if not p.is_absolute():
        p = WS / p
    try:
        cfg = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read module-question config {path}: {exc}") from exc
    if not isinstance(cfg, dict):
        raise ValueError("module-question config must be a JSON object")
    missing = [k for k in REQUIRED if not cfg.get(k)]
    if missing:
        raise ValueError("module-question config missing required keys: "
                         + ", ".join(missing))
    prefix = str(cfg["prefix"]).strip().upper()
    if not PREFIX_RE.match(prefix):
        raise ValueError(f"invalid prefix {cfg['prefix']!r}: must match "
                         "^[A-Z0-9]{2,6}$ (letters/digits, 2-6 chars)")
    cfg["prefix"] = prefix
    groups = cfg["groups"]
    if not isinstance(groups, list) or not groups:
        raise ValueError("groups must be a non-empty list")
    for i, group in enumerate(groups):
        if not isinstance(group, dict) or not group.get("title") \
                or not isinstance(group.get("files"), list) or not group["files"]:
            raise ValueError(f"groups[{i}] needs a title and a non-empty files list")
        for rel in group["files"]:
            if not _rel_ok(rel):
                raise ValueError(f"groups[{i}] file path must be workspace-relative "
                                 f"without '..': {rel!r}")
    esp = cfg.get("evidence_summary_path")
    if esp is not None and not _rel_ok(esp):
        raise ValueError("evidence_summary_path must be workspace-relative "
                         f"without '..': {esp!r}")
    name_only = cfg.get("name_only") or {}
    if not isinstance(name_only, dict) or not isinstance(cfg.get("absent") or [], list):
        raise ValueError("name_only must be an object; absent must be a list")
    bad = [r for r in name_only.get("roots") or [] if not _rel_ok(r)]
    if bad:
        raise ValueError("name_only root must be workspace-relative "
                         f"without '..': {bad[0]!r}")
    return cfg


def _pack_id(module: str, prefix: str, sources: list[dict]) -> str:
    h = hashlib.sha256()
    h.update(f"module_question:{module}".encode())
    for src in sources:
        h.update(b"\0" + src["path"].encode())
        if src.get("ok"):
            h.update(b"\0" + src["sha256"].encode())
            h.update(f"\0{src['line_count']}".encode())
    return f"PIE-CTX-{prefix}-{h.hexdigest()[:10].upper()}"


def _evidence_summary(config: dict) -> str:
    if config.get("evidence_summary"):
        return str(config["evidence_summary"]).strip()
    rel = config.get("evidence_summary_path")
    try:
        return (WS / rel).read_text(encoding="utf-8").strip() if rel else ""
    except OSError:
        return ""


def _name_only(config: dict, included: set[str]) -> list[str]:
    no = config.get("name_only") or {}
    exts = tuple(no.get("extensions") or [".py"])
    found = set()
    for root in no.get("roots") or []:
        base = WS / root
        if base.is_dir():
            found |= {p.relative_to(WS).as_posix() for p in base.rglob("*")
                      if p.is_file() and p.suffix in exts}
    out = sorted(found - included)
    out.extend(e for e in no.get("extra_names") or [] if e not in out)
    return out


def _warnings(sources: list[dict]) -> list[str]:
    out: list[str] = []
    for s in sources:
        if not s.get("ok"):
            out.append(f"missing source: `{s['path']}` "
                       f"({s.get('error', 'unavailable')})")
        elif s.get("truncated"):
            out.append(f"excerpt only: `{s['path']}` includes "
                       f"{s['line_count']} of {s['total_lines']} lines")
        elif s.get("freshness") != "fresh":
            out.append(f"stale source: `{s['path']}` is {s['age_hours']}h old")
    return out


def _render(config: dict, question: str, generated_at: str,
            sources: list[dict], warnings: list[str], pack_id: str,
            evidence: str, name_only: list[str]) -> str:
    ok = [s for s in sources if s.get("ok")]
    total_bytes = sum(s["byte_size"] for s in ok)
    total_lines = sum(s["line_count"] for s in ok)

    out = [f"""# PIE Module Question Pack — {config['module']}

{config['label']}

## Pack metadata

- pack_id: `{pack_id}`
- module: `{config['module']}`
- generated_at: {generated_at}
- audience: {config['audience']}
- purpose: {config['purpose']}
- sources: {len(ok)} included, {len(sources) - len(ok)} missing
- size: {total_bytes / 1024.0:.1f} KB, {total_lines} lines, ~{max(1, int(total_bytes / 4)):,} tokens (estimated)
- reading_order: {config['reading_order']}

## How to use this pack

Every council member on this run receives the SAME corpus and pack_id; only the pasted prompt or delta differs. Review from these documents and the evidence summary only.

Rules:

1. Treat only statements labelled DOCUMENTED or VERIFIED as facts; INFERRED, PROPOSED, UNKNOWN and CONFLICT are unverified.
2. Do not assume repository, runtime or live-store access beyond this pack.
3. Cite file paths and the pack_id for every claim; name contradictions explicitly.
4. Prefer concrete, scoped recommendations over generic advice.
5. Never propose edits to canonical decisions or live stores without human approval.

## Council question

{(question or config.get('question') or '').strip()}
"""]
    if evidence:
        out += ["## Evidence summary\n", evidence, ""]
    if warnings:
        out.append("## Freshness and completeness warnings\n")
        out += [f"- {w}" for w in warnings] + [""]
    if config.get("absent"):
        out += ["## Cited but absent\n",
                "These are NOT included. Treat claims depending on them as UNK "
                "and name them explicitly.\n"]
        out += [f"- {item}" for item in config["absent"]] + [""]

    out.append("## Contents and reading order\n")
    n = 0
    for group in config["groups"]:
        group_sources = [s for s in sources if s.get("group") == group["title"]]
        if not group_sources:
            continue
        out.append(f"### {group['title']}\n")
        for src in group_sources:
            if not src.get("ok"):
                out.append(f"- `{src['path']}` — MISSING "
                           f"({src.get('error', 'unavailable')})")
                continue
            n += 1
            out.append(f"{n}. `{src['path']}` — "
                       f"{src['byte_size'] / 1024.0:.1f} KB, "
                       f"{src['line_count']} lines, {src['freshness']}")
        out.append("")

    out += ["## Source documents\n",
            "Each section below is reproduced verbatim from the repository "
            "snapshot identified in its header.\n"]
    for group in config["groups"]:
        group_sources = [s for s in sources
                        if s.get("group") == group["title"] and s.get("ok")]
        if not group_sources:
            continue
        out.append(f"## {group['title']}\n")
        for src in group_sources:
            out += [f"### `{src['path']}`\n",
                    f"- group: {group['title']}",
                    f"- bytes: {src['byte_size']}",
                    f"- lines: {src['line_count']} of {src['total_lines']}",
                    f"- modified: {src['mtime']} ({src['freshness']}, "
                    f"{src['age_hours']}h old)",
                    f"- sha256: `{src['sha256']}`", "",
                    f"<!-- BEGIN {src['path']} -->",
                    src["content"].rstrip("\n"),
                    f"<!-- END {src['path']} -->", ""]

    out += ["## Not included — ask by exact name\n",
            "Request any of these by exact name if a proposal depends on it. "
            "Nothing here is part of the corpus above.\n"]
    out += [f"- `{name}`" for name in name_only]
    out += ["", "---\n",
            f"End of `{pack_id}`. Generated read-only; no canonical document "
            "was modified."]
    return "\n".join(out) + "\n"


def build_module_pack(config: dict, question: str = "") -> dict:
    """Build one module-question pack from a validated config dict."""
    extra_roots = tuple(config.get("allow_roots") or ())
    specs = [{"path": rel, "group": group["title"]}
             for group in config["groups"] for rel in group["files"]]
    sources = [council_pack._read_spec(spec, extra_roots=extra_roots)
               for spec in specs]
    warnings = _warnings(sources)
    evidence = _evidence_summary(config)
    if config.get("evidence_summary_path") and not evidence:
        warnings.append("missing evidence summary: "
                        f"`{config['evidence_summary_path']}`")
    ok = [s for s in sources if s.get("ok")]
    total_bytes = sum(s["byte_size"] for s in ok)
    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    pack_id = _pack_id(config["module"], config["prefix"], sources)
    name_only = _name_only(config, {s["path"] for s in ok})
    return {
        "ok": True,
        "pack_id": pack_id,
        "module": config["module"],
        "generated_at": generated_at,
        "question": (question or config.get("question") or "").strip(),
        "stats": {"included": len(ok), "missing": len(sources) - len(ok),
                  "bytes": total_bytes, "lines": sum(s["line_count"] for s in ok),
                  "estimated_tokens": max(1, int(total_bytes / 4))},
        "sources": [{k: v for k, v in s.items() if k != "content"} for s in sources],
        "warnings": warnings, "name_only": name_only,
        "markdown": _render(config, question, generated_at, sources,
                            warnings, pack_id, evidence, name_only),
    }


def _template(member: str, title: str, pack_id: str, generated_at: str,
              synthesis: bool) -> str:
    name = "SYNTHESIS" if synthesis else f"{member}_OUTPUT"
    end = "CONSOLIDATION COMPLETE" if synthesis else f"TURN COMPLETE {member}"
    role = ("Consolidator: merge member outputs into accepted findings, open "
            "conflicts and a ranked action list." if synthesis else
            f"Member {member}: append one Turn/Pass section per response.")
    return (f"# {name} — {title}\n\n- shared_context_pack: `{pack_id}`\n"
            f"- member: {name}\n- generated_at: {generated_at}\n\n{role}\n"
            "Append Turn/Pass sections below the sentinel; keep the end marker "
            f"as the last line.\n\n{SENTINEL}\n\n"
            "<!-- Append below this line. -->\n\n" + end + "\n")


def prune_stale_contexts(ctx_dir: str | Path, keep_pack_id: str) -> list[str]:
    """Remove superseded <pack_id> pairs, keeping only the current pack.

    Generated packs are disposable: once sources change the old pack_id can
    never verify again, so retaining it is pure pileup (operator rule,
    2026-12-22). Frozen legacy run bundles use different names/locations
    and are never matched by this glob.
    """
    ctx_dir = Path(ctx_dir)
    if not ctx_dir.is_dir():
        return []
    keep = {f"{keep_pack_id}.md", f"{keep_pack_id}.MANIFEST.json"}
    removed = []
    # Current scheme PIE-CTX-*; legacy CONTEXT-PIE-CTX-* also pruned.
    candidates = sorted({p for pat in ("PIE-CTX-*", "CONTEXT-PIE-CTX-*")
                         for p in ctx_dir.glob(pat)})
    for p in candidates:
        if p.is_file() and p.name not in keep:
            p.unlink()
            removed.append(p.name)
    return removed


def init_run(run_dir: str | Path, members, title: str, pack_id: str) -> dict:
    """Create per-member output templates + SYNTHESIS + RUN_MANIFEST.json.

    Existing files are never overwritten once filled (sentinel removed).
    """
    run = Path(run_dir)
    if not run.is_absolute():
        run = WS / run
    run.mkdir(parents=True, exist_ok=True)
    if isinstance(members, str):
        members = members.split(",")
    members = [str(m).strip().upper() for m in members if str(m).strip()]
    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    # Canonical run structure (batch_authoring/RUN_STRUCTURE.md, 2026-12-22):
    # opinions in 20_opinions/, synthesis in 40_synthesis/ — one output file
    # per member per run, never a new file per turn.
    targets = [(m, run / "20_opinions" / f"{m}_OUTPUT.md", False)
               for m in members] + \
        [("SYNTHESIS", run / "40_synthesis" / "SYNTHESIS.md", True)]
    created, skipped = [], []
    for member, path, synthesis in targets:
        rel = path.relative_to(run).as_posix()
        tmpl = _template(member, title, pack_id, generated_at, synthesis)
        if path.exists():
            existing = path.read_text(encoding="utf-8", errors="replace") \
                if path.is_file() else ""
            # Filled = sentinel gone, OR sentinel retained but real content
            # pasted below it (Claude kept the sentinel + end marker in
            # H_OUTPUT — a naive sentinel check would overwrite the opinion).
            marker = "CONSOLIDATION COMPLETE" if synthesis \
                else f"TURN COMPLETE {member}"
            if SENTINEL not in existing or \
                    (marker in existing and len(existing) > len(tmpl) + 500):
                skipped.append(rel)
                continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(tmpl, encoding="utf-8")
        created.append(rel)
    manifest_path = run / "RUN_MANIFEST.json"
    manifest_path.write_text(json.dumps({
        "generated": True, "pack_id": pack_id, "title": title,
        "members": members,
        "artifacts": [p.relative_to(run).as_posix() for _, p, _ in targets],
        "generated_at": generated_at}, indent=2), encoding="utf-8")
    return {"ok": True, "run_dir": str(run), "created": created,
            "skipped": skipped, "manifest": str(manifest_path)}
