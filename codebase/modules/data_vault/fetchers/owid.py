"""Our World in Data cost and capacity series (H18).

Two grapher CSVs feed the technology learning-curve fit: levelized cost of
electricity and installed solar PV capacity. Column names are explicit because
OWID's CSV header order is not stable.
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, Optional

from modules.data_vault.fetchers import base
from modules.data_vault.store import VaultStore

def _csv_check(column: str):
    def check(path: Path) -> None:
        with Path(path).open(encoding="utf-8-sig") as fh:
            header = fh.readline().rstrip("\n").split(",")
        if "Entity" not in header or "Year" not in header \
                or column not in header:
            raise ValueError(f"CSV missing Entity/Year/{column}")
    return check


LCOE = base.SourceSpec(
    source_id="owid_lcoe",
    url="https://ourworldindata.org/grapher/levelized-cost-of-energy.csv",
    format="csv",
    license="Our World in Data, CC BY 4.0",
    notes="Levelized cost of electricity by source, 2024 USD per kWh.",
    units="USD/kWh",
    geography_level="country",
    filename="owid_lcoe.csv",
    validator=_csv_check("Solar photovoltaic"),
)

SOLAR_CAPACITY = base.SourceSpec(
    source_id="owid_solar_capacity",
    url="https://ourworldindata.org/grapher/installed-solar-pv-capacity.csv",
    format="csv",
    license="Our World in Data, CC BY 4.0",
    notes="Installed solar PV capacity, gigawatts.",
    units="GW",
    geography_level="country",
    filename="owid_solar_capacity.csv",
    validator=_csv_check("Solar"),
)

CRUDE_BIRTH = base.SourceSpec(
    source_id="owid_crude_birth_rate",
    url="https://ourworldindata.org/grapher/crude-birth-rate.csv",
    format="csv",
    license="Our World in Data, CC BY 4.0",
    notes="Crude birth rate, births per 1,000 people (UN WPP via OWID).",
    units="per 1,000 people",
    geography_level="country",
    filename="owid_crude_birth_rate.csv",
    validator=_csv_check("Birth rate"),
)

CO2_PER_CAPITA = base.SourceSpec(
    source_id="owid_co2_per_capita",
    url="https://ourworldindata.org/grapher/co-emissions-per-capita.csv",
    format="csv",
    license="Our World in Data, CC BY 4.0",
    notes="CO2 emissions per capita (Global Carbon Budget via OWID).",
    units="tonnes CO2 per person",
    geography_level="country",
    filename="owid_co2_per_capita.csv",
    validator=_csv_check("CO₂ emissions per capita"),
)

SPACE_OBJECTS = base.SourceSpec(
    source_id="owid_space_objects_launched",
    url="https://ourworldindata.org/grapher/yearly-number-of-objects-launched-into-outer-space.csv",
    format="csv",
    license="Our World in Data, CC BY 4.0 (UNOOSA data via OWID)",
    notes="Annual objects launched into outer space by launching authority "
          "(satellites, probes, landers, crewed spacecraft, station elements). "
          "Org-attributed joint launches (ESA/EU/operators) carry no ISO code "
          "and are excluded from country sums by the country-code filter (H67).",
    units="objects launched per year",
    geography_level="country",
    filename="owid_space_objects_launched.csv",
    validator=_csv_check("Annual number of objects launched into outer space"),
)

FOSSIL_FUEL_PRICE_INDEX = base.SourceSpec(
    source_id="owid_fossil_fuel_price_index",
    url="https://ourworldindata.org/grapher/fossil-fuel-price-index.csv",
    format="csv",
    license="Our World in Data, CC BY 4.0 (Energy Institute / S&P Global Platts via OWID)",
    notes="Fossil fuel price indices (2019=100): coal, oil spot crude, gas. "
          "Candidate energy-price series held REVIEW in H68: an index, not a "
          "$/kg_oe level for the engine capex basket.",
    units="index 2019=100",
    geography_level="country",
    filename="owid_fossil_fuel_price_index.csv",
    validator=_csv_check("Oil spot crude price index"),
)

SPECS = (LCOE, SOLAR_CAPACITY, CRUDE_BIRTH)


def fetch(store: VaultStore, staging: str | Path, *,
          offline: bool = False) -> Dict[str, Any]:
    return {spec.source_id: base.fetch(spec, store, staging, offline=offline)
            for spec in SPECS}


def parse(path: str | Path, value_column: str,
          key: str = "entity") -> Dict[str, Dict[int, float]]:
    """Year series keyed by entity name or ISO code (``key="code"``)."""
    out: Dict[str, Dict[int, float]] = {}
    with Path(path).open(newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            entity = (row.get("Entity") or "").strip()
            code = (row.get("Code") or "").strip()
            name = code if key == "code" and code else entity
            year = (row.get("Year") or "").strip()
            value = (row.get(value_column) or "").strip()
            if not name or not year.isdigit() or not value:
                continue
            try:
                out.setdefault(name, {})[int(year)] = float(value)
            except ValueError:
                continue
    return out


def world_pair(lcoe_path: str | Path, capacity_path: str | Path,
               lcoe_column: str = "Solar photovoltaic",
               entity: str = "World") -> Dict[str, Any]:
    """Years where both world LCOE and world capacity exist."""
    cost = parse(lcoe_path, lcoe_column).get(entity, {})
    capacity = parse(capacity_path, "Solar").get(entity, {})
    years = sorted(set(cost) & set(capacity))
    return {"entity": entity,
            "years": years,
            "cost": [cost[y] for y in years],
            "capacity": [capacity[y] for y in years]}


__all__ = ["LCOE", "SOLAR_CAPACITY", "CRUDE_BIRTH", "CO2_PER_CAPITA",
           "SPACE_OBJECTS", "FOSSIL_FUEL_PRICE_INDEX", "SPECS", "fetch",
           "parse", "world_pair"]
