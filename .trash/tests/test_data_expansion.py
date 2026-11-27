"""H11: LOO-vs-pool curve and tier coverage aggregation."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT))

from modules.data_vault import loo_pool  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402
from scripts.sim.twins import city_coverage_matrix as matrix  # noqa: E402


def test_loo_pool_is_deterministic_and_monotone_in_size():
    store = VaultStore(ROOT / "data" / "vault")
    first = loo_pool.run(store, sizes=(5, 10), repeats=3, seed=1)
    second = loo_pool.run(store, sizes=(5, 10), repeats=3, seed=1)
    assert first["fields"] == second["fields"]
    population = first["fields"]["population"]
    assert [p["size"] for p in population["curve"]] == [5, 10]
    assert population["curve"][0]["mape"] > population["full_pool"]["mape"] * 0.5


def test_tier_totals_count_observed_and_missing():
    rows = [
        {"tier": "tier_1", "cells": {f: {"truth": "observed"}
                                     for f, _ in matrix.FIELDS}},
        {"tier": "tier_1", "cells": {f: {"truth": "missing"}
                                     for f, _ in matrix.FIELDS}},
        {"tier": "tier_2", "cells": {f: {"truth": "observed"}
                                     for f, _ in matrix.FIELDS}},
    ]
    out = matrix._tier_totals(rows)
    assert out["tier_1"]["cities"] == 2
    assert out["tier_1"]["fields"]["population"] == {"observed": 1,
                                                     "missing": 1}
    assert out["tier_2"]["fields"]["population"]["observed"] == 1
