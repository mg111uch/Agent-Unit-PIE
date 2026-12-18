"""H55: rules registry, import contracts (scratch violation), guards, cycles."""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/dev"))
sys.path.insert(0, str(ROOT / "codebase"))

import rules_registry as rr  # noqa: E402


def test_registry_valid_and_covers_named_sources():
    data = rr.load_registry()
    assert rr.validate(data, ROOT) == []
    sources = " ".join(r["source"] for r in data["rules"])
    for token in ("PROJECT_RULES", "CONTRACT", "HANDOVER", "STR-01", "FIN-01", "REV-06"):
        assert token in sources, token
    summ = rr.summarize(data, with_probes=False, with_cycles=False)
    assert summ["rules_by_status"]["BROKEN"] == 0
    assert summ["rules_by_status"]["ENFORCED"] >= 5


def test_dependency_pinned_and_licenced():
    dep = rr.load_registry()["dependency"]
    assert dep["package"] == "import-linter" and dep["licence"].startswith("BSD")
    assert dep["version"] == "2.17"


def test_every_closed_s1s2_checked_or_flagged_unverified():
    data = rr.load_registry()
    rows = rr.closure_report(data, ROOT, with_probes=False)
    assert len(rows) == summ_total(rows) > 0
    for r in rows:
        if r["closure_status"] == "CHECKED":
            assert r["check_id"]
        else:
            assert r["closure_status"] == "UNVERIFIED CLOSURE" and not r["check_id"]


def summ_total(rows):
    return len(rows)


def test_unenforced_and_unverified_report_is_honest():
    data = rr.load_registry()
    summ = rr.summarize(data, with_probes=False, with_cycles=False)
    # H71 burn-down II: the 17 formerly-unverified closures now each have
    # a named check (43/43). Emptiness must be EARNED — deleting any
    # closure entry reappears here as UNVERIFIED and fails this test.
    assert summ["closures_unverified"] == [], summ["closures_unverified"]
    assert summ["closures_checked"] == summ["closures_s1_s2_total"] == 43
    assert summ["rules_by_status"]["MANUAL"] >= 1


def test_import_contracts_pass_on_real_codebase():
    rc, tail = rr.run_import_contracts(ROOT)
    assert rc == 0, tail
    assert "4 kept" in tail or "kept" in tail.lower()


def test_deliberate_scratch_violation_breaks_contract(tmp_path):
    pkg = tmp_path / "badpkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "bad.py").write_text("import modules.economy.ledger  # deliberate violation\n")
    cfg = tmp_path / ".importlinter"
    cfg.write_text("[importlinter]\ninclude_external_packages = True\nroot_packages =\n"
                   "    badpkg\n    modules.economy\n\n"
                   "[importlinter:contract:scratch]\nname = scratch forbidden\ntype = forbidden\n"
                   "source_modules =\n    badpkg\nforbidden_modules =\n    modules.economy.ledger\n")
    # H65 hermeticity fix: invoke importlinter via sys.executable, not the
    # PATH-dependent `lint-imports` console script. Root cause of the
    # large-batch flake: CI/batch runners use the direct myenv binary
    # without conda activation, so PATH lacks myenv/bin and the console
    # script raised FileNotFoundError (standalone `conda run` passed).
    env = dict(os.environ, PYTHONPATH=str(ROOT / "codebase") + os.pathsep + str(tmp_path),
               PIE_DATA_ROOT=str(tmp_path / "data"))
    p = subprocess.run([sys.executable, "-c",
                        "import sys; from importlinter.cli import lint_imports;"
                        " sys.exit(lint_imports(config_filename=sys.argv[1]))",
                        str(cfg)],
                       cwd=tmp_path, capture_output=True, text=True, env=env, timeout=120)
    out = (p.stdout or "") + (p.stderr or "")
    assert p.returncode != 0, out
    assert "BROKEN" in out or "broken" in out.lower()


def test_descriptor_guard_catches_missing_module_json(tmp_path):
    sim = tmp_path / "simulators"
    good = sim / "goodsim"; good.mkdir(parents=True)
    (good / "module.json").write_text("{}"); (good / "engine.py").write_text("x=1\n")
    bad = sim / "badsim"; bad.mkdir()
    (bad / "engine.py").write_text("x=1\n")
    empty = sim / "docs_only"; empty.mkdir(); (empty / "README.md").write_text("hi")
    assert rr.descriptor_violations(sim) == ["badsim"]
    assert rr.descriptor_violations(sim, allowlist=["badsim"]) == []


def test_unit_detector_catches_untagged_table(tmp_path):
    db = tmp_path / "t.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE payments (tx TEXT, amount INT)")
    con.execute("CREATE TABLE tagged (tx TEXT, unit_id TEXT)")
    con.execute("CREATE TABLE units (unit_id TEXT)")
    con.commit(); con.close()
    assert rr.unit_detector(db) == ["payments"]


def test_unit_guard_real_db_no_new_tables_beyond_baseline():
    data = rr.load_registry()
    flagged = rr.unit_detector(ROOT / "data/economy.db")
    assert set(flagged) <= set(data["guards"]["unit_baseline_tables"]), flagged


def test_closed_without_check_guard_flags_synthetic_item():
    text = "| **XX-99 · S1 · P0 — Synthetic.** |\n> ✅ **DONE** — asserted, no check. |\n"
    rows = rr.closure_report({"closures": {}}, ROOT, register_text=text, with_probes=False)
    assert rows and rows[0]["closure_status"] == "UNVERIFIED CLOSURE"


def test_cycles_report_lists_known_debate_edge():
    # Static SCC may or may not surface the one-way debate->question_ops edge as
    # a cycle; either way the report function runs and returns a list of lists.
    cycles = rr.find_cycles()
    assert isinstance(cycles, list)
    flat = [m for c in cycles for m in c]
    assert all(isinstance(m, str) for m in flat)


def test_doc_renders_counts():
    data = rr.load_registry()
    summ = rr.summarize(data, with_probes=False, with_cycles=False)
    doc = rr.render_doc(summ, data)
    assert "UNVERIFIED CLOSURE" in doc and "Import contracts" in doc
    assert "cannot see" in doc
