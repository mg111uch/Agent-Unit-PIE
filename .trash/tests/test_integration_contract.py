"""H13 integration guards: resolver mapping + static boundary checks.

These are static checks over source text. They catch an FF HTTP client, secret
reads or ledger writes appearing in the SIM/SMDE/vault trees before any bridge
code exists.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault import ids  # noqa: E402

TREES = ("codebase/modules/simulators/popula_dyn/ext",
         "codebase/modules/model_discovery",
         "codebase/modules/data_vault")


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    """Other suites point PIE_DATA_ROOT at temp trees; the map lives in repo data."""
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


FF_MARKERS = ("localhost:5000", "127.0.0.1:5000", "0.0.0.0:5000",
              "/api/pie", "pie/propose", "pie/receipts", "pie/money")
SECRET_MARKERS = (".pie_operator", ".sender_identity")
LEDGER_MARKERS = ("market.db", "INSERT INTO ledger", "INSERT INTO transactions",
                  "INSERT INTO units", "INSERT INTO fiscal_runs")


def _sources():
    for tree in TREES:
        for path in sorted((ROOT / tree).rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            yield path, path.read_text(errors="ignore")


def test_resolver_maps_only_verified_cities():
    assert ids.to_fireflow("delhi_ua")["status"] == "mapped"
    assert ids.to_fireflow("kanpur_ua")["status"] == "mapped"
    assert ids.to_fireflow("atlantis_ua") == {"city_id": "atlantis_ua",
                                             "status": "unmapped"}
    assert ids.to_fireflow("")["status"] == "unmapped"


def test_resolver_round_trips_fireflow_region_text():
    assert ids.from_fireflow("Delhi") == "delhi_ua"
    assert ids.from_fireflow("  kanpur ") == "kanpur_ua"
    assert ids.from_fireflow("Greater Mumbai") == "unmapped"
    assert ids.from_fireflow("") == "unmapped"
    assert ids.city_ids() == ["delhi_ua", "kanpur_ua"]


def test_resolver_tolerates_absent_map(monkeypatch, tmp_path):
    monkeypatch.setenv("PIE_DATA_ROOT", str(tmp_path))
    assert ids.to_fireflow("delhi_ua")["status"] == "unmapped"
    assert ids.from_fireflow("Delhi") == "unmapped"


@pytest.mark.parametrize("marker", FF_MARKERS)
def test_no_fireflow_http_client(marker):
    hits = [str(p.relative_to(ROOT)) for p, text in _sources() if marker in text]
    assert not hits, f"{marker} in {hits}"


def test_no_fireflow_secret_reads():
    hits = [str(p.relative_to(ROOT)) for p, text in _sources()
            if any(s in text for s in SECRET_MARKERS)]
    assert not hits, f"secret path referenced in {hits}"


def test_no_market_ledger_writes():
    hits = [str(p.relative_to(ROOT)) for p, text in _sources()
            if any(s in text for s in LEDGER_MARKERS)]
    assert not hits, f"market.db/ledger write in {hits}"


def test_economy_bridge_files_do_not_call_network():
    """inbox.py injects its fetcher; the protocol/twin/fiscal files are pure."""
    names = ("inbox.py", "pie_protocol.py", "twin_bridge.py", "fiscal.py",
             "ledger.py", "capital.py", "industrial.py")
    hits = []
    for name in names:
        text = (ROOT / "codebase/modules/economy" / name).read_text()
        if any(m in text for m in ("urllib", "requests.", "http.client",
                                   "localhost:5000")):
            hits.append(name)
    assert not hits, f"network client in {hits}"


def test_economy_store_is_not_the_stock_market_db():
    from modules.economy import ledger

    path = ledger.get_db_path()
    assert path.name == "economy.db", path
    assert path.parent.name == "data", path
