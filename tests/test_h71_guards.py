"""H71: three MANUAL rules converted to guards (71-8).

PR-04  kernel schemas are the single source for shared envelopes:
       no competing top-level *Schema class definitions outside
       codebase/kernel/schemas/.
PR-07  never type data from memory: every vault manifest source file
       exists and matches its recorded sha256 (tamper = red).
HI-05  research batches auto-register one kernel episode finding:
       register_episode_finding writes a sim_stock node into the topic
       store (scratch PIE_DATA_ROOT subprocess; live store untouched).
Each guard carries a failing-case (negative) test: a check that cannot
fail does not count (H61 lesson).
"""
from __future__ import annotations

import pytest

import ast
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "codebase/kernel/schemas"
SCAN_ROOTS = ("codebase/modules", "codebase/agent_core")


def _top_level_classes(text: str) -> set[str]:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return set()
    return {n.name for n in tree.body if isinstance(n, ast.ClassDef)}


def schema_class_names(root: Path = ROOT) -> set[str]:
    names = set()
    for p in sorted((root / "codebase/kernel/schemas").glob("*.py")):
        names |= {n for n in _top_level_classes(p.read_text(encoding="utf-8", errors="ignore"))
                  if n.endswith("Schema")}
    return names


def duplicate_schema_classes(root: Path = ROOT) -> dict[str, list[str]]:
    """{class_name: [files]} for schema classes redefined outside kernel/schemas."""
    canonical = schema_class_names(root)
    dupes: dict[str, list[str]] = {}
    search_roots = [root / "codebase/kernel", root / "codebase/modules",
                    root / "codebase/agent_core"]
    for base in search_roots:
        for p in sorted(base.rglob("*.py")):
            if (p.parent == root / "codebase/kernel/schemas"
                    or "schemas" in p.relative_to(root).parts
                    and p.parent.name == "schemas"
                    and (root / "codebase/kernel") in p.parents):
                continue
            if root / "codebase/kernel/schemas" in p.parents:
                continue
            hits = canonical & _top_level_classes(
                p.read_text(encoding="utf-8", errors="ignore"))
            for h in hits:
                dupes.setdefault(h, []).append(str(p.relative_to(root)))
    return dupes


def test_pr04_kernel_schemas_single_source():
    names = schema_class_names()
    # Non-vacuity: the canonical set itself must be substantial.
    assert len(names) >= 5, names
    dupes = duplicate_schema_classes()
    assert dupes == {}, dupes


def test_pr04_negative_duplicate_detected(tmp_path):
    # Failing case: a competing EventSchema definition is flagged.
    fake_root = tmp_path
    (fake_root / "codebase/kernel/schemas").mkdir(parents=True)
    (fake_root / "codebase/kernel/schemas/event_schema.py").write_text(
        "class EventSchema:\n    pass\n")
    bad = fake_root / "codebase/modules/evil"
    bad.mkdir(parents=True)
    (bad / "mine.py").write_text("class EventSchema:\n    pass\n")
    dupes = duplicate_schema_classes(fake_root)
    assert dupes.get("EventSchema"), dupes


# --- PR-07 vault manifest checksums ---------------------------------------

def verify_vault(root: Path):
    """(ok, missing, mismatch) over data/vault/manifest.json sources."""
    manifest = json.loads((root / "data/vault/manifest.json").read_text())
    ok = missing = mismatch = 0
    for s in manifest.get("sources", []):
        p = root / "data/vault" / s["raw_path"]
        if not p.exists():
            missing += 1
        elif hashlib.sha256(p.read_bytes()).hexdigest() == s.get("sha256"):
            ok += 1
        else:
            mismatch += 1
    return ok, missing, mismatch


def test_pr07_vault_manifest_checksums():
    ok, missing, mismatch = verify_vault(ROOT)
    assert ok > 0  # non-vacuity: sources actually examined
    assert missing == 0 and mismatch == 0, (ok, missing, mismatch)


def test_pr07_negative_tamper_detected(tmp_path):
    vault = tmp_path / "data/vault/raw/x"
    vault.mkdir(parents=True)
    f = vault / "f.json"
    f.write_text("{}")
    digest = hashlib.sha256(f.read_bytes()).hexdigest()
    (tmp_path / "data/vault/manifest.json").write_text(json.dumps(
        {"sources": [{"raw_path": "raw/x/f.json", "sha256": digest}]}))
    assert verify_vault(tmp_path) == (1, 0, 0)
    f.write_text('{"tampered": true}')
    assert verify_vault(tmp_path) == (0, 0, 1)


# --- HI-05 episode auto-registration (scratch subprocess) ------------------

@pytest.mark.slow
def test_hi05_episode_finding_registered(tmp_path):
    code = (
        "import sys; sys.path.insert(0, 'codebase')\n"
        "from modules.stock_analyser.kernel_bridge import register_episode_finding\n"
        "r = register_episode_finding({'episode': 'ep_h71', 'tested': 3, "
        "'n_paper_ready': 0, 'status': 'ALL_RETIRED', 'universe': 'probe', "
        "'verdicts': {}, 'families': {}, 'paper_ready': []})\n"
        "print('RESULT', r)\n"
    )
    env = {**os.environ, "PIE_DATA_ROOT": str(tmp_path)}
    proc = subprocess.run(
        [sys.executable, "-c", code], cwd=str(ROOT), env=env,
        capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr[-2000:]
    # Node landed in the SCRATCH topic store...
    hits = [p for p in tmp_path.rglob("*")
            if p.is_file() and "ep_h71" in p.read_text(encoding="utf-8", errors="ignore")]
    assert hits, proc.stdout
    # ...and status mapping held (ALL_RETIRED -> REFUTED in the claim text/node)
    blob = "".join(p.read_text(encoding="utf-8", errors="ignore") for p in hits)
    assert "REFUTED" in blob
    # Live store untouched by the probe episode.
    live = ROOT / "data/topics/sim_stock/graph.json"
    if live.is_file():
        assert "ep_h71" not in live.read_text(encoding="utf-8", errors="ignore")


@pytest.mark.slow
def test_hi05_negative_bogus_status_coerced(tmp_path):
    code = (
        "import sys; sys.path.insert(0, 'codebase')\n"
        "from modules.stock_analyser.kernel_bridge import register_finding\n"
        "r = register_finding('probe claim', ['ep_h71neg'], {}, status='BOGUS')\n"
        "print('STATUS', r.get('status'))\n"
    )
    env = {**os.environ, "PIE_DATA_ROOT": str(tmp_path)}
    proc = subprocess.run(
        [sys.executable, "-c", code], cwd=str(ROOT), env=env,
        capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert "STATUS HYPOTHESIS" in proc.stdout  # coerced, never bogus
