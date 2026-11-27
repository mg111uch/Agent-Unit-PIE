"""H33 guards: leakage-safe calibration, world-share fields, final report.

    conda run -n myenv python -m pytest tests/test_h33_final.py -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common import run_store  # noqa: E402
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel  # noqa: E402
from modules.simulators.popula_dyn.ext.core_v2 import model  # noqa: E402
from modules.simulators.popula_dyn.ext.h33 import city as h33_city  # noqa: E402


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


def _doc(name):
    path = ROOT / "data" / "reports" / name
    return json.loads(path.read_text()) if path.is_file() else {}


def test_calibration_is_leakage_safe_and_lowers_both_errors():
    doc = _doc("h33_city.json")
    assert doc["status"] == "fitted"
    assert doc["model"] == "core_v2"
    assert len(doc["parameters"]) == 8
    held = doc["held_out"]
    assert [r["cutoff"] for r in held] == [2001, 2024]
    for row in held:
        assert row["start_year"] < row["cutoff"]
        assert row["engine_mape"] <= row["baseline_mape"] + 1e-9
        assert row["truth"]
    assert doc["effective_sample_size"]["test_points"] == 2
    assert _doc("h33_city.json")["transfer"]["status"] == "unavailable"


def test_field_swap_changes_result_and_scale_is_reported():
    doc = _doc("h33_attribution.json")
    assert doc["field_swap"]["passes"]
    assert doc["field_swap"]["maxdiff"] > 1e-9
    assert "beyond_scale" in doc
    assert all("core_consumed_fields" in c for c in doc["cities"])


def test_world_share_has_all_target_modes_and_missing_materials():
    doc = _doc("h33_world.json")
    rows = doc["world_share"]["cities"]
    assert set(rows) == {"delhi_ua", "kanpur_ua", "model_city"}
    for row in rows.values():
        modes = row["target_modes"]
        assert set(modes) == {"total_multiple", "per_capita_multiple",
                              "world_share_normalised_multiple"}
        assert row["materials"]["status"] == "missing"
        assert "exceeds_world_share_threshold" in row["output"]
    assert doc["headline_multiple"] == pytest.approx(7.265, abs=0.001)
    assert set(doc["coupling"]["scenarios"]) >= {
        "rest_of_world_static", "observed_growth", "all_adopt_futuristic"}


def test_stress_intervals_and_no_governor_winner():
    doc = _doc("h33_stress.json")
    assert doc["seeds"] == [7, 23, 42]
    assert set(doc["continuous"]) >= {"null_with_friction",
                                      "coordination_0.25"}
    assert doc["winners"] == []
    assert doc["friction_null_holdout_dual"] == 0.0
    assert doc["continuous"]["null_with_friction"]["multiple_ratio"]["n"] == 3
    assert doc["governor_doc"]["governors"]


def test_entry_criteria_stay_closed():
    doc = _doc("h33_entry_criteria.json")
    assert [r["id"] for r in doc["criteria"]] == [
        "gate_count", "g5_vs_trend", "governor_dual"]
    assert doc["pass_count"] == 1
    assert doc["start_allowed"] is False
    assert [r["pass"] for r in doc["criteria"]] == [False, True, False]


def test_final_report_exists_and_contains_the_plain_language_sections():
    path = ROOT / "docs" / "RESEARCH_REPORT.md"
    assert path.is_file()
    text = path.read_text()
    for section in ("# Final research report", "## Feasibility frontier",
                    "## City calibration", "## Entry criteria",
                    "## Limitations in plain language",
                    "## What would change the conclusion"):
        assert section in text
    assert "MECHANISTIC_SCENARIO" in text


def test_stored_run_reproduces_its_recorded_multiple():
    ids = run_store.list_runs()
    h33 = [rid for rid in ids
           if (run_store.load_run(rid).metadata.get("note") or "").startswith(
               "H33 reproducible")]
    assert h33
    run = run_store.load_run(h33[0])
    outputs = run_store.load_outputs(h33[0])
    assert outputs["label"] == "MECHANISTIC_SCENARIO"
    cfg = model.build_config("IND", 1970, horizon=50,
                             human=h33_city._human(1970))
    cfg["core_v2_params"] = dict(run.config["core_v2_params"])
    recomputed = AggregateModel(cfg, cfg["params"]).run()["final_multiple"][0]
    assert recomputed == pytest.approx(outputs["final_multiple"], abs=1e-6)
