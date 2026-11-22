"""Governance priors: fetched indicators or explicit `unsourced` (H15 task 6).

The vault has no governance-indicator fetcher at this date and this handout is
not allowed to add network calls. `load()` therefore returns the local file
`data/vault/governance_priors.json` when it exists, and otherwise marks every
prior `unsourced` with `fetch_blocked=true`. Missing is `None`, never zero.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from modules.simulators.popula_dyn.ext import registry

PRIOR_NAMES = ("gov_tax_base_fraction", "gov_collection_rate",
               "gov_borrow_limit", "gov_implementation_gap",
               "gov_institutional_capacity", "gov_legitimacy")


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[6]


def default_path() -> Path:
    return _repo_root() / "data" / "vault" / "governance_priors.json"


def load(path: Optional[str | Path] = None) -> Dict[str, Any]:
    target = Path(path) if path else default_path()
    if target.is_file():
        try:
            doc = json.loads(target.read_text())
        except (OSError, ValueError) as exc:
            return _blocked(f"local priors unreadable: {type(exc).__name__}")
        fields = doc.get("fields") or {}
        return {"source": str(target), "fetch_blocked": False,
                "observed": sorted(k for k, v in fields.items()
                                   if (v or {}).get("truth") == "observed"),
                "fields": fields, "label": "MECHANISTIC_SCENARIO"}
    return _blocked("no governance-indicator fetcher in the vault")


def _blocked(reason: str) -> Dict[str, Any]:
    params = registry.parameters()
    fields = {}
    for name in PRIOR_NAMES:
        if name in params:
            e = params[name]
            fields[name] = {"value": None, "truth": "missing",
                            "source": "unsourced",
                            "range": e.get("range"),
                            "rationale": e.get("rationale")}
    return {"source": None, "fetch_blocked": True, "reason": reason,
            "observed": [], "fields": fields, "label": "MECHANISTIC_SCENARIO"}


def render(report: Dict[str, Any]) -> str:
    lines = ["GOVERNANCE PRIORS",
             f"fetch blocked: {report['fetch_blocked']}",
             f"observed: {report['observed'] or 'none'}"]
    if report.get("reason"):
        lines.append(f"reason: {report['reason']}")
    for name, row in report["fields"].items():
        lines.append(f"  {name}: truth={row['truth']} value={row['value']}")
    return "\n".join(lines)


__all__ = ["PRIOR_NAMES", "default_path", "load", "render"]
