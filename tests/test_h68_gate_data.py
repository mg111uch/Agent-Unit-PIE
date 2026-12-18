"""H68: deflator/PPP/labour declarations, conversion guards, G11 measured init."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase" / "modules"))

from modules.simulators.popula_dyn.ext.gates import data as gate_data  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import g11_age_structure as g11  # noqa: E402
from modules.simulators.popula_dyn.ext.gates.g5_backcast import (  # noqa: E402
    _deflate, deflator_index)
from modules.simulators.popula_dyn.ext.units_layer import conversions, gaps  # noqa: E402


def test_new_conversions_declared_with_sources():
    names = conversions.declared_conversion_names()
    for name in ("gdp_deflator_current_to_constant2015",
                 "ppp_conversion_factor", "labor_persons_from_pwt_emp"):
        assert name in names
    by_id = {g["id"]: g for g in gaps.GAP_LEDGER}
    assert by_id["gap-constant-current-deflator"]["declared"] is True
    assert by_id["gap-ppp-market"]["declared"] is True
    assert by_id["gap-labor-anchor"]["declared"] is True
    assert "pwt110" in by_id["gap-labor-anchor"]["source_citation"]
    assert by_id["gap-energy-flow-price"]["declared"] is False


def test_deflator_round_trip_and_real_index():
    conn = gate_data.accounts_conn()
    try:
        idx = deflator_index(conn)
    finally:
        conn.close()
    assert min(idx) <= 1990 and max(idx) >= 2020
    assert 99.0 < idx[2015] < 101.0  # 2015=100 by construction
    assert idx[2000] < idx[2015]  # inflation over the window
    nominal = 12345.0
    const = _deflate(nominal, 2000, idx)
    assert const * idx[2000] / 100.0 == pytest.approx(nominal)


def test_forbidden_mix_current_vs_constant_raises():
    out = conversions.quantity("output", 1.0)  # million 2017 US$/year
    cur = conversions.ureg().Quantity(1.0, "usd_current/year")
    with pytest.raises(Exception):  # DimensionalityError: distinct bases
        out + cur


def test_g11_measured_init_and_dependency():
    rows = {
        1990: {"country": "XXX", "median_age": 25.0, "population": 1000.0,
               "birth_rate": 20.0, "death_rate": 8.0, "migrants": 0.0,
               "le": 65.0, "le65": 12.0},
        2019: {"country": "XXX", "median_age": 32.0, "population": 1200.0,
               "birth_rate": 15.0, "death_rate": 8.0, "migrants": 0.0,
               "le": 72.0, "le65": 16.0},
    }
    measured = {1990: [0.40, 0.50, 0.10], 2019: [0.30, 0.55, 0.15]}
    got = g11._country_path(rows, measured)
    assert got is not None and got["init_source"] == "measured"
    assert got["observed_dependency_measured"] == pytest.approx(0.45 / 0.55)
    proxy = g11._country_path(rows)
    assert proxy["init_source"] == "proxy"


def test_fossil_index_manifest_present():
    store = gate_data.store()
    ids = {s["source_id"] for s in store.manifest().get("sources") or []}
    if "owid_fossil_fuel_price_index" not in ids:
        pytest.skip("fossil fuel price index not fetched in this env")
    assert "wdi_pa_nus_ppp" in ids
    assert "wpp_2024_age5" in ids
