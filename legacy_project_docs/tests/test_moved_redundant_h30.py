"""Tests moved out of the active suite after the H30 audit (2026-11-25).

Kept for the record, not collected by pytest from `tests/`. Reasons:

* `test_g5_calibrated_report_exists_with_held_out_score` enforced the H29
  "calibrated G5 beats trend" claim, which H30 invalidated as a leakage artifact.
* `test_legacy_pin_still_reproduces` duplicated the canonical parametrized pin
  guard in `tests/test_baseline_stability.py`.
* `test_every_listed_hash_matches_disk` re-implemented `fm.check()`, already
  covered by `tests/test_frozen_files.py::test_frozen_files_are_unchanged`.

Restore one with `mv temp/trash/tests/<name>.py tests/` (this file restores all
three together).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import packs  # noqa: E402
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel  # noqa
from scripts.ops import freeze_manifest as fm  # noqa: E402


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


def test_g5_calibrated_report_exists_with_held_out_score():
    path = ROOT / "data" / "reports" / "h29_g5_calibrated.json"
    if not path.is_file():
        pytest.skip("h29 script has not been run")
    doc = json.loads(path.read_text())
    assert doc["held_out_cutoffs"] == [2001, 2024]
    assert doc["engine_mape"] <= doc["baseline_mape"]  # superseded by H30


def test_legacy_pin_still_reproduces():
    cfg, params = packs.build("urban", defaults="legacy")
    cfg["horizon_years"], cfg["record_every_years"] = 50, 50
    cfg["scenarios"] = 1
    out = AggregateModel(cfg, params).run()
    assert abs(float(out["final_multiple"][0]) - 2.5516) <= 5e-4


def test_every_listed_hash_matches_disk():
    manifest = json.loads(fm.DEFAULT_MANIFEST.read_text())
    for rel, digest in manifest["files"].items():
        path = ROOT / rel
        assert path.is_file(), rel
        assert fm.file_hash(path) == digest, rel
