"""H71 non-vacuity contract (SD-043): a safeguard must prove it examined
something. `verdict()` is the generic helper every safeguard/audit row
uses: evidence below the declared minimum, or a missing target, is RED —
never skip-as-pass. A skip with a reason is AMBER (visible), and rules
depending on an amber/red safeguard degrade instead of claiming ENFORCED.

    verdict("secret_scan", examined=1762, minimum=100)          -> PASS
    verdict("secret_scan", examined=0, minimum=100)             -> RED
    verdict("drill_ledger", examined=0, minimum=1, target_ok=False) -> RED
    verdict("ff_leg", examined=0, minimum=1, skip_reason="no FF")   -> AMBER
"""
from __future__ import annotations

PASS, RED, AMBER = "PASS", "RED", "AMBER"


def verdict(name: str, examined: int, minimum: int, target_ok: bool = True,
            skip_reason: str | None = None, detail: str = "") -> dict:
    if skip_reason:
        status = AMBER
    elif not target_ok or examined < minimum:
        status = RED
    else:
        status = PASS
    return {"safeguard": name, "status": status, "evidence": examined,
            "minimum": minimum, "target_ok": target_ok,
            "skip_reason": skip_reason, "detail": detail}


def summarize(rows: list[dict]) -> dict:
    """Counts by status for briefs/reports; reds always listed by name."""
    out = {"total": len(rows), "PASS": 0, "RED": 0, "AMBER": 0, "red_names": []}
    for r in rows:
        out[r["status"]] = out.get(r["status"], 0) + 1
        if r["status"] == RED:
            out["red_names"].append(r["safeguard"])
    return out
