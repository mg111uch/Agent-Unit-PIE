"""H29: open-city conservation, calibration splits, entry criteria.

    conda run -n myenv python -m pytest tests/test_h29_city.py -q
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import open_city, packs  # noqa: E402
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel  # noqa
from modules.simulators.popula_dyn.ext.calibration import city  # noqa: E402
from modules.simulators.popula_dyn.ext.governance import entry  # noqa: E402


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


def test_closed_city_legacy_is_unchanged():
    cfg, params = packs.build("urban", defaults="legacy")
    cfg["horizon_years"], cfg["record_every_years"] = 50, 50
    cfg["scenarios"] = 1
    out = AggregateModel(cfg, params).run()
    assert abs(float(out["final_multiple"][0]) - 2.5516) <= 5e-4
    assert out["open_city"]["enabled"] is False
    assert out["open_city_flows"] is None


def test_open_city_modes_and_conservation():
    assert open_city.validate_mode("open") == "open"
    with pytest.raises(ValueError):
        open_city.validate_mode("leaky")
    system = open_city.OpenCitySystem(
        {"open_city_mode": "open",
         "open_city": {"migration_rate": 0.01,
                       "capital_inflow_share": 0.10,
                       "trade_share": 0.05}}, 1)
    system.initialize()
    flows = system.step(2011, np.array([1e6]), np.array([1e3]),
                        np.array([2e3]))
    before = {"population": np.array([1e6]), "capital": np.array([2e3])}
    after = {"population": before["population"] + flows["migration"],
             "capital": before["capital"] + flows["capital_inflow"]}
    residual = open_city.conservation_residual(
        before, {**flows, "births": np.zeros(1), "deaths": np.zeros(1),
                 "reinvestment": np.zeros(1), "depreciation": np.zeros(1)},
        after)
    assert np.allclose(residual["people"], 0.0)
    assert np.allclose(residual["capital"], 0.0)


def test_city_calibration_uses_held_out_origins():
    doc = city.fit(n=16)
    assert doc["status"] == "fitted"
    assert len(doc["parameters"]) == 8
    assert doc["held_out_cutoffs"] and doc["train_cutoffs"]
    assert set(doc["held_out_cutoffs"]).isdisjoint(doc["train_cutoffs"])
    assert doc["effective_sample_size"]["test_points"] < \
        doc["effective_sample_size"]["train_points"]


def test_transfer_to_kanpur_is_honestly_unavailable():
    doc = city.transfer({"birth_rate": [0.02]})
    assert doc["city"] == "kanpur_ua"
    assert doc["status"] == "unavailable"
    assert doc["observed_points"] == 0


def test_entry_criteria_table_states_each_result():
    path = ROOT / "data" / "reports" / "h29_entry_criteria.json"
    if not path.is_file():
        pytest.skip("h29 script has not been run")
    doc = __import__("json").loads(path.read_text())
    assert doc["version"] == entry.VERSION
    assert {r["id"] for r in doc["criteria"]} == {
        "gate_count", "g5_vs_trend", "governor_dual"}
    assert doc["start_allowed"] is False
