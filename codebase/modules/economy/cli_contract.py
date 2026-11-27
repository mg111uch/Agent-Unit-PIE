"""Shared JSON contract for PIE scoring CLIs called by FireFlow (INT-03).

Every response carries a `version` and an explicit `verdict`; failures are
`UNSCORED` rather than a stack trace or a silent exit, so the caller can
cache a deterministic result even when the conda env/engine is unavailable.
"""
from __future__ import annotations

import json

CLI_VERSION = "1.0.0"
UNSCORED = "UNSCORED"


def success(payload: dict) -> dict:
    out = dict(payload)
    out.setdefault("verdict", UNSCORED)
    out["version"] = CLI_VERSION
    return out


def unscored(reason) -> dict:
    return {"version": CLI_VERSION, "verdict": UNSCORED,
            "score": None, "error": str(reason)}


def emit(payload: dict) -> None:
    print(json.dumps(payload))
