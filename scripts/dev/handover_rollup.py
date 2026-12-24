#!/usr/bin/env python3
"""Roll up dated HANDOVER update blocks: keep the newest N in HANDOVER.md,
archive older blocks verbatim to HANDOVER_archive.md (append).

    conda run -n myenv python scripts/dev/handover_rollup.py [--dry-run] [--keep 2]

Blocks are paragraphs starting with "**Update YYYY-MM-DD". Dry-run (default
off) prints the plan without writing. This exists because HANDOVER grew
stacked dated updates that every fresh agent must re-read in full.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HANDOVER = ROOT / "HANDOVER.md"
ARCHIVE = ROOT / "HANDOVER_archive.md"
BLOCK_RE = re.compile(r"^\*\*Update (\d{4}-\d{2}-\d{2})", re.M)


def split_blocks(text: str):
    """Return (prefix, [(date, block_text)]) for dated update paragraphs."""
    starts = [(m.start(), m.group(1)) for m in BLOCK_RE.finditer(text)]
    if not starts:
        return text, []
    prefix = text[:starts[0][0]]
    blocks = []
    for i, (pos, date) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(text)
        blocks.append((date, text[pos:end].rstrip() + "\n\n"))
    return prefix, blocks


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--keep", type=int, default=2)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--handover", default=str(HANDOVER))
    ap.add_argument("--archive", default=str(ARCHIVE))
    a = ap.parse_args(argv)
    handover = Path(a.handover)
    archive = Path(a.archive)
    text = handover.read_text(encoding="utf-8")
    prefix, blocks = split_blocks(text)
    if len(blocks) <= a.keep:
        print(f"nothing to roll up: {len(blocks)} update block(s) <= keep={a.keep}")
        return 0
    move, keep = blocks[:-a.keep] if a.keep else blocks, blocks[-a.keep:] if a.keep else []
    print(f"rollup plan: keep {len(keep)} newest {[d for d, _ in keep]}; "
          f"archive {len(move)} older {[d for d, _ in move]}")
    if a.dry_run:
        print("(dry-run: no writes)")
        return 0
    header = "" if archive.exists() else "# HANDOVER archive (rolled-up dated updates)\n\n"
    with archive.open("a", encoding="utf-8") as fh:
        if header:
            fh.write(header)
        for _date, block in move:
            fh.write(block)
    handover.write_text(prefix + "".join(b for _d, b in keep), encoding="utf-8")
    print(f"archived {len(move)} block(s) -> {archive}; HANDOVER now keeps {len(keep)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
