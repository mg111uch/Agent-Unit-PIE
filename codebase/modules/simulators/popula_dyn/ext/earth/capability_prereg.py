"""H64 guardrail pre-registration: versioned, hashed, dated BEFORE the v1.2 run.

The file `guardrails_prereg.json` (beside capability_index.md) declares, per
concern, the primary guardrail variant/rule. Its `sha256` field covers the
canonical JSON of all other fields; changing anything requires a new version
with justification (the validator recomputes the hash). Admissibility counts
CONCERNS, not variants; diagnostics never vote.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List

def _find_prereg() -> Path:
    for anc in Path(__file__).resolve().parents:
        cand = anc / "system_devpt_reports/sim_twn/guardrails_prereg.json"
        if cand.parent.exists():
            return cand
    return Path(__file__).resolve().parents[6] / "system_devpt_reports/sim_twn/guardrails_prereg.json"


PREREG_PATH = _find_prereg()


def canonical_hash(doc: Dict[str, Any]) -> str:
    body = {k: v for k, v in doc.items() if k != "sha256"}
    blob = json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()


def load_prereg(path: Path = PREREG_PATH) -> Dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate_prereg(doc: Dict[str, Any]) -> List[str]:
    problems = []
    if str(doc.get("sha256", "")) != canonical_hash(doc):
        problems.append("prereg sha256 mismatch (file edited after hashing — bump version instead)")
    if not doc.get("created_at"):
        problems.append("prereg missing created_at")
    if not doc.get("disclosure"):
        problems.append("prereg missing post-hoc disclosure")
    concerns = doc.get("concerns") or []
    ids = [c.get("id") for c in concerns]
    if len(ids) != len(set(ids)):
        problems.append("prereg duplicate concern ids")
    for c in concerns:
        if not c.get("primary"):
            problems.append(f"concern {c.get('id')}: missing primary rule")
        if not c.get("diagnostics"):
            problems.append(f"concern {c.get('id')}: missing diagnostics list")
    env = next((c for c in concerns if c.get("id") == "environment"), None)
    if env is None:
        problems.append("prereg missing environment concern")
    elif (env.get("primary") or {}).get("rule") != "two-part":
        problems.append("environment primary must be the D12 two-part rule")
    return problems


def environment_breach(variants: Dict[str, Any], ceiling_pct: float = 0.0) -> bool:
    """D12-C two-part rule (pure): breach unless intensity effectively
    improves AND absolute change stays within ceiling. Variant dicts carry
    change_pct + effective_breach/status from capability_guardrails._variant.
    Noise: an intensity 'improvement' that is within noise does not count."""
    inten = variants.get("intensity") or {}
    absol = variants.get("absolute") or {}
    ichg = inten.get("change_pct")
    achg = absol.get("change_pct")
    if ichg is None or achg is None:
        return False  # unavailable: concern not assessed (handled by caller)
    within_noise = inten.get("within_noise",
                             (inten.get("noise") or {}).get("within_noise", False))
    intensity_improves = ichg < 0 and not within_noise
    within_ceiling = achg <= ceiling_pct
    return not (intensity_improves and within_ceiling)


def sensitivity_verdicts(variants: Dict[str, Any], ceiling_pct: float = 0.0) -> Dict[str, bool]:
    """Verdict (breach?) under alternatives a/b/c for disclosure."""
    def breached(v):
        return bool(v and v.get("effective_breach"))
    return {
        "a_absolute_primary": breached(variants.get("absolute")),
        "b_intensity_primary": breached(variants.get("intensity")),
        "c_two_part": environment_breach(variants, ceiling_pct),
    }
