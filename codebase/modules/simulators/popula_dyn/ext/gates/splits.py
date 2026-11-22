"""Deterministic gate splits (H21).

Two ways to keep a gate away from the data that set a parameter:

* `country_split` — a stable hash of the ISO3 code assigns each country to one
  of `k` folds; the test fold is never used for fitting. Reproducible: no seed,
  no random module, same fold map on every machine.
* `year_split` — test years must lie outside the sourcing window of the
  parameter the gate is checking.

Both record what they did, so a gate report can be re-run and checked.
"""
from __future__ import annotations

import hashlib
from typing import Any, Dict, Iterable, List, Mapping, Sequence

SALT = "h21"
FOLDS = 3
TEST_FOLD = 0


def fold(code: str, *, k: int = FOLDS, salt: str = SALT) -> int:
    digest = hashlib.sha256(f"{salt}:{code}".encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big") % int(k)


def country_split(codes: Iterable[str], *, k: int = FOLDS,
                  salt: str = SALT) -> Dict[str, Any]:
    codes = sorted({str(c) for c in codes if c})
    test = [c for c in codes if fold(c, k=k, salt=salt) == TEST_FOLD]
    train = [c for c in codes if fold(c, k=k, salt=salt) != TEST_FOLD]
    return {"by": "country_hash", "salt": salt, "folds": int(k),
            "test_fold": TEST_FOLD, "k": int(k),
            "test": test, "train": train,
            "n_test": len(test), "n_train": len(train)}


def year_split(years: Iterable[int], excluded: Sequence[Sequence[int]]
               ) -> Dict[str, Any]:
    """Test years outside every excluded (sourcing) window."""
    years = sorted({int(y) for y in years})
    windows = [(int(a), int(b)) for a, b in excluded]
    test = [y for y in years if not any(a <= y <= b for a, b in windows)]
    train = [y for y in years if any(a <= y <= b for a, b in windows)]
    return {"by": "year_window", "excluded_windows": [list(w) for w in windows],
            "test_years": test, "train_years": train,
            "test_year": max(test) if test else None,
            "n_test": len(test), "n_train": len(train)}


def latest_held_out(years: Iterable[int], excluded: Sequence[Sequence[int]],
                    *, minimum: int = 1, counts: Mapping[int, int] | None = None
                    ) -> Dict[str, Any]:
    """Latest year outside the sourcing windows with enough observations."""
    years = sorted({int(y) for y in years})
    windows = [(int(a), int(b)) for a, b in excluded]
    usable = [y for y in years if not any(a <= y <= b for a, b in windows)
              and (counts is None or int(counts.get(y, 0)) >= minimum)]
    return {"by": "year_window", "excluded_windows": [list(w) for w in windows],
            "year": max(usable) if usable else None,
            "candidates": usable[-5:]}


__all__ = ["FOLDS", "SALT", "TEST_FOLD", "country_split", "fold",
           "latest_held_out", "year_split"]
