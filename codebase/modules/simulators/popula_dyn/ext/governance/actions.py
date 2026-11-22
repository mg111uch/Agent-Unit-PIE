"""PolicyAction envelopes and the governance action space (H15).

The envelope is **not** a new schema. It reuses the H13 PIE proposal keys from
`modules.economy.pie_protocol.PROPOSAL_KEYS` (the same keys FF `pie/commands.js`
validates): `proposal_id`, `objective`, `action`, `budget_paise`, `risk`,
`required_capabilities`, `expected_outcome`, `authorization`.

Field audit: all six requested fields are present (`budget` is `budget_paise`).
There is **no signature field**; `authorization` is the agent-key label, and the
human-approval gate lives outside the envelope (FF authorize policy / the H15
file stub). That gap is reported, not patched by inventing a schema.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional, Sequence

from modules.economy import pie_protocol

from modules.simulators.popula_dyn.ext.governance import config as gov_config

REQUIRED_FIELDS = tuple(pie_protocol.PROPOSAL_KEYS)
RISKS = tuple(pie_protocol.RISKS)
FIELD_NOTE = ("all requested fields found; no signature field exists — "
              "`authorization` is an agent-key label and human approval is an "
              "external gate")


def make_action(objective: str, action: str, budget_paise: float = 0.0,
                expected_outcome: Optional[Mapping[str, Any]] = None,
                risk: str = "low", authorization: str = "agent",
                required_capabilities: Optional[Sequence[str]] = None,
                proposal_id: str = "") -> Dict[str, Any]:
    """Build a proposal envelope through the shared economy builder."""
    return pie_protocol.build_proposal(
        objective=objective, action=action, budget_paise=budget_paise,
        risk=risk, required_capabilities=list(required_capabilities or []),
        expected_outcome=dict(expected_outcome or {}),
        proposal_id=proposal_id, authorization=authorization)


def validate_action(action: Mapping[str, Any]) -> Dict[str, Any]:
    """Check the envelope and the embedded policy allocation."""
    missing = [k for k in REQUIRED_FIELDS if k not in action]
    extra = sorted(set(action) - set(REQUIRED_FIELDS))
    errors: list = []
    if missing:
        errors.append(f"missing envelope fields: {missing}")
    if action.get("risk") not in RISKS and "risk" in action:
        errors.append(f"risk must be one of {RISKS}")
    try:
        if float(action.get("budget_paise", 0.0)) < 0:
            errors.append("budget_paise must be >= 0")
    except (TypeError, ValueError):
        errors.append("budget_paise is not numeric")
    outcome = action.get("expected_outcome")
    if not isinstance(outcome, Mapping):
        errors.append("expected_outcome must be a mapping")
    policy = (outcome or {}).get("policy") if isinstance(outcome, Mapping) else None
    if policy is not None and "allocation" in policy:
        alloc = policy.get("allocation") or {}
        unknown = sorted(set(alloc) - set(gov_config.BUDGET_CATEGORIES))
        if unknown:
            errors.append(f"unknown budget categories: {unknown}")
        total = sum(float(v) for v in alloc.values())
        if abs(total - 1.0) > 1e-6:
            errors.append(f"allocation must sum to 1 (got {total:.4f})")
    return {"ok": not errors, "missing": missing, "extra": extra,
            "errors": errors, "fields": list(REQUIRED_FIELDS),
            "field_note": FIELD_NOTE}


def policy_from_action(action: Mapping[str, Any]) -> Dict[str, Any]:
    outcome = action.get("expected_outcome") or {}
    policy = outcome.get("policy") if isinstance(outcome, Mapping) else None
    return dict(policy) if isinstance(policy, Mapping) else {}


def allocation_policy(allocation: Mapping[str, Any], *,
                      finance_share: float = 0.5,
                      adoption_pace: str = "balanced") -> Dict[str, Any]:
    """Map the six budget categories onto the H04 transformation policy."""
    alloc = {k: float(allocation.get(k, 0.0) or 0.0)
             for k in gov_config.BUDGET_CATEGORIES}
    total = sum(alloc.values())
    if total <= 0:
        raise ValueError("allocation must sum to > 0")
    alloc = {k: v / total for k, v in alloc.items()}
    infra = alloc["infrastructure"] * 0.5
    upkeep = alloc["legacy_upkeep"]
    upgrade = alloc["upgrade"] + infra
    futuristic = alloc["futuristic"] + infra
    train = min(1.0, alloc["education"] + 0.5 * alloc["health"])
    invest = min(0.60, max(0.05, upgrade + futuristic
                           + 0.30 * (alloc["education"] + alloc["health"])))
    return {
        "name": f"governed_{adoption_pace}",
        "investment_share": invest,
        "legacy_upkeep_share": upkeep,
        "upgrade_share": upgrade,
        "new_futuristic_share": futuristic,
        "retraining_share": train,
        "finance_share": float(min(1.0, max(0.0, finance_share))),
        "max_upgrade_rate": 0.02 + 0.06 * futuristic,
    }


def action_space() -> Dict[str, Any]:
    return {
        "budget_categories": list(gov_config.BUDGET_CATEGORIES),
        "tax_and_fees": ["tax_rate", "fee_rate"],
        "migration_rules": ["open", "managed", "closed"],
        "adoption_pace": ["slow", "balanced", "fast"],
        "transfers": "share of fiscal capacity",
        "rails": dict(gov_config.RAILS),
    }


__all__ = ["REQUIRED_FIELDS", "RISKS", "FIELD_NOTE", "make_action",
           "validate_action", "policy_from_action", "allocation_policy",
           "action_space"]
