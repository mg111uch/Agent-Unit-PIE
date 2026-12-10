#!/usr/bin/env python3
"""Regenerate `04_iteration_log.md` from the canonical kernel topic.

The markdown file is a derived view (like `data/topics/*/graph.json`); the
authoritative records are `project_history` nodes of kind `iteration_log` /
`iteration_seed` plus their `dev_change` timeline events.

    conda run -n myenv python scripts/dev/render_iteration_log.py --write
    conda run -n myenv python scripts/dev/render_iteration_log.py --last 3 --write

`--last N` rewrites only the final N iteration sections from the kernel and
preserves every earlier line of the file verbatim (header, seeds and old
iterations). Use it when the tail is stale but older history must not churn.
"""
from __future__ import annotations

import argparse
import sys

import kernel_history as kh


def _split_sections(text: str):
    """Return (prefix before first iteration, [(number, block lines), ...])."""
    lines = text.splitlines()
    i = next((k for k, ln in enumerate(lines)
              if kh.HEADING.match(ln.strip())), len(lines))
    prefix, rest = lines[:i], lines[i:]
    sections = []
    j = 0
    while j < len(rest):
        m = kh.HEADING.match(rest[j].strip())
        if not m:
            j += 1
            continue
        k = j + 1
        while k < len(rest) and not kh.HEADING.match(rest[k].strip()):
            k += 1
        sections.append((int(m.group(1)), rest[j:k]))
        j = k
    return prefix, sections


def render(write: bool = False, last: int | None = None) -> str:
    rows = kh.nodes_from_kernel({"iteration_log", "iteration_seed"})
    iterations = [r for r in rows if r["metadata"].get("kind") == "iteration_log"]
    seeds = [r for r in rows if r["metadata"].get("kind") == "iteration_seed"]
    if last is None:
        text = kh.render_iteration_log(iterations, seeds)
    else:
        numbers = sorted(int(n["metadata"].get("iteration", 0)) for n in iterations)
        if not numbers:
            raise ValueError("no iteration_log nodes found in kernel")
        target = numbers[-last:]
        cutoff = target[0]
        by_num = {int(n["metadata"].get("iteration", 0)): n for n in iterations}
        old = kh.LOG.read_text(encoding="utf-8") if kh.LOG.is_file() else ""
        prefix, sections = _split_sections(old)
        kept = []
        for num, block in sections:
            if num < cutoff:
                kept.extend(block)
        fresh = kh.render_iteration_sections([by_num[n] for n in target])
        text = "\n".join(prefix + kept + fresh).rstrip() + "\n"
    if write:
        kh.LOG.write_text(text, encoding="utf-8")
    return text


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true",
                    help="exit 1 if the on-disk view differs")
    ap.add_argument("--last", type=int, metavar="N",
                    help="rewrite only the last N iteration sections; "
                         "earlier file content is preserved verbatim")
    a = ap.parse_args(argv)
    if a.last is not None and a.last < 1:
        ap.error("--last must be >= 1")
    text = render(write=a.write, last=a.last)
    scope = f" --last {a.last}" if a.last is not None else ""
    shown = kh.LOG.relative_to(kh.ROOT)
    if a.check and kh.LOG.read_text(encoding="utf-8") != text:
        print(f"stale: {shown} — rerun with --write{scope}")
        return 1
    if not a.write:
        print(f"would write {len(text)} bytes from {len(text.splitlines())} lines "
              f"({shown}); no file written")
    else:
        print(f"wrote {shown} from kernel{scope}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
