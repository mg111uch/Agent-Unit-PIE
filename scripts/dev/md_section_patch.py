#!/usr/bin/env python3
"""Targeted idempotent Markdown section patch + front-matter status update.

    python scripts/dev/md_section_patch.py --file F --heading "## X" \
        (--body-file F2 | --body-text T) --mode append|replace \
        [--status-key AC-X --status-value V] [--dry-run]

- `replace`: rewrite the named section body (or add the section at EOF).
- `append`: insert the body at the end of the named section (or add the
  section at EOF); re-running with the same body is a no-op.
- `--status-key/--status-value`: set/replace a front-matter field.
- `--dry-run`: print a unified diff without writing the file.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
from pathlib import Path


def _heading_level(line: str) -> int:
    m = re.match(r"^(#{1,6})\s+", line)
    return len(m.group(1)) if m else 0


def _norm_heading(heading: str) -> str:
    return heading.strip()


def _find_section(lines: list[str], heading: str) -> tuple[int, int]:
    """Return (heading_index, section_end_exclusive) or (-1, -1)."""
    target = _norm_heading(heading)
    idx = -1
    for i, line in enumerate(lines):
        if line.strip() == target:
            idx = i
            break
    if idx < 0:
        return -1, -1
    level = _heading_level(lines[idx])
    end = len(lines)
    for j in range(idx + 1, len(lines)):
        lvl = _heading_level(lines[j])
        if lvl and lvl <= level:
            end = j
            break
    return idx, end


def patch_section(text: str, heading: str, body: str, mode: str) -> str:
    target = _norm_heading(heading)
    if not target.startswith("#"):
        target = "## " + target
    body_clean = body.strip("\n")
    lines = text.splitlines()
    idx, end = _find_section(lines, target)
    if idx < 0:
        if lines and lines[-1].strip():
            lines.append("")
        lines.extend([target, "", *body_clean.splitlines()])
        out = "\n".join(lines).rstrip("\n") + "\n"
        return out
    if mode == "replace":
        new_section = [target, ""]
        if body_clean:
            new_section.extend(body_clean.splitlines())
        new_section.append("")
        rest = lines[end:]
        head = lines[:idx]
        merged = head + new_section
        if rest:
            merged.extend(rest)
        return "\n".join(merged).rstrip("\n") + "\n"
    # append mode
    if body_clean and body_clean in "\n".join(lines[idx + 1:end]):
        return text if text.endswith("\n") else text + "\n"
    has_content = any(ln.strip() for ln in lines[idx + 1:end])
    insert_at = end
    # trim trailing blank lines inside section; preserve one separator
    while insert_at > idx + 1 and not lines[insert_at - 1].strip():
        insert_at -= 1
    addition = ([""] if has_content else []) + (
        body_clean.splitlines() if body_clean else [])
    if insert_at < len(lines):
        addition.append("")
    new_lines = lines[:insert_at] + addition + lines[insert_at:]
    return "\n".join(new_lines).rstrip("\n") + "\n"


def patch_front_matter(text: str, key: str, value: str) -> str:
    key = key.strip()
    value = str(value).strip()
    if not text.startswith("---"):
        return f"---\n{key}: {value}\n---\n\n{text}"
    end = text.find("\n---", 3)
    if end < 0:
        return f"---\n{key}: {value}\n---\n\n{text}"
    block = text[3:end].strip("\n").splitlines()
    replaced = False
    for i, line in enumerate(block):
        if re.match(rf"^\s*{re.escape(key)}\s*:", line):
            block[i] = f"{key}: {value}"
            replaced = True
            break
    if not replaced:
        block.append(f"{key}: {value}")
    return "---\n" + "\n".join(block) + text[end:]


def apply_patch(path: Path, heading: str, body: str, mode: str,
                status_key: str | None = None,
                status_value: str | None = None,
                dry_run: bool = False) -> dict:
    path = Path(path)
    if not path.is_file():
        return {"ok": False, "error": f"file missing: {path}"}
    if bool(status_key) != bool(status_value):
        return {"ok": False,
                "error": "--status-key and --status-value must be given together"}
    old = path.read_text(encoding="utf-8")
    new = patch_section(old, heading, body, mode)
    if status_key:
        new = patch_front_matter(new, status_key, status_value or "")
    changed = new != old
    diff = ""
    if dry_run:
        diff = "".join(difflib.unified_diff(
            old.splitlines(keepends=True), new.splitlines(keepends=True),
            fromfile=str(path), tofile=str(path)))
    elif changed:
        path.write_text(new, encoding="utf-8")
    return {"ok": True, "file": str(path), "heading": heading,
            "mode": mode, "changed": changed, "dry_run": dry_run,
            "status_key": status_key, "status_value": status_value,
            "diff": diff}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", required=True)
    ap.add_argument("--heading", required=True)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--body-file")
    src.add_argument("--body-text", default=None)
    ap.add_argument("--mode", choices=("append", "replace"), required=True)
    ap.add_argument("--status-key")
    ap.add_argument("--status-value")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    body = (Path(a.body_file).read_text(encoding="utf-8")
            if a.body_file else (a.body_text or ""))
    result = apply_patch(Path(a.file), a.heading, body, a.mode,
                         status_key=a.status_key,
                         status_value=a.status_value,
                         dry_run=a.dry_run)
    if result["ok"] and a.dry_run:
        if result["diff"]:
            print(result["diff"], end="")
        else:
            print(json.dumps({"ok": True, "changed": False, "dry_run": True}))
    else:
        print(json.dumps({k: v for k, v in result.items() if k != "diff"},
                         indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
