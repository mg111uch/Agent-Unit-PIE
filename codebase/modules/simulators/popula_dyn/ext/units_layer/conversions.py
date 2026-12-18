"""Conversion registry + Pint unit registry (H58).

Declared conversions only, each citing its source (anchors.json entry or a
mathematical identity over declared anchors). Anything without a fetched
source is NOT here — it is in `gaps` (gap ledger). Pint definitions create
distinct dimensions for distinct bases (2017 US$ vs current US$) so mixing
bases without a declared conversion raises DimensionalityError.
"""
from __future__ import annotations

from typing import Dict

import pint

# Anchor variable -> Pint unit string (declared in anchors.json; the money
# bases are part of the dimension so constant vs current cannot mix silently).
ANCHOR_PINT_UNITS = {
    "population": "people",
    "output": "m2017usd/year",
    "capital": "m2017usd",
    "energy": "kg_oe/year",
    "materials": "tonne/year",
    "output_per_capita": "m2017usd/people/year",
}

_PINT_DEFS = """
people = [person] = persons
m2017usd = [currency2017] = million_2017_usd
usd_current = [currency_current] = million_current_usd
kg_oe = [energy_service] = kilogram_oil_equivalent
"""

_REGISTRY: pint.UnitRegistry | None = None


def ureg() -> pint.UnitRegistry:
    global _REGISTRY
    if _REGISTRY is None:
        _REGISTRY = pint.UnitRegistry()
        _REGISTRY.define(_PINT_DEFS)
    return _REGISTRY


def quantity(var_name: str, value: float):
    """Boundary quantity for an anchor variable in its declared Pint unit."""
    if var_name not in ANCHOR_PINT_UNITS:
        raise KeyError(f"no declared Pint unit for {var_name!r} "
                       f"(known: {sorted(ANCHOR_PINT_UNITS)})")
    return ureg().Quantity(value, ANCHOR_PINT_UNITS[var_name])


# Declared, sourced conversions. `source` names the fetched declaration;
# no conversion here originates from memory.
CONVERSIONS = [
    {"name": "output_index_to_m2017usd_per_year", "variable": "output",
     "scale": 1.0, "offset": 0.0, "from": "index output",
     "to": "million 2017 US$ per year", "source": "anchors.json:output (pwt_110)"},
    {"name": "capital_index_to_m2017usd", "variable": "capital",
     "scale": 1.0, "offset": 0.0, "from": "index capital",
     "to": "million 2017 US$", "source": "anchors.json:capital (pwt_110)"},
    {"name": "population_identity", "variable": "population",
     "scale": 1.0, "offset": 0.0, "from": "people", "to": "people",
     "source": "anchors.json:population (twins_series_delhi)"},
    {"name": "energy_index_to_kg_oe_per_year", "variable": "energy",
     "scale": 1.0, "offset": 0.0, "from": "index energy",
     "to": "kg oil equivalent per year",
     "source": "anchors.json:energy (wdi_eg_use_pcap_kg_oe)"},
    {"name": "total_to_per_capita_output", "variable": "output_per_capita",
     "scale": None, "offset": None, "from": "m2017usd/year",
     "to": "m2017usd/people/year",
     "method": "divide/multiply by population (people)",
     "source": "identity over anchors.json:output + anchors.json:population"},
    {"name": "capital_output_ratio", "variable": "capital/output",
     "scale": None, "offset": None, "from": "m2017usd / (m2017usd/year)",
     "to": "dimensionless years",
     "method": "same currency scale for capital and output (anchors.json:capital method)",
     "source": "anchors.json:capital (pwt_110 capital-output ratio init)"},
    # H68 sourced declarations (vault manifests; values never from memory):
    {"name": "gdp_deflator_current_to_constant2015", "variable": "output",
     "scale": None, "offset": None, "from": "current-price LCU",
     "to": "constant-2015 LCU",
     "method": "divide by deflator index I(y)=100*NY.GDP.MKTP.CD(y)/NY.GDP.MKTP.KD(y) for IND (2015=100); base year is immaterial for growth-ratio scoring",
     "source": "vault manifests wdi_ny_gdp_mktp_cd + wdi_ny_gdp_mktp_kd (H19 fetch); gap-constant-current-deflator"},
    {"name": "ppp_conversion_factor", "variable": "output",
     "scale": None, "offset": None, "from": "current-price LCU",
     "to": "international dollars (PPP)",
     "method": "divide by PA.NUS.PPP(y) (LCU per international $); multiply by the same year's market exchange-rate series to return",
     "source": "vault manifest wdi_pa_nus_ppp (H68 fetch, WDI CC-BY-4.0); gap-ppp-market"},
    {"name": "labor_persons_from_pwt_emp", "variable": "labor",
     "scale": 1000000.0, "offset": 0.0, "from": "millions of persons engaged (PWT emp)",
     "to": "people",
     "source": "vault pwt_110.xlsx Legend sheet: emp = 'Number of persons engaged (in millions)'; gap-labor-anchor"},
]


def declared_conversion_names() -> list:
    return [c["name"] for c in CONVERSIONS]
