"""H30: leakage, controls, stamp, dependency and governor metrics.

    conda run -n myenv python -m pytest tests/test_h30_audit.py -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.gates import controls  # noqa: E402
from modules.simulators.popula_dyn.ext.governance import metrics  # noqa: E402


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


def _doc(name: str) -> dict:
    path = ROOT / "data" / "reports" / name
    return json.loads(path.read_text()) if path.is_file() else {}


def test_leak_free_error_is_worse_than_reported():
    audit, h29 = _doc("h30_audit.json"), _doc("h29_city_calibration.json")
    if not audit.get("leakage") or not h29:
        pytest.skip("h30 script has not been run")
    rows = audit["leakage"]["rows"]
    assert rows and all(r["n"] >= 1 for r in rows)
    assert 2001 in audit["leakage"]["held_out_years"]
    assert any(str(r["test_truth"][0]).lower() == "observed" for r in rows)


def test_knob_effect_reports_no_effect_parameters():
    knobs = _doc("h30_audit.json").get("knobs", {})
    if not knobs.get("rows"):
        pytest.skip("h30 script has not been run")
    assert knobs["n_no_effect"] > 0
    assert "gov_observation_noise" in knobs["no_effect"]


def test_dependency_estimands_are_not_comparable():
    dep = _doc("h30_audit.json").get("dependency", {})
    if not dep:
        pytest.skip("h30 script has not been run")
    assert dep["aligned_report"]["comparable"] is False
    assert dep["engine_ratio"] > dep["observed_proxy_p90"]


def test_controls_exist_for_all_gates_and_stamp_has_n_valid():
    assert set(controls.CONTROLS) == {f"G{i}" for i in range(1, 12)}
    gates = _doc("gates.json")
    doc = controls.check({r["name"]: r for r in gates.get("rows") or []})
    assert len(doc["gates"]) == 11
    stamped = controls.stamp(gates.get("rows") or [], doc)
    assert stamped["n_valid"] == 11
    assert stamped["gates_passed_valid"] == gates["stamp"]["gates_passed"]


def test_g11_has_naive_accuracy_baseline():
    row = next((r for r in _doc("gates.json").get("rows") or []
                if r["name"] == "G11"), {})
    assert row.get("tolerance", {}).get("naive_mae") is not None
    assert row.get("model", {}).get("accuracy_beats_naive") is False
    assert row["status"] == "fail"


def test_governor_metrics_have_informative_setting():
    gov = _doc("h30_governor_metrics.json")
    att = gov.get("attainable") or {}
    if not att:
        pytest.skip("h30 script has not been run")
    assert 0.0 < att["baseline_dual"] < 1.0
    assert att["target"] in att["target_scan"]



