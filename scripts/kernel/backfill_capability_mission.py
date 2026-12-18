"""H69: backfill mission attributes on capability_registry.yaml entries.

Deterministic, mechanical derivations only (no invented strategy):
- mission_level: ACTIVE->A, PARTIALLY_ACTIVE->B, else C.
- pillars: [owner group] — the entry id's first dotted segment (the
  registry's own grouping), never a free-text mission claim.
- disposition: mirrors status (recommendations live in the dormant pack,
  never executed here).
- strategic_value: ACTIVE 9 (>=3 consumers) / 8 (consumers) / 6 (none);
  PARTIALLY_ACTIVE 6 (consumers) / 4; EXPERIMENTAL 3; DORMANT 3 if a
  planned-consumer note exists else 2; DEPRECATED 0. Rationale names the
  evidence (status + consumers + confidence).
- evidence_confidence: MAP when consumers are listed (registry method is
  an import-graph scan), DOC when a note cites evidence, HIST when
  DEPRECATED/archived, else UNK (counted in the Mission Coverage Report).
- last_verified: stamped with the backfill date.

Idempotent: rerunning recomputes the same values (same-day). After
running, regenerate the projection: scripts/kernel/capability_graph.py
--write (hash parity). Header comments are preserved.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from typing import Any, Dict, List

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "codebase"))
from kernel.capability_registry import _PLANNED_HINTS  # noqa: E402

REGISTRY = Path(__file__).resolve().parents[2] / "codebase/kernel/capability_registry.yaml"
TODAY = date.today().isoformat()


def _attrs(row: Dict[str, Any]) -> Dict[str, Any]:
    status = str(row.get("status") or "DORMANT")
    consumers = [str(c) for c in (row.get("consumers") or [])]
    note = str(row.get("note") or "")
    if status == "DEPRECATED":
        conf = "HIST"
    elif consumers:
        conf = "MAP"
    elif note:
        conf = "DOC"
    else:
        conf = "UNK"
    if status == "ACTIVE":
        score = 9 if len(consumers) >= 3 else (8 if consumers else 6)
    elif status == "PARTIALLY_ACTIVE":
        score = 6 if consumers else 4
    elif status == "EXPERIMENTAL":
        score = 3
    elif status == "DORMANT":
        planned = any(h in note.lower() for h in _PLANNED_HINTS)
        score = 3 if planned else 2
    else:
        score = 0
    return {
        "mission_level": {"ACTIVE": "A", "PARTIALLY_ACTIVE": "B"}.get(status, "C"),
        "pillars": [str(row.get("id", "")).split(".")[0] or "UNK"],
        "disposition": status,
        "strategic_value": score,
        "strategic_rationale": f"{status}; consumers={','.join(consumers) or 'none'}; confidence={conf}",
        "evidence_confidence": conf,
        "last_verified": TODAY,
    }


def backfill(text: str) -> str:
    lines = text.splitlines()
    first = next((i for i, l in enumerate(lines) if l.startswith("- {")), len(lines))
    head = [l for l in lines[:first]
            if "mission attributes backfilled" not in l]
    entries = yaml.safe_load(text) or []
    out = []
    for row in entries:
        row.update(_attrs(row))
        out.append("- " + yaml.safe_dump(
            row, default_flow_style=True, sort_keys=False,
            width=10 ** 9).strip())
    note = ("# H69: mission attributes backfilled "
            f"{TODAY} (scripts/kernel/backfill_capability_mission.py); "
            "UNK counted in Mission Coverage Report.")
    return "\n".join(head + [note] + out) + "\n"


def main() -> int:
    text = REGISTRY.read_text(encoding="utf-8")
    REGISTRY.write_text(backfill(text), encoding="utf-8")
    print(f"backfilled {REGISTRY}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
