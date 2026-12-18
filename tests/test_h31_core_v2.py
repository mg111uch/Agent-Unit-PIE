"""H31 guards: core selection, calibration report, gates, frontier, pin.

    conda run -n myenv python -m pytest tests/test_h31_core_v2.py -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.slow  # H80: restored to slow tier (weekly cadence, never only in legacy)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import (packs, pins, registry)  # noqa
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel  # noqa
from modules.simulators.popula_dyn.ext.calibration import targets  # noqa
from modules.simulators.popula_dyn.ext.core_v2 import (  # noqa
    calibration, frontier, model, params)
from modules.simulators.popula_dyn.ext.gates import ledger  # noqa


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


def _doc(name):
    path = ROOT / "data" / "reports" / name
    return json.loads(path.read_text()) if path.is_file() else {}


def test_core_parameter_budget_and_registry_names():
    doc = params.manifest()
    assert doc["budget"] == 12
    assert len(doc["names"]) <= 12
    assert set(doc["names"]) <= set(registry.parameters())
    assert all(len(v) == 2 for v in doc["ranges"].values())
    assert len([n for n, e in registry.parameters().items()
                if e.get("status", "active") == "active"]) <= 30


def test_core_selection_is_by_config_without_a_call_site_change():
    cfg = model.build_config("IND", 1970, horizon=20, record_every=20,
                             scenarios=1)
    core = AggregateModel(cfg, cfg["params"]).run()
    assert core["core"] == "core_v2"
    assert core["multiple_trajectory"].shape == (1, 2)
    assert np.all(np.isfinite(core["final_multiple"]))
    extended, overrides = packs.build("urban")
    extended.update(horizon_years=20, record_every_years=20, scenarios=1)
    old = AggregateModel(extended, overrides).run()
    assert old.get("core") is None
    assert float(old["final_multiple"][0]) == pytest.approx(36.1319,
                                                             abs=0.001)


def test_core_starts_from_observed_values_and_reports_missing_materials():
    cfg = model.build_config("IND", 1970, horizon=10, record_every=10,
                             scenarios=1)
    out = model.run(cfg)
    assert cfg["core_v2"]["source"].startswith("initialize.init_from_vault")
    assert out["initial_output"][0] == pytest.approx(
        cfg["initial_demand"])
    assert out["materials_intensity_trajectory"] is None
    assert out["dependency_ratio_trajectory"].shape == (1, 2)
    assert out["binder_names"] == []
    assert out["diagnostics"]["core"] == "core_v2"


def test_calibration_report_meets_identifiability_target():
    doc = _doc("h31_core_v2.json")
    if not doc:
        pytest.skip("h31 script has not been run")
    counts = doc["identifiability"]["counts"]
    assert counts["identified"] + counts["weakly identified"] >= 8
    assert doc["n_training"] >= 50
    assert doc["abc"]["basis"] == "simulated"
    assert doc["screen"]["n"] >= 100
    assert "catch_up_absorption" in doc["identifiability"]["frozen"] or any(
        r["class"] == "unidentified"
        for n, r in doc["identifiability"]["rows"].items()
        if n == "catch_up_absorption")


def test_h26_target_contract_is_unchanged_and_new_slices_are_clean():
    assert len(targets.TARGETS) == 4
    assert len(targets.CORE_V2_TARGETS) == 9
    doc = ledger.build([])
    assert doc["clean"], doc["overlaps"]
    cal = [s for s in doc["slices"] if s["use"] == "calibration"]
    assert len(cal) == len(targets.SLICES) + len(targets.CORE_V2_SLICES)


def test_gate_report_has_controls_and_one_rerun():
    doc = _doc("h31_gates.json")
    if not doc:
        pytest.skip("h31 script has not been run")
    assert doc["reruns"] == 1
    assert doc["controls_invalid"] == []
    assert doc["core_v2_stamp"]["total"] == 11
    assert doc["core_v2_stamp"]["passed"] > doc["extended_v1_stamp"]["passed"]


def test_frontier_reports_ratios_caveats_and_world_share_flag():
    doc = _doc("h31_frontier.json")
    if not doc:
        pytest.skip("h31 script has not been run")
    assert [r["target_multiple"] for r in doc["rows"]] == [100.0, 1000.0]
    assert any("binder" in c for c in doc["caveats"])
    for row in doc["rows"]:
        assert all(row["ratio_at_posterior_median"][k] > 0
                   for k in frontier.KNOBS)
        assert isinstance(row["world_share"]["plausible"], bool)


def test_core_pin_reproduces():
    row = next((r for r in pins.entries()
                if r["id"] == "core_v2_h31"), None)
    if row is None:
        pytest.skip("core_v2 pin has not been added")
    assert abs(pins.compute(row) - float(row["value"])) <= 0.0005
