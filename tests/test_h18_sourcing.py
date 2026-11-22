"""H18 sourcing guards: provenance, report shape, quantile rule.

Run: conda run -n myenv pytest tests/test_h18_sourcing.py -q
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


from modules.data_vault.store import VaultStore  # noqa: E402
from modules.simulators.popula_dyn.ext import registry  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import sourcing  # noqa: E402


def test_sourced_parameters_resolve_in_manifest():
    params = registry.parameters()
    manifest = VaultStore().manifest()
    by_id = {s["source_id"]: s for s in manifest.get("sources") or []}
    sourced = {n: e for n, e in params.items()
               if e.get("source") != "unsourced"}
    assert sourced, "H18 should source at least one parameter"
    for name, entry in sourced.items():
        assert entry["source"] in by_id, name
        source = by_id[entry["source"]]
        assert entry["source_range"] and len(entry["source_range"]) == 2
        lo, hi = entry["source_range"]
        assert lo <= hi, name
        provenance = entry.get("provenance") or {}
        assert provenance.get("source_id") == entry["source"]
        assert provenance.get("manifest_sha256") == source["sha256"], name
        assert provenance.get("retrieval_date")
        assert provenance.get("variable") and provenance.get("transform")
        assert provenance.get("window")


def test_sourcing_map_names_exist_in_registry():
    params = registry.parameters()
    mapping = sourcing.load_sources()
    for name in mapping["parameters"]:
        assert name in params, name


def test_quantile_rule_applies_transform():
    parsed = {"wdi_test": {"rows": {
        "A": {"years": {2020: 10.0, 2021: 20.0}},
        "B": {"years": {2020: 30.0, 2021: 40.0}}}},
        "rows": {}}
    config = {"parameters": {"x": {
        "dataset": "world_bank", "source_id": "wdi_test",
        "variable": "TEST", "transform": "scale_0.01",
        "quantiles": [0.0, 1.0], "window": [2020, 2021],
        "geography": "country", "definition": "test"}}}
    out = sourcing.derive_ranges(parsed, {}, config)
    assert out["x"]["source_range"] == [0.1, 0.4]
    assert out["x"]["observed"]["n"] == 4


def test_hybrid_keeps_widened_for_unsourced():
    widened = {"a": [0.0, 1.0], "b": [2.0, 3.0]}
    hybrid = sourcing.hybrid_ranges(widened, {"a": [0.2, 0.4]})
    assert hybrid["a"] == [0.2, 0.4]
    assert hybrid["b"] == [2.0, 3.0]
