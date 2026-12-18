"""H32 guards: flag parity, adapter binding, protocol and registry status.

    conda run -n myenv python -m pytest tests/test_h32_extensions.py -q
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

from modules.simulators.popula_dyn.ext import registry  # noqa: E402
from modules.simulators.popula_dyn.ext.core_v2 import (  # noqa: E402
    extensions, model)


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


def _cfg(horizon=20):
    return model.build_config("IND", 1970, horizon=horizon,
                              record_every=horizon, scenarios=1)


def _doc(name):
    path = ROOT / "data" / "reports" / name
    return json.loads(path.read_text()) if path.is_file() else {}


def test_all_flags_off_reproduce_h31_core_exactly():
    base = model.run(_cfg())
    assert not extensions.enabled(_cfg())
    assert "extension_effects" not in base
    assert float(base["final_multiple"][0]) == pytest.approx(2.1921, abs=0.01)


def test_adoption_zero_is_an_exact_no_op():
    cfg = _cfg()
    base = model.run(cfg)
    zero = model.run(extensions.config_with(cfg, "adoption", adoption=0.0))
    for key in ("output_trajectory", "population_trajectory",
                "final_multiple", "extension_effects"):
        if key == "extension_effects":
            assert zero[key]["adoption"]["no_op"] is True
        else:
            assert np.array_equal(base[key], zero[key])


def test_energy_adapter_binds_when_build_rate_is_low():
    cfg = _cfg(50)
    base = model.run(cfg)
    scenario_start = float(cfg["initial_demand"]) * 0.01
    tight = model.run(extensions.config_with(
        cfg, "energy", energy_build_rate=0.02, start_energy=scenario_start))
    effect = tight["extension_effects"]["energy"]
    assert effect["binding_years"] > 0
    assert np.all(tight["output_trajectory"] <= base["output_trajectory"] + 1e-9)
    assert "declared_guard" in effect


def test_materials_start_stock_is_derived_not_observed():
    out = model.run(extensions.config_with(
        _cfg(20), "materials", materials_reserve=1e6))
    effect = out["extension_effects"]["materials"]
    assert effect["start_stock"] == "derived (not observed)"
    assert np.isfinite(out["final_multiple"]).all()


def test_order_is_fixed_and_scenario_layer_is_last():
    assert extensions.ORDER == ("energy", "materials", "learning", "satiation",
                                "shocks", "governance")
    assert extensions.SCENARIO == "adoption"
    assert "observed_comparator" in extensions.SPECS["adoption"]


def test_protocol_margins_are_stored_before_results():
    text = (ROOT / "system_devpt_reports" / "sim_twn" / "h32_protocol.md").read_text()
    for token in ("0.3839", "0.10", "<= 30", "governance"):
        assert token in text


def test_registry_records_decisions_and_unsourced_scenario_params():
    doc = registry.load()
    block = doc.get("h32_extensions") or {}
    statuses = block.get("status") or {}
    assert set(statuses) == set(extensions.ORDER)
    assert all(v in ("admitted", "rejected") for v in statuses.values())
    for name in ("adoption", "engel_saturation"):
        assert block["parameters"][name]["source"] == "unsourced"


def test_report_has_one_decision_per_candidate_in_order():
    doc = _doc("h32_extensions.json")
    assert [r["id"] for r in doc["candidates"]] == list(extensions.ORDER)
    assert all(r["decision"] in ("admitted", "rejected")
               for r in doc["candidates"])
