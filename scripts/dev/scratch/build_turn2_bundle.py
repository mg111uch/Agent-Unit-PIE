"""Build the H turn-2 delivery bundles for the stock run.

Default (no flag): BUNDLE-H-TURN2.md — full single-file turn (prompt +
QUESTION2 + context pack + extras), for an agent that takes one attachment.

--delta: BUNDLE-H-TURN2-DELTA.md — attachment-only bundle for the SAME chat
that already has COMMON_INSTRUCTION, the turn-1 context pack and H_OUTPUT.md:
the 3 files H asked for, the 4 files changed since turn 1, and the S1 source
note. QUESTION2 is pasted in the chat by hand.

Each file is a `## Source:` section (context_pack_sm verify-compatible
headings). Re-run after CONTEXT regeneration; pack_id is read from
RUN_MANIFEST.json.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "batch_authoring/runs/stock_strategy_2026-12-22"
OUT = RUN / "10_views/BUNDLE-H-TURN2.md"
OUT_DELTA = RUN / "10_views/BUNDLE-H-TURN2-DELTA.md"

REQUESTED = [
    "scripts/dev/fetch_daily_deals.py",
    "codebase/agent_core/server/paper_routes.py",
    "codebase/modules/stock_analyser/research/pattern_timeline.py",
]
CHANGED_SINCE_TURN1 = [
    "codebase/modules/stock_analyser/research/manual_screen.py",
    "codebase/modules/stock_analyser/research/manual_journal.py",
    "codebase/modules/stock_analyser/research/event_prep.py",
    "system_devpt_reports/stock_analyser/MANUAL_STRATEGY.md",
]
S1_NOTE = ("batch_authoring/runs/stock_strategy_2026-12-22/"
           "00_context/S1_insider_source_check.md")


def source(rel: str) -> str:
    path = ROOT / rel
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    return (f"\n## Source: `{rel}` (sha256:{sha[:12]}, "
            f"{raw.count(bytes([10]))} lines)\n\n"
            f"<!-- BEGIN {rel} -->\n{raw.decode('utf-8', 'replace')}"
            f"\n<!-- END {rel} -->\n")


def main() -> None:
    if "--delta" in sys.argv:
        parts = ["# H turn 2 delta attachments — stock strategy\n\n"
                 "COMMON_INSTRUCTION, the turn-1 context pack and H_OUTPUT.md are "
                 "already in this chat. QUESTION2.md is pasted in the chat input.\n"]
        for rel in REQUESTED + CHANGED_SINCE_TURN1 + [S1_NOTE]:
            parts.append(source(rel))
        OUT_DELTA.parent.mkdir(parents=True, exist_ok=True)
        OUT_DELTA.write_text("".join(parts), encoding="utf-8")
        print(f"wrote {OUT_DELTA} ({OUT_DELTA.stat().st_size} bytes)")
        return
    pack_id = json.loads((RUN / "RUN_MANIFEST.json").read_text())["pack_id"]
    common = (ROOT / "batch_authoring/COMMON_INSTRUCTION.md")
    body = "\n".join(common.read_text().splitlines()[8:53])
    question = (RUN / "00_context/QUESTION2.md").read_text()
    parts = [f"# H turn 2 — stock strategy (bundle for {pack_id})\n\n"
             f"<!-- BEGIN PROMPT -->\n{body}\n\n{question}\n<!-- END PROMPT -->\n"]
    for rel in (f"batch_authoring/runs/stock_strategy_2026-12-22/00_context/{pack_id}.md",
                "batch_authoring/runs/stock_strategy_2026-12-22/00_context/S1_insider_source_check.md",
                "batch_authoring/runs/stock_strategy_2026-12-22/20_opinions/H_OUTPUT.md",
                "scripts/dev/fetch_daily_deals.py",
                "codebase/agent_core/server/paper_routes.py",
                "codebase/modules/stock_analyser/research/pattern_timeline.py"):
        parts.append(source(rel))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(parts), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes) pack={pack_id}")


if __name__ == "__main__":
    main()
