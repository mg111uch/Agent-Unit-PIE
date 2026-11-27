"""H12: rolling backcast, held-out tiers, reproducibility and cycle logic."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.store import VaultStore  # noqa: E402
from modules.model_discovery import (backcast, cycle, holdout,  # noqa: E402
                                     reproducibility)


@pytest.fixture(autouse=True)
def _real_data_root(monkeypatch):
    """Other tests point PIE_DATA_ROOT at a temporary tree; use the repo data."""
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


def test_backcast_is_deterministic_and_keeps_missing_years_absent():
    store = VaultStore(ROOT / "data" / "vault")
    first = backcast.run(store=store)
    second = backcast.run(store=store)
    assert first["summary"] == second["summary"]
    population = first["fields"]["population"]
    points = [p for seg in population["segments"] for c in seg["cutoffs"]
              for p in c["points"]]
    assert points and all(p["observed"] not in (0, None) for p in points)
    years = {p["year"] for p in points}
    assert 1981 not in years and 1982 not in years  # training years only
    assert first["summary"]["scored_points"] > 0


def test_backcast_marks_the_population_cutoff_as_a_failure():
    report = backcast.run(fields=("population",))
    failures = backcast.failures(report)
    assert any(f["field"] == "population" for f in failures)
    assert all(f["error"]["mape"] is not None for f in failures)


def test_holdout_has_per_tier_errors_and_refuses_thin_links():
    report = holdout.run()
    assert report["fitted_links"]["firms_per_1000"]["loco_status"] == "refused"
    tiers = set()
    for entry in report["outcome_links"].values():
        if entry["loco_status"] == "ok":
            tiers.update(entry["per_tier"])
    assert {"tier_1", "tier_2", "tier_3"} <= tiers


def test_cycle_compares_forms_without_writing_state():
    report = backcast.run(fields=("population",))
    ctx = {"backcast": report}
    ctx["build"] = cycle.build(ctx)
    ctx["simulate"] = cycle.simulate(ctx)
    compared = cycle.compare(ctx)
    assert compared["best"]["form"] in cycle.CANDIDATE_FORMS
    assert compared["beats_incumbent"] is True
    assert compared["failures"]


def test_reproducibility_compare_detects_a_changed_number():
    same = reproducibility.compare({"a": 1.0, "b": [2.0]},
                                   {"a": 1.0, "b": [2.0]})
    assert same["identical"] and same["mismatches"] == []
    changed = reproducibility.compare({"a": 1.0}, {"a": 1.1})
    assert not changed["identical"]
    assert changed["mismatches"][0]["key"] == "a"


def test_stored_run_repeats_and_regrades():
    report = reproducibility.check(reproducibility.DEFAULT_RUN)
    assert report["passed"] is True
    assert report["rerun"]["comparison"]["compared"] >= 6
    assert report["regrade"]["claim_strength"] == ["MECHANISTIC_SCENARIO"]
