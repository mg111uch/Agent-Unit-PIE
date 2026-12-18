"""H74: twin coverage after ingestion, VoI ranking, provenance rows,
calibration anchors unchanged (data-only attribution), adapters untouched."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "scripts/sim/twins"))

import twin_coverage as tc  # noqa: E402
from modules.digital_twins import city_adapters, city_series  # noqa: E402
from modules.simulators.popula_dyn.core.calibration import from_fields  # noqa: E402

SERIES = ROOT / "data/twins/series"


def _states():
    return tc.build_states(SERIES)


def test_coverage_after_ingestion():
    table = _states()["table"]
    assert table["cities"]["kanpur"]["observed"] == 4
    assert table["cities"]["kanpur"]["missing"] == 1
    assert table["cities"]["delhi"]["observed"] == 5
    assert table["cities"]["delhi"]["placeholder"] == 4
    assert (table["total_observed"], table["total_placeholder"],
            table["total_missing"]) == (9, 9, 2)
    assert table["cities"]["kanpur"]["by_field"]["road_km"] == "missing"
    assert table["cities"]["delhi"]["by_field"]["power_supply_hours"] == "missing"


def test_ingested_rows_provenance_and_tier():
    states = _states()["states"]
    w = states["delhi"]["fields"]["water_supply_mld"]
    assert w["value"] == 4540 and w["truth"] == "THIRD_PARTY_VERIFIED"
    assert w["confidence"] == 0.8 and w["quality"] == "observed"
    assert w["source"] == "delhi_economic_survey_2023_24"
    p = states["kanpur"]["fields"]["power_supply_hours"]
    # H78 tier audit: single-period press figure is reported, not verified;
    # confidence 0.8 -> 0.4 (effective via twin_coverage row metadata overlay).
    assert p["value"] == 23.26 and p["truth"] == "THIRD_PARTY_REPORTED"
    assert p["confidence"] == 0.4 and "heatwave" in p["note"]


def test_calibration_anchors_unchanged_no_tuning():
    states = _states()["states"]
    k = from_fields(states["kanpur"]["fields"])
    d = from_fields(states["delhi"]["fields"])
    assert k["params"]["firms_per_1000"] == 10.033
    assert k["missing"] == ["road_km"]
    assert d["params"]["road_capacity"] == 0.886
    assert d["missing"] == []


def test_adapters_untouched_placeholders_intact():
    # 74-8 behavioural evidence: placeholder values in untouched fields
    # are exactly the adapter originals (no digital_twins/ edits).
    assert city_adapters.kanpur_fields()["employment_rate"]["value"] == 0.52
    assert city_adapters.kanpur_fields()["water_supply_mld"]["value"] == 420
    assert city_adapters.delhi_fields()["air_quality_pm25"]["value"] == 140
    assert city_adapters.delhi_fields()["employment_rate"]["value"] == 0.55


def test_bad_rows_rejected():
    assert not city_series.validate_row(
        {"field": "water_supply_mld", "value": 1, "source": "x"})["ok"]  # no year/license
    assert not city_series.validate_row(
        {"field": "nope", "value": 1, "source": "x", "year": 2024,
         "license": "govt-open"})["ok"]
    assert city_series.validate_row(
        {"field": "water_supply_mld", "value": 4540, "source": "s",
         "year": 2023, "license": "govt-open"})["ok"]


def test_voi_ranking_shape():
    v = json.loads((ROOT / "data/twins/voi_ranking.json").read_text())
    rows = v["ranking"]
    assert len(rows) == 13  # 10 placeholder instances + 3 missing (pre-ingestion snapshot)
    assert rows[0]["city"] == "kanpur" and rows[0]["field"] == "road_km"
    assert rows[0]["score"] == 8
    for r in rows:
        assert r["score"] == (r["calibration_linkage"] + r["gate_linkage"]
                              + r["policy_linkage"] + r["missingness_bonus"])


def test_manifest_records_h74():
    m = json.loads((SERIES / "manifest.json").read_text())
    assert m["h74_rechecked"] == "2026-12-13"
    assert "kanpur.power_supply_hours" in m["h74_resolved"]
    checked = m["cities"]["kanpur"]["road_km"]["checked"]
    assert any("UP DES" in c["source"] for c in checked)
    sources = m["cities"]["delhi"]["power_supply_hours"]["checked"]
    assert any("DERC Aug 2024" in c["source"] for c in sources)
