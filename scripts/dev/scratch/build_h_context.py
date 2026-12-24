"""DEPRECATED shim (2026-12-22) — superseded by the module-question workflow.

The canonical path is `context_pack_sm.py module-question` driven by
`batch_authoring/module_questions/stock_analyser_strategy.json`
(runbook: `MODULE_QUESTIONS.md`). This shim only rebuilds the shared context
into the canonical stock run dir; it carries no SUMMARY/DOCS/CODE lists of its
own. Do not add sources here — edit the JSON config instead.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "codebase"), str(ROOT / "codebase/modules")]

from agent_core.server import council_module_pack  # noqa: E402

CONFIG = ("batch_authoring/module_questions/"
          "stock_analyser_strategy.json")
RUN_DIR = ("batch_authoring/runs/"
           "stock_strategy_2026-12-22")


def main() -> None:
    config = council_module_pack.load_config(ROOT / CONFIG)
    pack = council_module_pack.build_module_pack(config)
    run = ROOT / RUN_DIR
    run.mkdir(parents=True, exist_ok=True)
    ctx = run / f"{pack['pack_id']}.md"
    ctx.write_text(pack["markdown"], encoding="utf-8")
    man = run / f"{pack['pack_id']}.MANIFEST.json"
    man.write_text(json.dumps({
        "pack_id": pack["pack_id"], "module": pack["module"],
        "config": str(ROOT / CONFIG), "out": str(ctx),
        "stats": pack["stats"], "sources": pack["sources"],
        "warnings": pack["warnings"],
        "name_only_count": len(pack["name_only"]),
        "generated_at": pack["generated_at"],
    }, indent=2), encoding="utf-8")
    print(f"context:  {ctx.relative_to(ROOT)}")
    print(f"manifest: {man.relative_to(ROOT)}")
    print(f"pack_id:  {pack['pack_id']}")
    print(f"stats:    {pack['stats']}")


if __name__ == "__main__":
    main()
