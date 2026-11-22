"""H06: pooled imputation, LOO gating and the anchor guard."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common.provenance import TruthTier  # noqa: E402
from modules.data_vault import anchor_guard, impute  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402


def _field(value, truth="observed", **extra):
    return {"value": value, "truth": truth, "source": "test", **extra}


def test_anchor_guard_rejects_non_anchor_tiers():
    anchor_guard.assert_anchorable({"population": _field(1000)})
    result = anchor_guard.from_fields({
        "population": _field(1000),
        "industrial_units": _field(10),
        "municipal_budget_cr": _field(100),
    })
    assert result["params"]["initial_pop"] == 400
    for truth in ("imputed", "placeholder", "missing"):
        with pytest.raises(anchor_guard.AnchorError):
            anchor_guard.assert_anchorable({"population": _field(1000, truth)})
    with pytest.raises(anchor_guard.AnchorError):
        anchor_guard.assert_anchorable({"population": 1000})
    with pytest.raises(anchor_guard.AnchorError):
        anchor_guard.assert_anchorable(
            {"population": _field(1000, usable_as_anchor=False)})


def test_imputation_report_gates_and_intervals():
    store = VaultStore(ROOT / "data" / "vault")
    report = impute.run(store, write=False)
    fields = report["fields"]
    assert fields["road_km"]["status"] == "rejected"
    assert fields["municipal_budget_cr"]["status"] == "rejected"
    assert fields["st_share"]["status"] == "rejected"
    assert fields["air_quality_pm25"]["status"] == "ineligible"
    accepted = {name: row for name, row in fields.items()
                if row["status"] == "accepted"}
    assert accepted
    for name, row in accepted.items():
        assert row["donors"] >= impute.MIN_DONORS
        assert row["loo"]["mape"] <= impute.MAX_MAPE
        assert row["loo"]["coverage"] >= impute.MIN_COVERAGE
        assert row["loo_by_tier"]
        for fill in row["filled"]:
            low, high = fill["interval"]
            assert fill["value"] is not None
            assert low <= fill["value"] <= high
    assert report["kanpur_backmap"]["status"] == "refused"


def test_loo_is_deterministic():
    store = VaultStore(ROOT / "data" / "vault")
    first = impute.run(store, write=False)
    second = impute.run(store, write=False)
    assert first["fields"] == second["fields"]
    assert first["kanpur_backmap"] == second["kanpur_backmap"]


def test_written_imputations_are_not_anchors():
    store = VaultStore(ROOT / "data" / "vault")
    path = store.root / "imputation_report.json"
    if not path.is_file():
        pytest.skip("run scripts/vault/impute_report.py --write first")
    report = json.loads(path.read_text())
    count = 0
    for field, row in report["fields"].items():
        for fill in row.get("filled") or []:
            obs = store.latest(fill["city_id"], field)
            assert obs is not None
            assert obs.provenance.truth is TruthTier.IMPUTED
            assert obs.provenance.usable_as_anchor is False
            assert obs.provenance.interval is not None
            assert obs.provenance.interval[0] <= obs.value <= obs.provenance.interval[1]
            count += 1
    assert count > 0
    assert store.manifest_version() is not None
    assert store.verify_source(impute.VERSION)["ok"] is True


def test_h02_core_rows_remain_observed():
    store = VaultStore(ROOT / "data" / "vault")
    for city, source in (("city_delhi", "adapter_delhi"),
                         ("city_kanpur", "adapter_kanpur")):
        obs = store.latest(city, "population")
        assert obs is not None and obs.source_id == source
        assert obs.provenance.truth is TruthTier.OBSERVED
