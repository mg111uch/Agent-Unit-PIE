"""Tests for the reusable module-question pack workflow (2026-12-22)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from agent_core.server import council_module_pack as mqp

ROOT = Path(__file__).resolve().parents[1]
CFG = (ROOT / "batch_authoring/module_questions/"
       "stock_analyser_strategy.json")


def _mutated(tmp_path: Path, **overrides) -> Path:
    cfg = json.loads(json.dumps(mqp.load_config(CFG)))
    cfg.update(overrides)
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    return path


def test_load_config_rejects_bad_prefix(tmp_path):
    with pytest.raises(ValueError, match="prefix"):
        mqp.load_config(_mutated(tmp_path, prefix="bad-prefix"))


def test_load_config_rejects_traversal(tmp_path):
    cfg = json.loads(json.dumps(mqp.load_config(CFG)))
    cfg["groups"][0]["files"][0] = "../outside.md"
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    with pytest.raises(ValueError, match="workspace-relative"):
        mqp.load_config(path)


def test_build_stock_config():
    pack = mqp.build_module_pack(mqp.load_config(CFG))
    assert pack["ok"] and pack["stats"]["included"] == 8
    assert pack["pack_id"].startswith("PIE-CTX-STKQ-")
    md = pack["markdown"]
    assert "Evidence summary" in md
    assert "Not included — ask by exact name" in md
    assert "<!-- BEGIN " in md and "<!-- END " in md
    included = {s["path"] for s in pack["sources"] if s.get("ok")}
    assert len(included) == 8
    assert not (included & set(pack["name_only"]))


def test_init_run_creates_and_never_overwrites_filled(tmp_path):
    run = tmp_path / "run"
    first = mqp.init_run(run, ["H"], "Stock question", "PIE-CTX-STKQ-ABCDEF1234")
    assert {"20_opinions/H_OUTPUT.md",
            "40_synthesis/SYNTHESIS.md"} <= set(first["created"])
    assert (run / "RUN_MANIFEST.json").exists()
    manifest = json.loads((run / "RUN_MANIFEST.json").read_text())
    assert manifest["pack_id"] == "PIE-CTX-STKQ-ABCDEF1234"
    assert manifest["members"] == ["H"]

    filled = "# H filled\n\nFindings.\n\nTURN COMPLETE H\n"
    (run / "20_opinions/H_OUTPUT.md").write_text(filled, encoding="utf-8")
    second = mqp.init_run(run, ["H"], "Stock question", "PIE-CTX-STKQ-ABCDEF1234")
    assert "20_opinions/H_OUTPUT.md" in second["skipped"]
    assert (run / "20_opinions/H_OUTPUT.md").read_text(encoding="utf-8") == filled

    # Sentinel retained + end marker + real content (Claude paste style) is
    # also filled and must never be overwritten by a regen.
    long_filled = ("# H_OUTPUT\n\n" + mqp.SENTINEL + "\n" + "x" * 1500 +
                   "\nTURN COMPLETE H\n")
    (run / "20_opinions/H_OUTPUT.md").write_text(long_filled, encoding="utf-8")
    third = mqp.init_run(run, ["H"], "Stock question", "PIE-CTX-STKQ-ABCDEF1234")
    assert "20_opinions/H_OUTPUT.md" in third["skipped"]
    assert (run / "20_opinions/H_OUTPUT.md").read_text(encoding="utf-8") == long_filled


def test_prune_stale_contexts_keeps_only_current_pack(tmp_path):
    keep = "PIE-CTX-STKQ-NEWNEWNEW1"
    for name in ("PIE-CTX-STKQ-OLDOLDOLD1.md",
                 "PIE-CTX-STKQ-OLDOLDOLD1.MANIFEST.json",
                 "CONTEXT-PIE-CTX-STKQ-LEGACYLEG1.md",
                 f"{keep}.md", f"{keep}.MANIFEST.json",
                 "QUESTION.md"):
        (tmp_path / name).write_text("x", encoding="utf-8")
    removed = mqp.prune_stale_contexts(tmp_path, keep)
    assert removed == ["CONTEXT-PIE-CTX-STKQ-LEGACYLEG1.md",
                       "PIE-CTX-STKQ-OLDOLDOLD1.MANIFEST.json",
                       "PIE-CTX-STKQ-OLDOLDOLD1.md"]
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        f"{keep}.MANIFEST.json", f"{keep}.md", "QUESTION.md"]
