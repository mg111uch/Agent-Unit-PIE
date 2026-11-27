"""H05: fetchers, tier determinism and city-library acceptance checks."""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault import field_registry, tiers  # noqa: E402
from modules.data_vault.fetchers import base, census_ua, names, rbi_nsdp  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402


def _xlsx(path: Path, rows: list[list[str]]) -> Path:
    """Tiny inline-string workbook so the reader test needs no fixture binary."""
    def ref(col: int, row: int) -> str:
        label, n = "", col + 1
        while n:
            n, rem = divmod(n - 1, 26)
            label = chr(65 + rem) + label
        return f"{label}{row}"

    sheet_rows = []
    for r, row in enumerate(rows, 1):
        cells = "".join(
            f'<c r="{ref(c, r)}" t="inlineStr"><is><t>{v}</t></is></c>'
            for c, v in enumerate(row))
        sheet_rows.append(f'<row r="{r}">{cells}</row>')
    sheet = ('<?xml version="1.0"?><worksheet xmlns="http://schemas.'
             'openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
             + "".join(sheet_rows) + "</sheetData></worksheet>")
    workbook = ('<?xml version="1.0"?><workbook xmlns="http://schemas.'
                'openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://'
                'schemas.openxmlformats.org/officeDocument/2006/relationships">'
                '<sheets><sheet name="Data" sheetId="1" r:id="rId1"/></sheets>'
                '</workbook>')
    rels = ('<?xml version="1.0"?><Relationships xmlns="http://schemas.'
            'openxmlformats.org/package/2006/relationships"><Relationship Id='
            '"rId1" Type="worksheet" Target="worksheets/sheet1.xml"/>'
            '</Relationships>')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/workbook.xml", workbook)
        z.writestr("xl/_rels/workbook.xml.rels", rels)
        z.writestr("xl/worksheets/sheet1.xml", sheet)
    return path


def test_names_normalise_not_guess():
    assert names.slugify("Greater Mumbai UA") == "greater_mumbai"
    assert names.clean_label("Kanpur UA") == "Kanpur"
    assert names.state_key("NCT OF DELHI") == "delhi"
    assert names.parse_number("-") is None
    assert names.parse_number("1,23,456") == 123456


def test_census_ua_parse_uses_level_zero_and_district(tmp_path):
    path = _xlsx(tmp_path / "ua.xlsx", [
        ["ST Code", "DT Code", "SubDT Code", "Town Code", "UA Code", "UA Name",
         "Level", "Ward From", "Ward To", "No_HH", "TOT_P", "TOT_M", "TOT_F",
         "P_06", "M_06", "F_06", "P_SC", "M_SC", "F_SC", "P_ST", "M_ST",
         "F_ST", "P_LIT", "M_LIT", "F_LIT", "P_ILL", "M_ILL", "F_ILL",
         "TOT_WORK_P", "TOT_WORK_M", "TOT_WORK_F"],
        ["09", "000", "00000", "", "500100000", "Test UA", "0", "", "", "250",
         "1000", "520", "480", "100", "50", "50", "100", "50", "50", "10", "5",
         "5", "700", "400", "300", "300", "120", "180", "400", "300", "100"],
        ["09", "164", "00000", "8001", "500100100", " (a) Test (M Corp.)", "1",
         "1", "9", "200", "800", "420", "380", "80", "40", "40", "80", "40",
         "40", "8", "4", "4", "560", "320", "240", "240", "100", "140", "320",
         "240", "80"],
        ["09", "164", "00001", "8002", "500100101", "  (i) Test (M)", "2", "1",
         "9", "200", "800", "420", "380", "80", "40", "40", "80", "40", "40",
         "8", "4", "4", "560", "320", "240", "240", "100", "140", "320", "240",
         "80"],
        ["09", "157", "00000", "8003", "500100200", " (b) Other (CT)", "1", "1",
         "1", "50", "200", "100", "100", "20", "10", "10", "20", "10", "10",
         "2", "1", "1", "140", "80", "60", "60", "20", "40", "80", "60", "20"],
    ])
    cities = census_ua.parse(path)
    assert len(cities) == 1
    city = cities[0]
    assert city["city_id"] == "test_ua"
    assert city["population"] == 1000
    assert city["district_code"] == "164"
    assert city["constituents_reconcile"] is True


def test_tiers_are_deterministic_and_flag_ambiguity():
    rows = [
        {"city_id": "a", "population": 20_000_000, "nsdp_per_capita": 400_000, "density": 20_000},
        {"city_id": "b", "population": 10_000_000, "nsdp_per_capita": 300_000, "density": 10_000},
        {"city_id": "c", "population": 5_000_000, "nsdp_per_capita": 200_000, "density": 5_000},
        {"city_id": "d", "population": 2_000_000, "nsdp_per_capita": 120_000, "density": 2_000},
        {"city_id": "e", "population": 1_000_000, "nsdp_per_capita": 90_000, "density": 900},
        {"city_id": "f", "population": 500_000, "nsdp_per_capita": None, "density": 400},
    ]
    first = tiers.assign(rows)
    second = tiers.assign(rows)
    assert first == second
    assert first["seed"] == tiers.SEED
    assert set(first["cities"]["f"]["features_imputed"]) == {"nsdp_per_capita"}
    assert {row["tier"] for row in first["cities"].values()} <= set(tiers.TIER_NAMES)


def test_registry_declares_city_fields():
    registry = field_registry.build_registry()
    assert registry["version"] == field_registry.REGISTRY_VERSION
    for field in ("literacy_rate", "sex_ratio", "nsdp_per_capita", "sc_share"):
        assert field in registry["fields"]
        assert registry["fields"][field]["default_truth"] == "missing"


def test_rbi_parse_takes_latest_non_dash(tmp_path):
    html = """<html><body>
    <table><tr><td>State/Union Territory</td><td>2011-12</td><td>2012-13</td></tr>
    <tr><td>Delhi</td><td>1,85,001</td><td>2,05,568</td></tr></table>
    <table><tr><td>State/Union Territory</td><td>2023-24</td><td>2024-25</td></tr>
    <tr><td>Delhi</td><td>4,59,408</td><td>-</td></tr></table>
    </body></html>"""
    path = tmp_path / "rbi.html"
    path.write_text(html)
    parsed = rbi_nsdp.parse(path)
    assert parsed["delhi"]["value"] == 459408
    assert parsed["delhi"]["year"] == 2023


def test_offline_fetch_verifies_manifest(tmp_path):
    store = VaultStore(tmp_path / "vault")
    store.ensure()
    raw = tmp_path / "sample.xlsx"
    raw.write_bytes(b"not really xlsx")
    store.register_raw("sample_source", raw, retrieval_date="2026-11-10",
                       url="https://example.invalid/sample.xlsx")
    spec = base.SourceSpec("sample_source", "https://example.invalid/sample.xlsx",
                           "xlsx", "test")
    result = base.fetch(spec, store, tmp_path / "staging", offline=True)
    assert result["status"] == "ok"
    assert result["checksum_ok"] is True
    (store.root / store.source("sample_source")["raw_path"]).write_bytes(b"tampered")
    assert base.fetch(spec, store, tmp_path / "staging", offline=True)["status"] == \
        "checksum_mismatch"


def test_city_library_observations_are_provenanced():
    store = VaultStore(ROOT / "data" / "vault")
    library = store.root / "cities.json"
    if not library.is_file():
        pytest.skip("run scripts/vault/fetch_cities.py to build cities.json")
    payload = json.loads(library.read_text())
    assert payload["count"] == 20
    sources = {e["source_id"] for e in store.manifest().get("sources") or []}
    for city in payload["cities"]:
        rows = store.observations(city["city_id"])
        assert rows, city["city_id"]
        for obs in rows:
            assert obs.source_id in sources
            assert obs.provenance.truth.value != "missing"
    for source in ("census_ua_pca", "census_a01", "rbi_nsdp_table19"):
        assert store.verify_source(source)["ok"] is True
    # H02 entries stay untouched and different from the UA-scoped ids.
    assert store.latest("city_delhi", "population").source_id == "adapter_delhi"
    assert store.latest("city_kanpur", "population").source_id == "adapter_kanpur"
