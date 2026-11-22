"""Offline data access for the H20 gates.

Gates never fetch. They read the checked-in vault snapshots and the H19 SQLite
accounts, so a gate run is reproducible without a network connection. Each gate
names the manifest ids it used.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from modules.data_vault.fetchers import owid, world_bank
from modules.data_vault.store import VaultStore, data_root
from modules.model_discovery import backcast
from modules.simulators.popula_dyn.ext.earth import accounts

WDI_GDP_CONST = world_bank.source_id("NY.GDP.MKTP.KD")
WDI_GDP_CURRENT = world_bank.source_id("NY.GDP.MKTP.CD")
WDI_POP = world_bank.source_id("SP.POP.TOTL")
WDI_SAVINGS = world_bank.source_id("NY.GNS.ICTR.CD")
WDI_INVEST = world_bank.source_id("NE.GDI.TOTL.CD")
WDI_ENERGY = world_bank.source_id("EG.USE.PCAP.KG.OE")
PWT = "pwt_110"
BIRTH = owid.CRUDE_BIRTH.source_id
DELHI = "twins_series_delhi"


def store() -> VaultStore:
    return VaultStore()


def manifest_ids() -> set:
    return {s["source_id"] for s in store().manifest().get("sources") or []}


def accounts_conn(path: Optional[str | Path] = None):
    return accounts.connect(path or accounts.db_path())


def country_series(conn, indicator: str) -> Dict[str, Dict[int, float]]:
    return accounts.series(conn, indicator)


def birth_series() -> Dict[str, Dict[int, float]]:
    source = store().source(BIRTH)
    if not source:
        return {}
    path = store().root / source["raw_path"]
    return owid.parse(path, "Birth rate", key="code")


def delhi(field: str) -> list:
    return backcast.series_rows(backcast.CITY, field)


def backcast_report() -> Dict[str, Any]:
    path = data_root() / "reports" / "backcast.json"
    return json.loads(path.read_text()) if path.is_file() else {}


def cities() -> list:
    path = store().root / "cities.json"
    if not path.is_file():
        return []
    return list(json.loads(path.read_text()).get("cities") or [])


def city(city_id: str) -> Optional[Dict[str, Any]]:
    return next((c for c in cities() if c.get("city_id") == city_id), None)


def world_energy_years(conn) -> Dict[int, float]:
    rows = conn.execute(
        "SELECT year, SUM(value) AS value FROM country_year "
        "WHERE indicator='energy_use_total' GROUP BY year ORDER BY year")
    return {int(r["year"]): float(r["value"]) for r in rows
            if r["value"] is not None}
