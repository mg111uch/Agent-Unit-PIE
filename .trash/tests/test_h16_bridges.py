"""H16 bridge guards: tier mapping, sample scope, no ledger writes, SIM hints."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common.provenance import Provenance, Scope, TruthTier  # noqa: E402
from modules.data_vault import api  # noqa: E402
from modules.data_vault.adapters import (  # noqa: E402
    ff_industrial_ingest, ff_sensor_ingest)
from modules.data_vault.schema import Observation  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402
from modules.economy import (  # noqa: E402
    fiscal_bridge, ledger, objects, sim_hints, twin_bridge_ext)

FIXTURES = ROOT / "tests" / "fixtures"
SENSOR = FIXTURES / "ff_sensor_export_sample.json"
BUSINESS = FIXTURES / "ff_business_export_sample.json"


def _vault(tmp_path: Path) -> VaultStore:
    return VaultStore(tmp_path)


def _obs(city: str, field: str, value: float, truth: TruthTier,
         scope: Scope = Scope.CITY, source: str = "test") -> Observation:
    prov = Provenance(value=value, source=source, truth=truth, confidence=0.8,
                      scope=scope,
                      usable_as_anchor=truth in (TruthTier.OBSERVED,
                                                 TruthTier.DERIVED))
    return Observation(city_id=city, field=field, value=value, unit="",
                       year=2026, scope=scope, provenance=prov,
                       source_id=f"fixture_{field}")


def test_sample_scope_never_anchors():
    assert Scope.SAMPLE.value == "sample"
    prov = Provenance(value=1.0, source="ff", truth=TruthTier.OBSERVED,
                      confidence=0.9, scope=Scope.SAMPLE,
                      usable_as_anchor=False)
    obs = Observation(city_id="kanpur_ua", field="power_supply_hours",
                      value=1.0, unit="h", year=2026, scope=Scope.SAMPLE,
                      provenance=prov, source_id="ff_1")
    assert obs.usable_as_anchor is False


def test_sensor_ingest_tier_mapping_and_idempotence(tmp_path):
    vault = _vault(tmp_path)
    report = ff_sensor_ingest.ingest_sensor_export(
        SENSOR, city_id="kanpur_ua", region="Kanpur", store=vault)
    assert report["written"] == 3 and report["duplicates"] == 0
    assert report["tiers"] == {"observed": 1, "placeholder": 2}
    assert report["out_of_region"] == 1
    assert report["unknown_metric"] == 1
    assert report["missing_value"] == 1
    assert report["self_or_claimed_confirmations"] >= 1
    assert report["coverage"] == pytest.approx(5 / 40, abs=1e-4)
    assert report["not_anchor"] is True

    confirmed = api.series("kanpur_ua", "power_supply_hours", root=tmp_path)
    assert sorted(r["provenance"]["truth"] for r in confirmed) == [
        "observed", "placeholder"]
    assert all(r["provenance"]["scope"] == "sample" for r in confirmed)
    assert all(r["provenance"]["usable_as_anchor"] is False
               for r in confirmed)
    assert all("scope_not_allowed" not in (r.get("quality") or {}).get("flags", [])
               for r in confirmed)
    unconfirmed = api.get("kanpur_ua", "water_supply_mld", root=tmp_path)
    assert unconfirmed["provenance"]["truth"] == "placeholder"

    again = ff_sensor_ingest.ingest_sensor_export(
        SENSOR, city_id="kanpur_ua", region="Kanpur", store=vault)
    assert again["written"] == 0 and again["duplicates"] == 3


def test_industrial_ingest_aggregates_without_touching_anchor(tmp_path):
    vault = _vault(tmp_path)
    agg = ff_industrial_ingest.aggregate_businesses(
        json.loads(BUSINESS.read_text())["businesses"][:2])
    assert agg["network_firms_sample"] == 2
    assert agg["network_headcount_sample"] == 20
    assert agg["network_offers_sample"] == 1
    assert agg["network_shifts_sample"] == 1.5
    assert agg["network_capacity_share_sample"] == 1.0
    assert agg["verified_all"] is False

    report = ff_industrial_ingest.ingest_business_export(
        BUSINESS, city_id="kanpur_ua", region="Kanpur", store=vault)
    assert report["written"] == 5
    assert report["truth"] == "placeholder"
    assert report["coverage"] == pytest.approx(0.4)
    assert report["industrial_units_touched"] is False
    assert api.get("kanpur_ua", "industrial_units", root=tmp_path) is None
    row = api.get("kanpur_ua", "network_headcount_sample", root=tmp_path)
    assert row["value"] == 20 and row["provenance"]["scope"] == "sample"


def test_twin_start_state_filters_tiers(tmp_path):
    vault = _vault(tmp_path)
    vault.append(_obs("kanpur_ua", "population", 3_000_000, TruthTier.OBSERVED))
    vault.append(_obs("kanpur_ua", "industrial_units", 900, TruthTier.DERIVED))
    vault.append(_obs("kanpur_ua", "road_km", 3000, TruthTier.IMPUTED))
    vault.append(_obs("kanpur_ua", "municipal_budget_cr", 120, TruthTier.PLACEHOLDER))
    state = twin_bridge_ext.twin_to_ext_params(
        "kanpur_ua", root=tmp_path, model_population=1e6)
    cs = state["city_state"]
    assert cs["population"] == 3_000_000 and cs["scale"] == 3.0
    assert cs["population_truth"] == "observed"
    assert cs["fields"] == {"industrial_units": 900}
    assert [p["field"] for p in state["priors"]] == ["road_km"]
    assert {e["field"] for e in state["excluded"]} == {"municipal_budget_cr"}
    assert {"model_version", "data_manifest_version"} <= set(cs["stamps"])


def test_ext_outcome_stamps_event():
    class FakeTwin:
        def __init__(self):
            self.events, self.economy = [], {}

        def add_timeline_event(self, event):
            self.events.append(event)

        def update_economy(self, update):
            self.economy.update(update)

    twin = FakeTwin()
    out = twin_bridge_ext.record_ext_outcome(
        twin, {"name": "balanced", "society": {"wealth_total": 10,
                                               "food_security": 0.8}})
    assert out["event"]["tier"] == "MECHANISTIC_SCENARIO"
    assert out["event"]["stamps"]["model_version"] is None
    assert "model_version" in out["event"]["stamps"]["missing"]
    assert twin.events and twin.economy["gdp"] == 10


def test_fiscal_bridge_writes_only_fiscal_runs(tmp_path):
    db = tmp_path / "economy.db"
    record = {"run_id": "gov-test", "policy_id": "planner", "cost": 10.0,
              "benefit": 2.0, "welfare": 0.5, "passed": True,
              "code_version": "gov-h15-v1"}
    assert fiscal_bridge.record_evaluation(record, db_path=str(db)) == "gov-test"
    fiscal_bridge.record_evaluation(record, db_path=str(db))
    rows = fiscal_bridge.query_evaluations(db_path=str(db))
    assert len(rows) == 1 and rows[0]["scenario"] is True
    assert rows[0]["source"] == fiscal_bridge.SOURCE
    con = ledger.connect(str(db))
    try:
        assert con.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 0
        assert con.execute("SELECT COUNT(*) FROM fiscal_runs").fetchone()[0] == 1
    finally:
        con.close()


def test_sim_hints_cap_verdict_at_watch():
    opp = objects.make_opportunity(
        "p", "c", price=1000, cost=100, startup_cost=10,
        time_to_revenue="7d", moonshot_relevance=1.0, scalability=1.0,
        adjacency=1.0)
    from modules.economy import scoring
    assert scoring.score_opportunity(opp)["verdict"] == "PASS"
    hints = sim_hints.hints_from_result(
        {"binder_names": ["materials"], "binder_sequence": [[0, 1]],
         "structural_gaps": ["finance"]}, city_id="kanpur_ua")
    out = sim_hints.score_with_hints(opp, hints=hints)
    assert out["verdict"] == "WATCH"
    assert out["evidence"]["evidence_count"] == 0
    assert {h["kind"] for h in out["sim_hints"]} == {"binder", "gap"}
    assert out["hint_effect"] == "prior_only"


def test_new_bridges_have_no_ff_or_ledger_write_path():
    files = [ROOT / "codebase" / "modules" / "economy" / name for name in
             ("twin_bridge_ext.py", "fiscal_bridge.py", "sim_hints.py")]
    files += sorted((ROOT / "codebase" / "modules" / "data_vault" /
                     "adapters").glob("*.py"))
    bad = ("localhost", "127.0.0.1", "http://", "https://", ".pie_operator",
           ".sender_identity", "market.db", "INSERT INTO transactions")
    for path in files:
        text = path.read_text()
        for marker in bad:
            assert marker not in text, f"{marker} in {path.name}"
