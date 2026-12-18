"""council_turn_init: blank paste-targets are idempotent, filled files kept."""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _mod():
    spec = importlib.util.spec_from_file_location(
        "council_turn_init",
        ROOT / "scripts/dev/council_turn_init.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_blanks_created_then_filled_preserved(tmp_path):
    mod = _mod()
    run_dir = tmp_path / "batchX"
    run_dir.mkdir()
    (run_dir / "X_TURN.md").write_text(
        "# X turn\n\nPass 1 (blind) do the thing.\n\n## Pass 2\nreveal\n")
    created, skipped = mod.create_blanks(run_dir)
    assert "X_VERIFY.md" in created and "CLAUDE_OUTPUT.md" in created
    assert mod.is_blank(run_dir / "X_VERIFY.md")
    # Fill one blank like a pasted council reply; rerun must preserve it.
    target = run_dir / "X_VERIFY.md"
    target.write_text("# X verify\n\nfindings…\nTURN COMPLETE X-VERIFY\n")
    created2, skipped2 = mod.create_blanks(run_dir)
    assert "X_VERIFY.md" in skipped2
    assert "TURN COMPLETE X-VERIFY" in target.read_text()
    assert not mod.is_blank(target)
    # Pass-1 prompt lives in X_TURN.md (pasted in chat) — no separate file.
    assert mod.pass1_prompt(run_dir) == run_dir / "X_TURN.md"
    assert not (run_dir / "X_PASS1_PROMPT.md").exists()


def test_x_evidence_bundle_is_evidence_only():
    mod = _mod()
    fake = [
        {"path": "pack.md", "ok": True, "sha256": "abc123",
         "line_count": 3, "content": "# Pack\ncorpus here\n"},
        {"path": "G_ARCH_REVIEW.md", "ok": True, "sha256": "def456",
         "line_count": 2, "content": "# G review\nAC-G01 evidence\n"},
        {"path": "G001_IMPL_REPORT.md", "ok": True, "sha256": "ghi789",
         "line_count": 2, "content": "# impl\ntests pass\n"},
        {"path": "gone.md", "ok": False, "error": "missing gone.md"},
    ]
    md = mod._render_evidence(fake)
    assert "AC-G01 evidence" in md and "tests pass" in md and "corpus here" in md
    assert "## Instructions" not in md  # prompt stays in the chat textbox
    assert "## MISSING: `gone.md`" in md


def test_blank_boilerplate_marker_tail_wording(tmp_path):
    mod = _mod()
    run_dir = tmp_path / "batchY"
    mod.create_blanks(run_dir)
    body = (run_dir / "X_VERIFY.md").read_text()
    assert "marker tail" in body and "Remove nothing" not in body


def test_check_traceability_missing_ids(tmp_path):
    mod = _mod()
    run_dir = tmp_path / "batchZ"
    run_dir.mkdir()
    (run_dir / "G_ARCH_REVIEW.md").write_text("# G\nAC-G01 and AC-G03 items\n")
    (run_dir / "X_REVIEW.md").write_text("# X\nAC-X07 confirmed\n")
    out = run_dir / "DEEPSEEK_OUTPUT.md"
    out.write_text("# D\n| AC-G01 | x | D_001 |\nAC-G03 PARKED\n")
    res = mod.check_traceability(run_dir)
    assert not res["ok"] and res["missing"] == ["AC-X07"]
    out.write_text("# D\nAC-G01 AC-G03 AC-X07 all homed\n")
    assert mod.check_traceability(run_dir)["ok"]


def test_main_no_bundle(tmp_path, capsys):
    mod = _mod()
    rc = mod.main(["--cycle", "batchT", "--runs-root", str(tmp_path),
                   "--no-bundle"])
    assert rc == 0
    assert (tmp_path / "batchT" / "X_REVIEW.md").exists()
    assert (tmp_path / "batchT" / "CONSOLIDATED_REVIEW.md").exists()
    card = (tmp_path / "batchT" / "TOOL_CARD.md").read_text()
    assert "MCP-exposed tools" in card and "packet_probe.py" in card
