"""H52 post-pilot learning capture: one structured, honestly-small finding.

A single human-led pilot is n=1. It is written as an economic finding with
provenance stamps, `claim_strength = HYPOTHESIS`, and a `small_n` flag so no
reader mistakes it for a measured pattern. It never moves money.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from modules.economy.provenance import FINDING_MEMORY_TYPE, stamped

OUTCOMES = ("won", "lost", "no_reply", "not_started")
_store_override: Any = None  # tests point this at a scratch store


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _finding_id(lead_id: str, offered: str, outcome: str) -> str:
    canon = json.dumps({"lead": lead_id, "offered": offered, "outcome": outcome},
                       sort_keys=True)
    return "learning_" + hashlib.sha256(canon.encode()).hexdigest()[:12]


def capture(lead_id: str, offered: str, outcome: str, *,
            price_paise: int = 0, time_spent_min: int = 0, cost_paise: int = 0,
            objection: str = "", lesson: str = "", would_repeat: bool = False,
            actor: Any = None, db_path: Optional[str] = None,
            store: Any = None) -> Dict[str, Any]:
    if not lead_id or not offered.strip():
        raise ValueError("lead_id and offered are required")
    if outcome not in OUTCOMES:
        raise ValueError(f"outcome must be one of {OUTCOMES}")
    for name, value in (("price_paise", price_paise), ("cost_paise", cost_paise),
                        ("time_spent_min", time_spent_min)):
        if not isinstance(value, int) or value < 0:
            raise ValueError(f"{name} must be an integer >= 0")
    finding_id = _finding_id(lead_id, offered.strip(), outcome)
    actor_type = (actor or {}).get("actor_type", "system") if isinstance(actor, dict) \
        else getattr(actor, "actor_type", "system")
    finding = stamped({
        "finding_id": finding_id, "kind": "pilot_learning", "lead_id": lead_id,
        "offered": offered.strip(), "outcome": outcome,
        "price_paise": price_paise, "cost_paise": cost_paise,
        "time_spent_min": time_spent_min, "objection": objection,
        "lesson": lesson, "would_repeat": bool(would_repeat),
        "n": 1, "small_n": True, "claim_strength": "HYPOTHESIS",
        "confidence": 0.3, "recorded_at": _now(), "actor_type": actor_type,
        "provenance": {"source": "human_led_pilot"},
    })
    _store(store).save_object(FINDING_MEMORY_TYPE, finding_id, finding)
    return finding


def _store(store: Any = None):
    if store is not None:
        return store
    if _store_override is not None:
        return _store_override
    from kernel.memory.memory_engine import memory_engine
    return memory_engine


def list_learnings(db_path: Optional[str] = None,
                   store: Any = None) -> List[Dict[str, Any]]:
    store = _store(store)
    out = []
    for oid in store.list_objects(FINDING_MEMORY_TYPE):
        item = store.load_object(FINDING_MEMORY_TYPE, oid) or {}
        if item.get("kind") == "pilot_learning":
            out.append(item)
    return sorted(out, key=lambda f: f.get("recorded_at", ""), reverse=True)


def render(item: Dict[str, Any]) -> str:
    return (f"{item.get('offered')} -> {item.get('outcome')} "
            f"(n=1 HYPOTHESIS, repeat={item.get('would_repeat')})\n"
            f"objection: {item.get('objection') or '—'}\n"
            f"lesson: {item.get('lesson') or '—'}")
