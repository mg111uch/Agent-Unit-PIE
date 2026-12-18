"""H21 guards: unit anchors, data-use ledger, observed init, sourced defaults.

Run: conda run -n myenv pytest tests/test_h21_foundation.py -q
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


from modules.simulators.popula_dyn.ext import (initialize, packs,  # noqa: E402
                                               registry)
from modules.simulators.popula_dyn.ext.anchoring import anchors  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import (framework,  # noqa: E402
                                                    ledger, splits)


# --- unit anchors -----------------------------------------------------

def test_every_state_variable_has_a_declared_anchor():
    report = anchors.audit()
    assert set(report["variables"]) >= {"output", "capital", "energy",
                                        "materials", "population"}
    assert report["unsourced"] == ["materials"]


def test_comparison_without_anchor_refuses():
    with pytest.raises(anchors.UnitAnchorError):
        anchors.to_real("materials", 1.0)
    with pytest.raises(anchors.UnitAnchorError):
        anchors.require(["materials"])
    with pytest.raises(anchors.UnitAnchorError):
        anchors.entry("not_a_variable")


def test_sourced_anchor_round_trips_and_is_used_by_a_gate():
    assert anchors.to_real("output", 89903.0) == pytest.approx(89903.0)
    assert anchors.to_index("capital", 316330.0) == pytest.approx(316330.0)
    row = framework.result("X", "x", "pass", source_ids=["s"], metric="m",
                           units=("output", "capital"))
    assert row["units"]["output"].startswith("million 2017 US$")
    with pytest.raises(anchors.UnitAnchorError):
        framework.result("Y", "y", "pass", source_ids=["s"], metric="m",
                         units=("materials",))


def test_income_signal_replaces_the_hidden_index_constant():
    entry = registry.entry("income_reference")
    assert entry["unit"].startswith("million 2017 US$")
    assert 0.01 < entry["default"] < 0.03
    signal = anchors.income_signal(0.00536, entry["default"])
    assert 0.1 < float(signal) < 1.0


# --- data-use ledger --------------------------------------------------

def _gate(name="GX", variable="csh_i", years=(2020, 2023), status="pass"):
    return framework.result(
        name, name, status, source_ids=["pwt_110"], metric="m",
        slices=[{"source_id": "pwt_110", "variable": variable,
                 "years": list(years), "countries": "split:test"}])


def test_ledger_flags_a_slice_used_by_sourcing_and_a_gate():
    doc = ledger.build([_gate(years=(2020, 2023))])
    assert doc["overlaps"], "a gate on the sourcing window must be flagged"
    assert any("capital_reinvest_rate" in p for p in ledger.check(doc))


def test_ledger_accepts_disjoint_years_and_requires_declared_slices():
    clean = ledger.build([_gate(variable="csh_i", years=(1990, 1999))])
    assert clean["overlaps"] == []
    assert ledger.check(clean) == []
    undeclared = ledger.build([framework.result(
        "GZ", "z", "pass", source_ids=["s"], metric="m")])
    assert undeclared["undeclared_gates"] == ["GZ"]
    assert any("declares no slices" in p for p in ledger.check(undeclared))


@pytest.mark.slow
def test_live_gate_ledger_is_clean():
    from modules.simulators.popula_dyn.ext.gates import run_all
    report = run_all()
    assert report["ledger"]["overlaps"] == 0
    assert report["ledger"]["problems"] == []
    assert report["ledger"]["sourcing_slices"] == len(
        ledger.sourcing_slices())


def test_splits_are_deterministic_and_hold_out_a_fold():
    codes = ["IND", "USA", "BRA", "NGA", "FRA", "JPN", "KEN"]
    first = splits.country_split(codes)
    assert first == splits.country_split(list(reversed(codes)))
    assert first["n_test"] + first["n_train"] == len(codes)
    assert not set(first["test"]) & set(first["train"])
    held = splits.latest_held_out(range(2000, 2025), ((2020, 2024),))
    assert held["year"] == 2019


# --- observed initialization ------------------------------------------

def test_city_init_is_observed_or_derived_and_never_zero_filled():
    report = initialize.init_from_vault("delhi_ua", 2011)
    assert report["refused"] is False
    variables = report["variables"]
    assert variables["population"]["truth"] == "observed"
    assert variables["capital"]["truth"] == "derived"
    assert variables["materials"]["value"] is None
    ratio = variables["capital"]["value"] / variables["output"]["value"]
    assert 2.0 < ratio < 5.0  # observed national K/Y
    assert "pwt_110" in initialize.manifest_ids(report)


def test_country_init_and_missing_start_variable_refusal():
    country = initialize.init_from_vault("IND", 2011)
    assert country["scope"] == "country"
    assert country["variables"]["output"]["truth"] == "observed"
    missing = initialize.init_from_vault("delhi_ua", 1800)
    assert missing["refused"] is True
    assert set(missing["refuse_reasons"]) == {"population", "output", "capital"}


def test_apply_initial_and_first_year_jump_bound():
    report = initialize.init_from_vault("delhi_ua", 2011)
    cfg = initialize.apply_initial(packs.build("urban")[0], report)
    assert cfg["initial_demand"] == pytest.approx(
        report["variables"]["output"]["value"])
    diag = initialize.transient_diagnostic(cfg)
    assert set(diag["anchored_state"]) == {"demand", "capital", "energy",
                                          "population"}
    assert diag["pass"] is True
    assert diag["worst_abs"] <= initialize.JUMP_BOUND


# --- sourced defaults -------------------------------------------------

def test_defaults_sit_inside_their_sourced_range_and_legacy_is_kept():
    rows = registry.parameters()
    checked = 0
    for name, entry in rows.items():
        if entry.get("default") is None:
            continue
        low, high = entry.get("source_range") or entry.get("range")
        assert low <= entry["default"] <= high, name
        assert entry.get("legacy_default") is not None, name
        checked += 1
    assert checked >= 20


def test_legacy_pins_reproduce_the_pre_h21_run():
    from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
    cfg, params = packs.build("urban", defaults="legacy")
    assert cfg["meta"]["units"] == "index"
    legacy = float(AggregateModel(cfg, params).run()["final_multiple"][0])
    assert legacy == pytest.approx(2.5516, abs=5e-4)
    sourced_cfg, sourced_params = packs.build("urban")
    sourced = float(AggregateModel(sourced_cfg, sourced_params).run()
                    ["final_multiple"][0])
    assert sourced != pytest.approx(legacy, abs=1e-3)
