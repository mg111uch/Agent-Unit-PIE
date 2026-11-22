"""H25 guards: episode rule, seeded shocks, stressed sets, G10.

Run: conda run -n myenv pytest tests/test_h25_shocks.py -q
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


from modules.simulators.popula_dyn.ext import packs, registry  # noqa: E402
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import GATES, g10_volatility  # noqa: E402
from modules.simulators.popula_dyn.ext.shocks import (  # noqa: E402
    library, schedule, stress)


def _calibration() -> dict:
    return library.report()["calibration"]["recession"]


def test_episode_rule_on_a_synthetic_series():
    series = {"AAA": {2000: 100.0, 2001: 100.0, 2002: 95.0, 2003: 93.0,
                      2004: 94.0, 2005: 120.0}}
    growth = library.growth_series(series, min_years=1)
    rows = library.episodes(growth, sync_years=[])
    assert len(rows) == 1
    row = rows[0]
    assert (row["start"], row["end"]) == (2002, 2003)
    assert row["duration"] == 2
    assert row["depth"] > library.CRISIS_DEPTH
    assert row["class"] == "crisis"
    assert row["pandemic"] is False


def test_global_years_flag_a_synchronised_contraction():
    series = {f"C{i:03d}": {2000: 100.0, 2001: 90.0, 2002: 100.0}
              for i in range(library.GLOBAL_MIN_COUNTRIES + 5)}
    growth = library.growth_series(series, min_years=1)
    assert library.global_years(growth) == [2001]
    rows = library.episodes(growth, sync_years=[2001])
    assert rows and all(row["global_sync"] for row in rows)


def test_library_reports_episodes_by_income_and_region():
    doc = library.report()
    assert doc["status"] == "ok"
    assert doc["episodes"] > 100 and doc["countries"] > 100
    assert {"High income", "Low income"} <= set(doc["by_income"])
    assert doc["by_region"]
    assert doc["global_years"]
    calib = doc["calibration"]["recession"]
    assert 0.0 < calib["rate"] < 0.2
    assert calib["depths"] and calib["durations"]
    assert doc["split"]["n_train"] > doc["split"]["n_test"]


def test_shock_draw_is_reproducible_by_seed():
    calib = _calibration()
    block = {"mode": "draw", "seed": 3, "regime": "recession",
             "calibration": calib}
    signature = lambda system: [(e["start"], e["duration"], e["class"],
                                 e["scenarios"], e["magnitudes"])
                                for e in system.events]
    first = schedule.ShockSystem({"horizon_years": 50, "shocks": block}, 6)
    again = schedule.ShockSystem({"horizon_years": 50, "shocks": block}, 6)
    other = schedule.ShockSystem(
        {"horizon_years": 50,
         "shocks": {**block, "seed": 4}}, 6)
    assert signature(first) == signature(again)
    assert signature(first) != signature(other)
    assert first.describe()["events"] > 0


def test_no_shock_mode_is_a_no_op():
    cfg, params = packs.build("urban")
    base = float(AggregateModel(cfg, params).run()["final_multiple"][0])
    cfg = copy.deepcopy(cfg)
    cfg["shocks"] = {"mode": "none"}
    assert float(AggregateModel(cfg, params).run()
                 ["final_multiple"][0]) == pytest.approx(base, rel=1e-12)


def test_fixed_shock_lowers_the_path_and_records_the_hit():
    cfg, params = packs.build("urban")
    cfg = copy.deepcopy(cfg)
    cfg.update(horizon_years=10, record_every_years=1, scenarios=1)
    base = AggregateModel(cfg, params).run()
    cfg["shocks"] = {"mode": "fixed", "events": [
        {"start": 3, "duration": 1, "class": "crisis",
         "magnitudes": {"capital": 0.2, "demand": 0.1}, "source": "test"}]}
    out = AggregateModel(cfg, params).run()
    assert float(out["final_multiple"][0]) < float(base["final_multiple"][0])
    assert out["shocks"]["events"] == 1
    assert out["shocks"]["last_hit"][0] == 3
    assert set(out["shocks"]["by_target"]) == {"capital", "demand"}


def test_stress_attainability_runs_both_sets_under_shocks():
    doc = library.report()
    config, _params = packs.build("urban")
    sourced = {name: list(entry["source_range"])
               for name, entry in registry.parameters().items()
               if entry.get("source_range")}
    out = stress.attainability(config, sourced,
                               calibration=doc["calibration"], n=8, seed=1,
                               regimes=("none", "recession"))
    assert set(out["sets"]) == {"all_widened", "hybrid"}
    for rows in out["sets"].values():
        assert rows["recession"]["shocks"]["events"] > 0
        assert rows["recession"]["recovery"]["shocked_paths"] > 0
        assert 0.0 <= rows["recession"]["dual_pass_100x"] <= 1.0
    assert set(out["delta"]["hybrid"]) == {"recession"}


def test_g10_scores_engine_volatility_on_a_clean_split():
    row = g10_volatility.run()
    assert row["status"] in ("pass", "fail")
    assert row["model"]["median_sd"] > 0.0
    band = row["observed"]["pooled"]
    assert band["p10"] < band["median"] < band["p90"]
    assert row["split"]["calibration"] == "train fold only"
    assert row["split"]["scoring"] == "test fold only"
    assert {item["countries"] for item in row["slices"]} == {
        "split:train", "split:test"}
    assert row["source_ids"]


def test_g10_is_registered_in_the_gate_set():
    assert len(GATES) == 10
    assert "g10_volatility" in [gate.__name__.rsplit(".", 1)[-1]
                                for gate in GATES]
