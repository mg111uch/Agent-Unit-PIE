"""H26 task 1: a pinned baseline may not move silently.

Run: conda run -n myenv pytest tests/test_baseline_stability.py -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import pins, registry  # noqa: E402

CHANGES = ROOT / "system_devpt_reports" / "sim_twn" / "engine_changes.md"
BUDGET_PIN = ROOT / "codebase" / "modules" / "simulators" / "popula_dyn" / "ext" \
    / "calibration" / "posterior.json"


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


@pytest.mark.parametrize("row", pins.pinned(), ids=lambda r: r["id"])
def test_pinned_baseline_is_stable(row):
    observed = pins.compute(row)
    tolerance = float(row.get("tolerance") or 0.0005)
    assert abs(observed - float(row["value"])) <= tolerance, (
        f"baseline {row['id']} moved {row['value']} -> {observed:.4f}. If the "
        "move is intended, update ext/pins/baseline_pins.json and add a "
        f"'## {row['id']}' entry to engine_changes.md with before/after and the "
        "gate stamp before/after.")


def test_every_pin_has_a_changelog_entry():
    text = CHANGES.read_text() if CHANGES.is_file() else ""
    missing = [row["id"] for row in pins.history() if f"## {row['id']}" not in text]
    assert not missing, f"pins without a `## <id>` entry in engine_changes.md: {missing}"


def test_gate_stamp_matches_last_gate_run():
    doc = pins.gate_stamp()
    path = ROOT / "data" / "reports" / "gates.json"
    if not path.is_file():
        pytest.skip("no gates.json in this checkout")
    live = json.loads(path.read_text()).get("stamp") or {}
    assert doc.get("stamp") == live.get("gates_passed"), (
        f"pin file says {doc.get('stamp')} but gates.json says "
        f"{live.get('gates_passed')}; re-pin only after a documented rerun")


def test_statuses_partition_the_registry():
    params = registry.parameters()
    status = {n: e.get("status", "active") for n, e in params.items()}
    assert set(status.values()) <= {"active", "frozen"}
    if BUDGET_PIN.is_file():
        doc = json.loads(BUDGET_PIN.read_text())
        assert len(doc["active"]) <= 30
        assert set(doc["active"]) == {n for n, s in status.items()
                                      if s == "active"}
