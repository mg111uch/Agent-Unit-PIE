"""Tests for council close/kickoff tooling, IMP append, and CLI wrappers."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_kickoff_gate_missing_then_pass(tmp_path):
    mod = _load("turn_init_kg", "scripts/dev/council_turn_init.py")
    run = tmp_path / "batch12"
    run.mkdir()
    res = mod.kickoff_gate(run)
    assert res["ok"] is False
    assert res["missing"] == ["OPEN_ACTIONS.md", "IMP_INDEX.md", "TOOL_CARD.md"]
    # empty ack does not satisfy; non-empty Operator ack/Waiver does.
    (run / "OPEN_ACTIONS.md").write_text("# Open actions\nOperator ack:\n")
    (run / "IMP_INDEX.md").write_text(
        "| ID | Status |\n|---|---|\n| IMP-D01 | applied |\n")
    (run / "TOOL_CARD.md").write_text("# Tool card\n")
    assert mod.kickoff_gate(run)["ok"] is False
    (run / "OPEN_ACTIONS.md").write_text(
        "# Open actions\nOperator ack: approved Batch 12 start\n")
    res = mod.kickoff_gate(run)
    assert res["ok"] is True and res["missing"] == []
    (run / "OPEN_ACTIONS.md").write_text(
        "# Open actions\nWaiver: operator waived P2 items\n")
    assert mod.kickoff_gate(run)["ok"] is True
    # CLI exit codes
    assert mod.main(["--kickoff-gate", "--cycle", "batch12",
                     "--runs-root", str(tmp_path)]) == 0
    (run / "TOOL_CARD.md").unlink()
    assert mod.main(["--kickoff-gate", "--cycle", "batch12",
                     "--runs-root", str(tmp_path)]) == 1


def test_append_imp_status_creates_section_and_appends(tmp_path):
    mod = _load("turn_init_imp", "scripts/dev/council_turn_init.py")
    p = tmp_path / "IMP_D_R1.md"
    p.write_text("# IMP round 1\n\nFinding body.\n")
    r1 = mod.append_imp_status(p, ["- IMP-X — applied", "- IMP-Y — open"])
    assert r1["ok"] and r1["section_created"]
    body = p.read_text()
    assert body.startswith("# IMP round 1\n\nFinding body.\n")
    assert "## Status\n- IMP-X — applied\n- IMP-Y — open\n" in body
    r2 = mod.append_imp_status(p, ["- IMP-Z — applied (verified)"])
    assert r2["ok"] and not r2["section_created"]
    body2 = p.read_text()
    assert body2.startswith(body)  # existing content preserved byte-for-byte
    assert body2.count("## Status") == 1
    assert "- IMP-Z — applied (verified)" in body2
    # CLI repeatable --imp-line
    assert mod.main(["--imp-append", str(p), "--imp-line", "- IMP-W — open"]) == 0
    assert "- IMP-W — open" in p.read_text()


def test_run_manifest_written_by_main(tmp_path, capsys):
    mod = _load("turn_init_manifest", "scripts/dev/council_turn_init.py")
    rc = mod.main(["--cycle", "batchM", "--runs-root", str(tmp_path),
                   "--no-bundle"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["run_manifest"]["out"].endswith("RUN_MANIFEST.md")
    text = (tmp_path / "batchM" / "RUN_MANIFEST.md").read_text()
    for name in list(mod.BLANKS) + [
            "TOOL_CARD.md", "X_INPUT_PASS1.md", "X_INPUT_PASS2.md",
            "X_INPUT_PASS2B.md", "C_INPUT_PASS1.md", "C_INPUT_PASS2.md",
            "D_INPUT_PASS.md"]:
        assert name in text
    assert "is_filled" in text and "packet_probe.py" in text
    assert "H88_CANONICAL.md" in text
    assert "--manifest-out" in text and "--manifest-check" in text
    assert "Status front-matter skeleton" in text


def _clean_run(tmp_path: Path):
    run = tmp_path / "batchClean"
    run.mkdir()
    (run / "DEEPSEEK_OUTPUT.md").write_text(
        "# D output\n\nTraceability: AC-G01 and AC-X08 homed.\n\n"
        "TURN COMPLETE D-AUTHOR\n", encoding="utf-8")
    syn = run / "C_SYNTHESIS.md"
    syn.write_text(
        "---\nAC-X08: MET\n---\n# C synthesis\n\n"
        "TURN COMPLETE C-SYNTH\n", encoding="utf-8")
    return run, syn


def test_close_check_clean_pass_and_missing_expectation_fail(tmp_path):
    mod = _load("close_check", "scripts/dev/council_close_check.py")
    run, syn = _clean_run(tmp_path)
    report = mod.run_checks(run, syn, expects=["AC-X08=MET"])
    assert report["ok"] is True, report
    assert report["probes_ok"] is True
    assert report["expectations"][0]["ok"] is True
    bad = mod.run_checks(run, syn, expects=["AC-X08=NOT MET"])
    assert bad["ok"] is False
    assert bad["expectations"][0]["ok"] is False
    # CLI exit 1 on failed expectation, 0 on clean.
    assert mod.main(["--run-dir", str(run), "--synthesis", str(syn),
                     "--expect", "AC-X08=MET"]) == 0
    assert mod.main(["--run-dir", str(run), "--synthesis", str(syn),
                     "--expect", "AC-X08=NOT MET"]) == 1


def test_close_check_combined_and_manifest_diff(tmp_path):
    mod = _load("close_check2", "scripts/dev/council_close_check.py")
    turn = _load("turn_init_manifest_diff", "scripts/dev/council_turn_init.py")
    run, syn = _clean_run(tmp_path)
    combined = tmp_path / "combined.md"
    combined.write_text("# Combined\n\n## Open human actions\n\n- item\n")
    assert mod.run_checks(run, syn, combined=combined)["ok"] is True
    combined.write_text("# Combined\n\n## Other\n")
    assert mod.run_checks(run, syn, combined=combined)["ok"] is False
    # manifest: added file allowed by substring; changed file fails
    snap = tmp_path / "snap.json"
    snap.write_text(json.dumps(
        {"paths": [str(run)], "files": turn.snapshot_manifest([run])}))
    (run / "NEW_NOTE.md").write_text("# note\nclean text\n")
    ok_report = mod.run_checks(
        run, syn, manifest=snap, manifest_paths=[run],
        allow_added=["NEW_NOTE.md"])
    assert ok_report["manifest"]["ok"] is True
    assert any(p.endswith("NEW_NOTE.md")
               for p in ok_report["manifest"]["added_allowed"])
    fail_report = mod.run_checks(run, syn, manifest=snap, manifest_paths=[run])
    assert fail_report["manifest"]["ok"] is False


@pytest.mark.live_read  # sm_overview reads live kernel.db read-only
def test_sm_overview_cli_real_db(capsys):
    mod = _load("sm_overview_cli", "scripts/dev/sm_overview.py")
    rc = mod.main(["--prefixes", "council_cycle", "--db-path",
                   str(ROOT / "data/kernel.db")])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert "states" in data and data["total"] >= 1
    assert any(s["key"] == "council_cycle:batch11" for s in data["states"])


def test_tree_hash_cli_tmp_dir_deterministic(tmp_path, capsys):
    mod = _load("tree_hash_cli", "scripts/dev/tree_hash.py")
    (tmp_path / "a.py").write_text("print(1)\n")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "b.py").write_text("print(2)\n")
    assert mod.main(["--path", str(tmp_path), "--glob", "*.py"]) == 0
    first = json.loads(capsys.readouterr().out)
    assert first["files"] == 2 and len(first["sha256"]) == 64
    assert mod.main(["--path", str(tmp_path), "--glob", "*.py"]) == 0
    second = json.loads(capsys.readouterr().out)
    assert first["sha256"] == second["sha256"]
    (tmp_path / "a.py").write_text("print(3)\n")
    assert mod.main(["--path", str(tmp_path), "--glob", "*.py"]) == 0
    third = json.loads(capsys.readouterr().out)
    assert third["sha256"] != first["sha256"]
