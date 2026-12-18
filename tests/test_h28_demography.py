"""H28: cohort identities, legacy reproduction, mechanisms, G11, v3.

    conda run -n myenv python -m pytest tests/test_h28_demography.py -q
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.slow  # H80: restored to slow tier (weekly cadence, never only in legacy)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import packs  # noqa: E402
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel  # noqa: E402
from modules.simulators.popula_dyn.ext.demography import (  # noqa: E402
    cohort, data, fertility, sustainability)
from modules.simulators.popula_dyn.ext.gates import (  # noqa: E402
    GATES, g11_age_structure)


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


def test_cohort_identity_closes():
    state = cohort.shares_from(np.array([1e6, 2e6]), cohort.DEFAULT_SHARES)
    nxt, flows = cohort.project(
        state, births=np.array([9000.0, 20000.0]),
        deaths=np.array([7000.0, 14000.0]),
        migrants=np.array([500.0, -1000.0]),
        life_expectancy=np.array([75.0, 70.0]))
    residual = cohort.identity_residual(state, flows, nxt)
    assert np.all(state.sum(axis=1) > 0)
    assert np.all(np.abs(residual) < 1e-6)


def test_cohort_engine_identity_after_full_run():
    cfg, params = packs.build("urban")
    cfg["horizon_years"], cfg["record_every_years"] = 20, 20
    cfg["scenarios"] = 1
    cfg["population"]["demography_mode"] = "cohort"
    out = AggregateModel(cfg, params).run()
    residual = out["population_decomposition"]["cohort_identity_residual"]
    assert np.all(np.abs(residual) <= 1e-4)
    assert out["dependency_ratio_trajectory"].shape[-1] == len(
        out["record_years"])


def test_legacy_scalar_mode_is_unchanged():
    cfg, params = packs.build("urban", defaults="legacy")
    cfg["horizon_years"], cfg["record_every_years"] = 50, 50
    cfg["scenarios"] = 1
    out = AggregateModel(cfg, params).run()
    assert abs(float(out["final_multiple"][0]) - 2.5516) <= 5e-4
    assert out["sustainability_v3"] is None
    assert out["population_decomposition"]["net_migration"] is None


def test_fertility_mechanisms_have_out_of_sample_scores():
    raw = data.panel()
    parts = data.split_panel(raw, years=data.FIT_WINDOW)
    train = fertility.enrich(parts["train"])
    test = fertility.enrich(parts["test"])
    fitted = fertility.fit(train, test)
    assert fitted["mechanisms"]["social_withdrawal"]["status"] == "unavailable"
    for name in ("demographic_transition", "density_stress", "role_status"):
        assert fitted["mechanisms"][name]["incremental_test_r2"] > 0
    selected = fertility.select(fitted)
    inactive = [r["name"] for r in selected["inactive"]]
    assert "social_withdrawal" in inactive
    assert "role_status" in inactive  # own coefficient has the wrong sign
    assert "density_stress" in selected["active"]


def test_sustainability_v3_collapse_case():
    case = sustainability.collapse_case()
    assert case["declined"] and case["triggered"]
    bounds = sustainability.observed_bounds(data.panel())
    assert bounds["years_below_replacement"]["p90"] >= \
        bounds["years_below_replacement"]["p50"]


def test_g11_registered_with_slices_and_split():
    names = [g.__name__.rsplit(".", 1)[-1] for g in GATES]
    assert names[-1] == "g11_age_structure"
    row = g11_age_structure.run()
    assert row["name"] == "G11" and row["status"] in ("pass", "fail",
                                                      "unavailable")
    assert row["slices"] and all(s["source_id"] == "wpp_2024"
                                 for s in row["slices"])
    assert row["split"]["by"] == "country_hash"


def test_wpp_panel_age_structure_fetched():
    # H68: WPP age5 shares fetched into the vault (derived JSON present);
    # the compact panel itself still carries no shares (see availability).
    rows = data.panel()
    cov = data.coverage(rows)
    assert cov["source_id"] == "wpp_2024" and cov["age_structure"] is True
    assert data.age_shares()
    assert data.availability(rows)["age_structure_gap"] == \
        "h27_wpp_age_structure"
