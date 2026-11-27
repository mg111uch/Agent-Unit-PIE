"""H11: Delhi series parsers (no network, no large PDF fixtures)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.fetchers import delhi_series  # noqa: E402

POP = """
TABLE 12.2POPULATIONS AND DECENNIAL GROWTH
 Year    Urban    Rural    Total    Urban%  Rural%  Total%
1981    5768200  452206   6220406  58.16   8.01    53.00
1991    8471625  949019   9420644  46.87   109.86  51.45
Source: Population Census 1901 to 2011
"""

DEC = """
TABLE 12.1 POPULATION CHARACTERISTICS
SL. NO. ITEM 1981 1991 2001 2011
1. Total Population 6220406 9420644 13850507 16787941
3. Density of Population 4194 6352 9340 11320
7. Sex Ratio 808 827 821 868
9. SC Population 1121643 1794836 2343255 2812309
10.(a) Literacy 61.54% 75.29% 81.67% 86.2%
11.(a) Main Workers 31.94% 31.51% 31.17% 31.6%
 (b) Marginal Workers 0.25% 0.13% 1.64% 1.7%
Source: Population Census 1981 to 2011
"""

SDP = "New Series: 2011-12\n" + "\n".join([
    " GSDP/GDP$ DELHI " + " ".join(str(1000 + i) for i in range(15)),
    " NSDP/NDP$ DELHI " + " ".join(str(900 + i) for i in range(15)),
    " PER CAPITA DELHI " + " ".join(str(100 + i) for i in range(15)),
    " Population (in '00) " + " ".join("10" for _ in range(15)),
])

SURVEY = "\n".join([
    "S.No. INDUSTRY 1993-94 1994-95 1995-96 1996-97 1997-98 1998-99 "
    "1999-00 2000-01 2001-02 2002-03",
    "NET STATE DOMESTIC PRODUCT (A+B+C) 1000 1100 1200 1300 1400 1500 "
    "1600 1700 1800 1900",
    "Population (in lakh) 100 101 102 103 104 105 106 107 108 109",
    "PER CAPITA INCOME ( Rs.) 10 11 12 13 14 15 16 17 18 19",
])


def test_population_rows():
    rows = delhi_series.parse_population(POP)
    assert rows[1981]["total"] == 6220406
    assert rows[1991]["urban"] == 8471625
    assert 2001 not in rows


def test_decennial_derived_fields():
    pop = delhi_series.parse_population(POP)
    rows = delhi_series.parse_decennial(DEC, pop)
    assert rows[1981]["density"] == 4194
    assert rows[1981]["sex_ratio"] == 808
    assert rows[1981]["literacy"] == 61.54
    assert rows[1981]["workforce_participation_rate"] == 32.19
    assert rows[1981]["sc_share"] == 18.03


def test_sdp_new_series():
    rows = delhi_series.parse_sdp(SDP)
    assert sorted(rows) == list(range(2011, 2026))
    assert rows[2011]["nsdp_per_capita"] == 100
    assert rows[2011]["nsdp_cr"] == 9.0
    assert rows[2025]["population_projection"] == 1000


def test_econ_survey_old_series():
    rows = delhi_series.parse_econ_survey(SURVEY)
    assert sorted(rows) == list(range(1993, 2003))
    assert rows[1993]["nsdp_per_capita"] == 10
    assert rows[1993]["nsdp_cr"] == 10.0
    assert rows[2002]["population_midyear"] == 10900000
