"""H20 gate guards: statuses, stamp, gaps and offline execution.

Run: conda run -n myenv pytest tests/test_h20_gates.py -q
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


from modules.simulators.popula_dyn.ext.gates import (GATES, framework,  # noqa: E402
                                                     g2_scaling, g3_fertility,
                                                     g4_capital, run_all)


def test_stamp_and_gaps_are_consistent():
    rows = [
        framework.result("X", "x", "pass", source_ids=["s"], metric="m"),
        framework.unavailable("Y", "y", source_ids=["s"], metric="m",
                              detail="no data"),
        framework.result("Z", "z", "fail", source_ids=["s"], metric="m"),
    ]
    stamp = framework.stamp(rows)
    assert stamp["gates_passed"] == "1/3"
    assert stamp["failed_gates"] == ["Z"]
    assert stamp["unavailable_gates"] == ["Y"]
    gaps = framework.gap_rows(rows)
    assert [g["id"] for g in gaps] == ["gate_y", "gate_z"]
    assert [g["status"] for g in gaps] == ["blocked", "open"]
    assert all(g["not_tuned"] for g in gaps)


@pytest.mark.slow
def test_gate_report_is_offline_and_cites_sources():
    if not (ROOT / "data" / "country_accounts.db").is_file():
        pytest.skip("country accounts not built")
    report = run_all()
    assert len(report["rows"]) == len(GATES)
    assert report["stamp"]["total"] == len(GATES)
    for row in report["rows"]:
        assert row["status"] in framework.STATUSES
        assert row["source_ids"], row["name"]
        assert row["split"] is not None, row["name"]
        assert row["metric"]
    assert report["stamp"]["gates_passed"].endswith(f"/{len(GATES)}")
    assert len(report["gaps"]) == (report["stamp"]["failed"]
                                   + report["stamp"]["unavailable"])


def test_g2_scores_city_output_instead_of_staying_unavailable():
    row = g2_scaling.run()
    assert row["status"] in ("pass", "fail")
    assert row["observed"]["output"]["n"] >= g2_scaling.MIN_CITIES
    assert row["source_ids"]


def test_g3_ols_recovers_a_negative_elasticity():
    import numpy as np

    x = np.log(np.array([1000, 2000, 4000, 8000, 16000], float))
    y = np.log(30.0 * np.array([1.0, 0.75, 0.55, 0.4, 0.3]))
    fit = g3_fertility._ols(x, y)
    assert fit["n"] == 5
    assert fit["slope"] < -0.2
    assert fit["se"] > 0


def test_g4_component_band_and_gate_status():
    band = {"n": 10, "p10": 0.1, "median": 0.2, "p90": 0.3}
    assert g4_capital._component("savings_rate", 0.15, band)["status"] == "pass"
    assert g4_capital._component("savings_rate", 0.45, band)["status"] == "fail"
    assert g4_capital._component("savings_rate", 0.1, {"n": 0}
                                 )["status"] == "unavailable"
