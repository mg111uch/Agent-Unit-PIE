"""One-shot ref sweep after moving the batch-authoring kit to the project root.

Replaces the old location string with `batch_authoring` in the explicit
allowlist below (kit-level docs + the code/data files that resolve it), then
scans codebase/frontend + codebase/agent_core for remaining hits.

The old path is assembled from parts so this tool itself does not match the
post-move audit grep. Historical run artifacts (runs/batch11, runs/batch12)
and other report text are deliberately NOT touched.

    conda run -n myenv python scripts/dev/scratch/move_batch_authoring_refs.py
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OLD = "system_devpt_reports/sim_twn/" + "batch_authoring"
NEW = "batch_authoring"

ALLOWLIST = [
    # inside the moved kit (root/kit level only)
    "batch_authoring/README.md",
    "batch_authoring/INPUT_FILES.md",
    "batch_authoring/MODULE_QUESTIONS.md",
    "batch_authoring/QUESTION_TEMPLATE.md",
    "batch_authoring/COMMON_INSTRUCTION.md",
    "batch_authoring/CLAUDE_PROMPT.md",
    "batch_authoring/CHATGPT_PROMPT.md",
    "batch_authoring/H88_CANONICAL.md",
    "batch_authoring/module_questions/*",
    # outside
    "scripts/dev/council_turn_init.py",
    "scripts/dev/context_pack_sm.py",
    "scripts/dev/data_inventory.py",
    "scripts/dev/probe_stamp.py",
    "scripts/dev/council_close_check.py",
    "scripts/dev/scratch/build_h_context.py",
    "scripts/dev/scratch/build_gemini_opt_context.py",
    "codebase/agent_core/server/council_routes.py",
    "codebase/agent_core/server/council_manifest.py",
    "codebase/agent_core/server/council_module_pack.py",
    "codebase/agent_core/tools/harness_tools5.py",
    "codebase/agent_core/tools/__init__.py",
    "tests/test_batch_authoring_workflow.py",
    "tests/test_context_pack_workflow.py",
    "tests/test_council_module_pack.py",
    "data/workflows/batch_authoring.json",
    "data/workflows/batch_authoring.md",
    "data/workflows/council_cycle.md",
    "HANDOVER.md",
    "AGENTS.md",
    "system_devpt_reports/stock_analyser/H_context.md",
]
SCAN_TREES = ["codebase/frontend", "codebase/agent_core"]
SCAN_EXTS = {".py", ".js", ".ts", ".json", ".md", ".html", ".css"}


def targets() -> list[Path]:
    out: list[Path] = []
    for rel in ALLOWLIST:
        out.extend(sorted(ROOT.glob(rel)) if "*" in rel else [ROOT / rel])
    return out


def main() -> int:
    old_b, new_b = OLD.encode(), NEW.encode()
    total = 0
    resolved: set[Path] = set()
    for path in targets():
        rel = path.relative_to(ROOT)
        if not path.is_file():
            print(f"SKIP missing {rel}")
            continue
        resolved.add(path.resolve())
        raw = path.read_bytes()
        n = raw.count(old_b)
        total += n
        if n:
            path.write_bytes(raw.replace(old_b, new_b))
        print(f"{n:3d}  {rel}")
    print(f"total replacements: {total}")

    print("\nremaining hits in scan trees (outside allowlist):")
    extra = 0
    for tree in SCAN_TREES:
        for path in sorted((ROOT / tree).rglob("*")):
            if not path.is_file() or path.suffix not in SCAN_EXTS:
                continue
            if path.resolve() in resolved:
                continue
            try:
                n = path.read_bytes().count(old_b)
            except OSError:
                continue
            if n:
                extra += n
                print(f"{n:3d}  {path.relative_to(ROOT)}")
    if not extra:
        print("none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
