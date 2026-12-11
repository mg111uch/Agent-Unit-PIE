"""Restored H55 static guard (CONTRACT §2): string/SQL-level checks that
Import Linter cannot see, plus the id-map behaviour. The original file cited
by CONTRACT/H13 was missing on disk at H55 recon; this restoration is the
executable check behind rules C2-1/C2-6/C6-1/PR-10 (import side: .importlinter).
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

SCAN_DIRS = [
    ROOT / "codebase/modules/simulators/popula_dyn/ext",
    ROOT / "codebase/modules/model_discovery",
    ROOT / "codebase/modules/data_vault",
]
FORBIDDEN_TEXT = ["localhost:5000", "127.0.0.1:5000", "/api/pie/", ".pie_operator",
                  ".sender_identity", "market.db", "reddit_clone.db"]
FORBIDDEN_IMPORTS = ("modules.economy.ledger", "modules.stock_analyser", "agent_core")
# CONTRACT §2 one allowed economy import: the proposal builder (no ledger writes).
ALLOWED_IMPORT = "modules.economy.pie_protocol"


def _scan_files():
    for d in SCAN_DIRS:
        yield from sorted(d.rglob("*.py"))


def _imports(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
    mods = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            mods += [f"{n.module}.{a.name}" for a in n.names]
    return mods


def test_no_ff_endpoint_secret_or_stock_store_strings_in_sim_scope():
    hits = []
    for f in _scan_files():
        text = f.read_text(encoding="utf-8", errors="ignore")
        for bad in FORBIDDEN_TEXT:
            if bad in text:
                hits.append(f"{f.relative_to(ROOT)}: {bad}")
    assert hits == []


def test_no_economy_ledger_stock_or_agentcore_imports_in_sim_scope():
    hits = []
    for f in _scan_files():
        for mod in _imports(f):
            if mod == ALLOWED_IMPORT or mod.startswith(ALLOWED_IMPORT + "."):
                continue
            if any(mod == x or mod.startswith(x + ".") for x in FORBIDDEN_IMPORTS):
                hits.append(f"{f.relative_to(ROOT)}: {mod}")
            if mod == "modules.economy" or (mod.startswith("modules.economy.") and mod != ALLOWED_IMPORT):
                hits.append(f"{f.relative_to(ROOT)}: {mod} (only pie_protocol allowed)")
    assert hits == []


def test_id_map_only_verified_entries_and_unknown_unmapped():
    from modules.data_vault import ids
    assert ids.city_ids() == ["delhi_ua", "kanpur_ua"]
    assert ids.to_fireflow("delhi_ua")["status"] == "mapped"
    assert ids.to_fireflow("no_such_city")["status"] == "unmapped"
    assert ids.from_fireflow("Nowhere Pradesh") == "unmapped"
    assert ids.from_fireflow("") == "unmapped"
