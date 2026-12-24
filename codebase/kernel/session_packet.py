"""Session-start delta packet (extracted from harness_tools.session_delta).

Pure read of workspace files under ``root``; harness_tools delegates here
with its module-global ROOT so tests monkeypatching ROOT keep working.
"""
from __future__ import annotations

import json
import re
from pathlib import Path


def _abs(root: Path, rel: str) -> Path:
    p = Path(rel)
    return p if p.is_absolute() else root / p


def _register_status(root: Path) -> dict:
    reg = _abs(root, "system_devpt_reports/03_loopholes_and_suggestions.md")
    out = {}
    if not reg.exists():
        return out
    text = reg.read_text(encoding="utf-8", errors="ignore")
    for m in re.finditer(r"\*\*([A-Z]+-\d+)\s*·\s*(S[123])\b(.*?)(?=\n\*\*[A-Z]+-\d+\s*·|\n## |\Z)", text, re.S):
        out[m.group(1)] = {"severity": m.group(2),
                           "done": "✅" in m.group(3) or "(Closed" in m.group(3)}
    return out


def build_session_packet(root=None) -> dict:
    """Last iteration excerpt + recent PLAN_STATE rows + per-tier CI."""
    root = Path(__file__).resolve().parents[2] if root is None else Path(root)
    log_p = _abs(root, "system_devpt_reports/04_iteration_log.md")
    last_n, last_excerpt, excerpt_truncated = None, "", False
    if log_p.exists():
        text = log_p.read_text(encoding="utf-8", errors="ignore")
        heads = [(m.start(), int(m.group(1)))
                 for m in re.finditer(r"^## Iteration (\d+)", text, re.M)]
        if heads:
            start, last_n = heads[-1]
            seg = text[start:start + 4000]
            nxt = seg.find("\n## ", 10)
            full = seg[:nxt] if nxt > 0 else seg
            excerpt_truncated = len(full) > 3000
            if excerpt_truncated:
                cut = full[:3000].rfind("\n")
                last_excerpt = (full[:cut] if cut > 1500 else full[:3000]).rstrip() + "\n…"
            else:
                last_excerpt = full
    plan_rows = []
    plan_p = _abs(root, "system_devpt_reports/sim_twn/PLAN_STATE.md")
    if plan_p.exists():
        dated = []
        for ln in plan_p.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not re.match(r"^\|\s*(H\d+|D_\d+)\s*\|", ln):
                continue
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            date = next((c for c in cells if re.match(r"^\d{4}-\d{2}-\d{2}$", c)), "")
            dated.append((date, ln))
        dated.sort(key=lambda x: x[0])
        plan_rows = [ln for _, ln in dated[-3:]]
    rules_unverified = []
    try:
        reg_data = json.loads(_abs(root, "system_devpt_reports/sim_twn/rules_registry.json").read_text())
        done = _register_status(root)
        checked = set((reg_data.get("closures") or {}).keys())
        rules_unverified = [i for i, v in done.items()
                            if v["done"] and v["severity"] in ("S1", "S2") and i not in checked][:5]
    except Exception:
        pass
    ci_by_tier = {}
    for tier, suffix in (("full", ""), ("fast", ".fast"), ("delta", ".delta")):
        ci_path = _abs(root, f"system_devpt_reports/sim_twn/ci_local_run{suffix}.json")
        if ci_path.exists():
            try:
                d = json.loads(ci_path.read_text())
                ci_by_tier[tier] = {"tier": tier, "at": d.get("generated_at"),
                                    "overall": d.get("overall"),
                                    "failed": d.get("failed")}
            except ValueError:
                pass
    ci = max(ci_by_tier.values(), key=lambda r: r.get("at") or "", default={})
    return {
        "last_iteration": last_n,
        "last_iteration_excerpt": last_excerpt,
        "excerpt_truncated": excerpt_truncated,
        "recent_plan_state_rows": plan_rows,
        "ci_last": ci,
        "ci_by_tier": ci_by_tier,
        "top_unverified_closures": rules_unverified,
        "note": "delta = last recorded iteration + newest PLAN_STATE rows; "
                "read those files directly for anything deeper",
    }
