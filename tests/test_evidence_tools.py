"""Tests for Batch 11 optimization evidence tooling (NOV-IMPL)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sha16(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def test_council_turn_init_emit_prompt_and_scope(tmp_path, capsys):
    mod = _load("turn_nov", "scripts/dev/council_turn_init.py")
    rc = mod.main(["--cycle", "batchE", "--runs-root", str(tmp_path),
                   "--no-bundle", "--emit-prompt", "author"])
    assert rc == 0
    prompt = tmp_path / "batchE" / "DELEGATE_PROMPT_author.md"
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] and out["stage"] == "author"
    text = prompt.read_text()
    assert "batchE" in text and "No git commands" in text
    assert "packet_probe.py" in text and "UNK-not-observed" in text
    assert "--scope-start" in text
    assert mod.main(["--cycle", "batchE", "--runs-root", str(tmp_path),
                     "--emit-prompt", "bogus"]) == 1

    scope_dir = tmp_path / "scope"
    scope_dir.mkdir()
    a = scope_dir / "a.md"
    b = scope_dir / "b.md"
    a.write_text("one\n")
    b.write_text("two\n")
    snap = tmp_path / "snap.json"
    paths = f"{scope_dir},{b}"
    assert mod.main(["--scope-start", str(snap),
                     "--scope-paths", paths]) == 0
    capsys.readouterr()
    assert mod.main(["--scope-check", str(snap),
                     "--scope-paths", paths]) == 0
    capsys.readouterr()
    a.write_text("changed\n")
    assert mod.main(["--scope-check", str(snap),
                     "--scope-paths", paths]) == 1
    changed = json.loads(capsys.readouterr().out)
    assert changed["changed"] and str(a) in changed["changed"][0]
    assert mod.scope_start(snap, [scope_dir, b])["ok"]
    (scope_dir / "c.md").write_text("three\n")
    assert mod.main(["--scope-check", str(snap),
                     "--scope-paths", paths]) == 1
    denied = json.loads(capsys.readouterr().out)
    assert any(p.endswith("c.md") for p in denied["out_of_scope_added"])
    assert mod.main(["--scope-check", str(snap), "--scope-paths", paths,
                     "--allow-added", "c.md"]) == 0
    allowed = json.loads(capsys.readouterr().out)
    assert allowed["allowed_added"] and allowed["ok"]


def test_evidence_run_bundle_and_rc(tmp_path, capsys):
    mod = _load("ev_run", "scripts/dev/evidence_run.py")
    inp = tmp_path / "in.txt"
    inp.write_text("input\n")
    out_file = tmp_path / "out.txt"
    runner = tmp_path / "runner.py"
    runner.write_text("print('runner')\n")
    code = ("import pathlib,sys; "
            "pathlib.Path(sys.argv[1]).write_text('out'); print('done')")
    rc = mod.main([
        "--out-dir", str(tmp_path / "ev"), "--label", "run1",
        "--script", str(runner), "--input", str(inp),
        "--output", str(out_file), "--",
        sys.executable, "-c", code, str(out_file)])
    assert rc == 0
    rec = json.loads(capsys.readouterr().out)
    stored = json.loads((tmp_path / "ev" / "run1.json").read_text())
    assert stored["label"] == "run1" and stored["rc"] == 0
    assert "done" in stored["stdout_tail"] and stored["stdout_sha16"]
    assert stored["inputs"][str(inp)] == _sha16(inp)
    assert stored["outputs"][str(out_file)] == _sha16(out_file)
    assert stored["runner_copy"]["path"].endswith("runner.py")
    assert stored["runner_copy"]["sha16"] == _sha16(runner)
    assert rec["label"] == "run1"
    # child rc propagates
    fail_code = "import sys; sys.exit(3)"
    rc2 = mod.main([
        "--out-dir", str(tmp_path / "ev"), "--label", "run2", "--",
        sys.executable, "-c", fail_code])
    assert rc2 == 3
    rec2 = json.loads(capsys.readouterr().out)
    assert rec2["rc"] == 3
    # missing input is infra error rc 1
    rc3 = mod.main([
        "--out-dir", str(tmp_path / "ev"), "--label", "run3",
        "--input", str(tmp_path / "missing.txt"), "--",
        sys.executable, "-c", "pass"])
    assert rc3 == 1
    assert json.loads(capsys.readouterr().out)["ok"] is False


def _clean_run(tmp_path: Path):
    run = tmp_path / "batchStamp"
    run.mkdir()
    (run / "DEEPSEEK_OUTPUT.md").write_text(
        "# D output\n\nTraceability: AC-G01 and AC-X08 homed.\n\n"
        "TURN COMPLETE D-AUTHOR\n", encoding="utf-8")
    syn = run / "C_SYNTHESIS.md"
    syn.write_text("---\nAC-X08: MET\n---\n# C synthesis\n\n"
                   "TURN COMPLETE C-SYNTH\n", encoding="utf-8")
    return run, syn


def test_probe_stamp_and_close_require_stamp(tmp_path, capsys):
    stamp = _load("probe_stamp_t", "scripts/dev/probe_stamp.py")
    close = _load("close_stamp_t", "scripts/dev/council_close_check.py")
    run, syn = _clean_run(tmp_path)
    assert stamp.main(["--run-dir", str(run), "--check"]) == 1
    capsys.readouterr()
    assert stamp.main(["--run-dir", str(run), "--stamp"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] and out["stamped"] >= 2
    assert (run / ".probe_stamp.json").is_file()
    assert close.run_checks(run, syn, require_stamp=True)["ok"] is True
    (run / ".probe_stamp.json").unlink()
    assert close.run_checks(run, syn, require_stamp=False)["ok"] is True
    rep = close.run_checks(run, syn, require_stamp=True)
    assert rep["ok"] is False and rep["stamp"]["ok"] is False
    assert stamp.stamp_run(run)["ok"] is True
    target = run / "DEEPSEEK_OUTPUT.md"
    target.write_text(target.read_text() + "\nextra line\n")
    chk = stamp.check_run(run)
    assert chk["ok"] is False and "DEEPSEEK_OUTPUT.md" in chk["stale"]
    assert close.run_checks(run, syn, require_stamp=True)["ok"] is False


def test_delegated_ro_tree_hash_and_allowlist(tmp_path, capsys):
    mod = _load("del_ro", "scripts/dev/delegated_ro.py")
    (tmp_path / "a.py").write_text("print(1)\n")
    rc = mod.main(["tree_hash", "--json-args",
                   json.dumps({"path": str(tmp_path), "glob": "*.py"})])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["files"] == 1 and len(data["sha256"]) == 64
    assert mod._cli_args({"prefixes": ["a", "b"], "flag": True,
                          "skip": None}) == ["--prefixes", "a,b", "--flag"]
    with pytest.raises(SystemExit):
        mod.main(["read_file", "--json-args", "{}"])


def test_consistency_ledger_conflicts_and_clean(tmp_path, capsys):
    mod = _load("ledger_t", "scripts/dev/consistency_ledger.py")
    run = tmp_path / "run"
    run.mkdir()
    (run / "A.md").write_text(
        "---\nAC-X08: MET\n---\n# A\n\n`AC-G01` is PARTIAL.\n"
        "Count `AC-X01` 5 of 10.\n")
    syn = tmp_path / "SYN.md"
    syn.write_text("---\nAC-X08: NOT MET\n---\n# Syn\n"
                   "`AC-G01` is PARTIAL.\nCount `AC-X01` 4 of 10.\n")
    assert mod.main(["--run-dir", str(run), "--synthesis", str(syn)]) == 1
    rep = json.loads(capsys.readouterr().out)
    assert rep["ok"] is False
    keys = {c["key"] for c in rep["conflicts"]}
    assert {"AC-X08", "AC-X01#count"} <= keys
    assert "AC-G01" in rep["keys"]
    syn.write_text("---\nAC-X08: MET\n---\n# Syn\n"
                   "`AC-G01` is PARTIAL.\nCount `AC-X01` 5 of 10.\n")
    assert mod.main(["--run-dir", str(run), "--synthesis", str(syn)]) == 0
    clean = json.loads(capsys.readouterr().out)
    assert clean["ok"] and clean["conflicts"] == []


def test_md_section_patch_operations_and_dry_run(tmp_path, capsys):
    mod = _load("md_patch_t", "scripts/dev/md_section_patch.py")
    fp = tmp_path / "doc.md"
    fp.write_text("---\nAC-X08: OPEN\n---\n# Doc\n\n## A\n\nalpha\n\n"
                  "## B\n\nbeta\n")
    first = mod.apply_patch(fp, "## B", "gamma\n", "append")
    assert first["ok"] and first["changed"]
    body1 = fp.read_text()
    assert "beta\n\ngamma" in body1
    second = mod.apply_patch(fp, "## B", "gamma\n", "append")
    assert second["changed"] is False and fp.read_text() == body1
    rep = mod.apply_patch(fp, "## A", "new alpha\n", "replace",
                          status_key="AC-X08", status_value="MET")
    assert rep["ok"] and rep["changed"]
    body2 = fp.read_text()
    assert "new alpha" in body2 and "\nalpha\n\n## B" not in body2
    assert "AC-X08: MET" in body2 and body2.count("## A") == 1
    mod.apply_patch(fp, "## C", "delta\n", "append")
    assert body2.split("## B")[0] in fp.read_text()
    assert "## C\n\ndelta" in fp.read_text()
    before = fp.read_text()
    rc = mod.main(["--file", str(fp), "--heading", "## C", "--mode",
                   "append", "--body-text", "epsilon", "--dry-run"])
    assert rc == 0
    diff = capsys.readouterr().out
    assert "+epsilon" in diff and fp.read_text() == before
    assert mod.main(["--file", str(fp), "--heading", "## C", "--mode",
                     "append", "--body-text", "x",
                     "--status-key", "AC-X"]) == 1


def test_register_table_generate_check_validation(tmp_path, capsys):
    mod = _load("reg_table_t", "scripts/dev/register_table.py")
    rows = [
        {"id": "R-01", "columns": {
            "A": "UNK-not-observed(x) and HUMAN-FILL(owner)",
            "B": "alpha one"}},
        {"id": "R-02", "columns": {
            "A": "HASH(observed, run)", "B": "beta two"}},
    ]
    rows_p = tmp_path / "rows.json"
    rows_p.write_text(json.dumps(rows))
    out = tmp_path / "table.md"
    args = ["--rows", str(rows_p), "--columns", "A,B", "--out", str(out)]
    assert mod.main(args) == 0
    capsys.readouterr()
    first = out.read_text()
    assert first.startswith("| id | A | B |")
    assert mod.main(args) == 0
    capsys.readouterr()
    assert out.read_text() == first
    assert first == mod.render_table(rows, ["A", "B"])
    assert mod.main(["--check", str(out), "--expect-order",
                     "R-01,R-02"]) == 0
    chk = json.loads(capsys.readouterr().out)
    assert chk["ok"] and chk["token_census"]["UNK-not-observed"] == 1
    assert chk["token_census"]["HUMAN-FILL"] == 1
    assert chk["token_census"]["HASH"] == 1
    assert mod.main(["--check", str(out), "--expect-order", "R-02,R-01"]) == 1
    capsys.readouterr()
    # duplicate row warning (Jaccard > 0.85) does not fail check
    dup_rows = [
        {"id": "R-1", "columns": {"A": "same tokens here", "B": "x"}},
        {"id": "R-2", "columns": {"A": "same tokens here", "B": "x"}},
    ]
    dup_table = mod.render_table(dup_rows)
    res = mod.check_table(dup_table)
    assert res["ok"] and res["warnings"]
    assert res["warnings"][0]["jaccard"] > 0.85
    assert mod.validate_rows([{"id": "R-1", "columns": {"A": ""}}])
    assert mod.validate_rows([
        {"id": "R-1", "columns": {"A": "a"}},
        {"id": "R-1", "columns": {"A": "b"}}])
    bad = tmp_path / "bad.md"
    bad.write_text("| id | A |\n|---|---|\n| R-1 |  |\n")
    assert mod.main(["--check", str(bad)]) == 1
    capsys.readouterr()


def test_bisect_replay_helpers_and_orchestration(tmp_path, monkeypatch,
                                                 capsys):
    mod = _load("bisect_t", "scripts/dev/bisect_replay.py")
    assert mod.classify(5) == "GOOD"
    assert mod.classify(0) == "BAD"
    assert mod.classify(None) == "ERROR"
    assert mod.classify(0, error="boom") == "ERROR"
    assert mod.matrix_cells() == [
        ("legacy", "legacy"), ("legacy", "demand"),
        ("demand", "legacy"), ("demand", "demand")]
    cfg_wrap = tmp_path / "cfg.json"
    cfg_wrap.write_text(json.dumps({"config": {"a": 1}}))
    assert mod.load_archived_config(cfg_wrap) == {"a": 1}
    good_out = json.dumps({"ok": True, "dual1000": 5, "dual100": 336,
                           "masks": {"dual_pass_1000x": "abc"}})
    assert mod.parse_child_result("c1", 0, good_out)["class"] == "GOOD"
    bad_out = json.dumps({"ok": True, "dual1000": 0, "dual100": 0,
                          "masks": {}})
    assert mod.parse_child_result("c2", 0, bad_out)["class"] == "BAD"
    err = mod.parse_child_result("c3", 2, "", "traceback")
    assert err["class"] == "ERROR" and err["dual1000"] is None
    assert mod.parse_child_result("c4", 0, "not json")["class"] == "ERROR"

    calls = {"git": [], "runs": []}

    class CP:
        returncode = 0
        stdout = ""
        stderr = ""

    monkeypatch.setattr(mod, "_ensure_worktree",
                        lambda wt, first: {"ok": True})
    monkeypatch.setattr(mod, "_git",
                        lambda args, cwd=None: (calls["git"].append(args), CP())[1])

    def fake_run(script, wt, config, force=None):
        calls["runs"].append(force)
        if not force:
            dual = 5 if len([r for r in calls["runs"] if not r]) == 1 else 0
            out = {"ok": True, "dual1000": dual,
                   "dual100": 336 if dual else 0,
                   "masks": {"dual_pass_1000x": "m"}}
        else:
            dual = 5 if force == {"energy": "legacy",
                                  "materials": "legacy"} else 0
            out = {"ok": True, "dual1000": dual, "dual100": dual,
                   "masks": {}}
        return 0, json.dumps(out), ""

    monkeypatch.setattr(mod, "_run_child", fake_run)
    out_file = tmp_path / "RESULTS.json"
    res = mod.run_bisection(["c1", "c2"], cfg_wrap, tmp_path / "wt",
                            out_file, ablate_at_first_bad=True)
    assert [e["class"] for e in res["table"]] == ["GOOD", "BAD"]
    assert res["matrix"]["commit"] == "c2"
    assert len(res["matrix"]["cells"]) == 4
    assert res["matrix"]["cells"][0]["class"] == "GOOD"
    assert "denominators_explained" in res
    stored = json.loads(out_file.read_text())
    assert stored["table"][0]["dual1000"] == 5
    assert any("worktree" in " ".join(a) for a in calls["git"])
    calls["runs"].clear()
    first_bad_only = mod.run_bisection(["c1"], cfg_wrap, tmp_path / "wt2",
                                       tmp_path / "R2.json",
                                       ablate_at_first_bad=True)
    assert first_bad_only["matrix"] is None


def test_tool_guard_probe_stamp_hook_present():
    text = (ROOT / ".opencode/plugins/tool-guard/index.ts").read_text()
    assert "probeStampNote" in text
    assert "[probe-stamp] artifact edited" in text
    assert "scripts/dev/probe_stamp.py --stamp" in text
    assert "runs\\/batch" in text
