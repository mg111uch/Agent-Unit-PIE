"""H26 guards: free slices, emulator, history matching, budget, ensemble patch.

Run: conda run -n myenv pytest tests/test_h26_calibration.py -q
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.slow  # H80: restored to slow tier (weekly cadence, never only in legacy)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import packs, registry  # noqa: E402
from modules.simulators.popula_dyn.ext.calibration import (  # noqa: E402
    emulator, ensemble, history_matching, identifiability, targets)
from modules.simulators.popula_dyn.ext.gates import ledger  # noqa: E402


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


def test_calibration_slices_are_free_and_clean():
    doc = ledger.build([])
    assert doc["clean"], doc["overlaps"]
    uses = [s for s in doc["slices"] if s["use"] == "calibration"]
    declared = len(targets.SLICES) + len(getattr(targets, "CORE_V2_SLICES", ()))
    assert len(uses) == declared
    for row in uses:
        assert row["years"][1] < 2013


def test_targets_are_per_instance_with_a_summary():
    doc = targets.targets()
    assert doc["instances"]
    assert len(doc["observed"]) >= 8
    assert set(doc["summary"]) == set(targets.TARGETS)
    blocked = {b["target"] for b in doc["blocked"]}
    assert {"energy_intensity", "material_intensity", "factor_shares"} <= blocked
    for row in doc["observed"].values():
        assert row["growth_multiple"] > 0


def test_emulator_recovers_a_linear_signal():
    rng = np.random.default_rng(0)
    X = rng.uniform(0, 1, size=(120, 3))
    Y = (2.0 * X[:, :1] - X[:, 1:2] + 0.01 * rng.normal(size=(120, 1)))
    emu = emulator.Emulator(["a", "b", "c"]).fit(X, Y)
    cv = emu.cross_validate(X, Y)
    assert cv["r2"][0] > 0.95
    sens = emu.sensitivity()
    assert sens["a"] > sens["b"] > sens["c"]


def test_history_matching_returns_a_labelled_posterior():
    doc = history_matching.run(targets.targets(), screen_n=16, abc_n=40,
                               seed=3)
    assert doc["posterior"]["n"] == doc["posterior"]["simulated"] + \
        doc["posterior"]["emulated"]
    assert set(doc["posterior"]["basis"]) <= {"simulated", "emulated"}
    assert doc["emulator"]["cv"]["folds"] == 5


def test_budget_partitions_parameters(monkeypatch):
    rng = np.random.default_rng(1)
    names = registry.widened_ranges()
    picked = sorted(names)[:6]
    hm = {
        "names": picked,
        "posterior": {"samples": {n: list(rng.normal(size=40)) for n in picked},
                      "n": 40},
        "emulator": {"sensitivity": {n: 1.0 / (i + 1)
                                     for i, n in enumerate(picked)}},
    }
    doc = identifiability.report(hm, budget=3)
    assert doc["active_count"] <= 3
    assert set(doc["active"]) | set(doc["frozen"]) == set(picked)
    assert not set(doc["active"]) & set(doc["frozen"])
    assert doc["rows"][picked[0]]["status"] in ("active", "frozen")


def test_patched_ensemble_restores_the_builder():
    original = packs.build
    with ensemble.patched({"capital_learning_rate": 0.123}):
        cfg, _ = packs.build("urban")
        assert cfg["params"]["capital_learning_rate"] == pytest.approx(0.123)
        legacy, _ = packs.build("urban", defaults="legacy")
        assert legacy["params"].get("capital_learning_rate") != pytest.approx(0.123)
    assert packs.build is original
