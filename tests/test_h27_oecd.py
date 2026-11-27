"""H27 guards: the OECD FUA fetcher refuses bad bytes and applies UNIT_MULT.

Run: conda run -n myenv pytest tests/test_h27_oecd.py -q
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.fetchers import oecd_fua  # noqa: E402

HEADER = ("STRUCTURE,REF_AREA,Reference area,MEASURE,Measure,Unit of measure,"
          "TIME_PERIOD,OBS_VALUE,OBS_STATUS,UNIT_MULT")


def test_validator_rejects_an_html_response(tmp_path):
    path = tmp_path / "page.csv"
    path.write_text("<html><body>403 Forbidden</body></html>")
    with pytest.raises(ValueError, match="HTML"):
        oecd_fua._csv_check(path)


def test_validator_rejects_a_short_export(tmp_path):
    path = tmp_path / "short.csv"
    path.write_text(HEADER + "\nDATA,FRA001F,Paris,GDP,x,US dollars, PPP converted,"
                    "2020,1,A,6\n")
    with pytest.raises(ValueError, match="data rows"):
        oecd_fua._csv_check(path)


def test_parse_keeps_the_raw_value_and_applies_the_multiplier(tmp_path):
    path = tmp_path / "ok.csv"
    path.write_text(HEADER + "\n"
                    "DATA,AT001F,Wien,GDP,x,\"US dollars, PPP converted\",2016,"
                    "186683,A,6\n"
                    "DATA,AT001F,Wien,EMPW,x,Persons,2016,900,A,0\n")
    doc = oecd_fua.parse(path)
    assert doc["n"] == 2 and doc["n_areas"] == 1
    gdp = next(r for r in doc["rows"] if r["measure"] == "GDP")
    assert gdp["value"] == pytest.approx(186683)
    assert gdp["level"] == pytest.approx(1.86683e11)
    assert gdp["measure_label"] == "Gross domestic product"
    assert doc["measures"] == {"GDP": 1, "EMPW": 1}
