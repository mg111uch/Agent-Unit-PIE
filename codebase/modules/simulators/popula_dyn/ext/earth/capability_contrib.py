"""H53: pillar and indicator contributions to the geometric composite.

The composite is `exp(sum_p w_p * log(ratio_p))`, so the log-contribution of a
pillar is exact and additive. Indicator contributions use the equal split inside
a geometric pillar mean. No contribution is computed for a pillar that is not in
the index — `UNAVAILABLE` stays explicit.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List


def pillar_contributions(composite: Dict[str, Any],
                         pillars: Dict[str, Any]) -> List[Dict[str, Any]]:
    if not composite.get("computed"):
        return []
    weights = composite.get("weights") or {}
    total = sum(weights.get(p, 0.0) * math.log(d["ratio"])
                for p, d in pillars.items()
                if p in weights and d.get("computed") and d.get("ratio"))
    rows = []
    for p, d in pillars.items():
        if p not in weights or not d.get("computed") or not d.get("ratio"):
            continue
        w = weights[p]
        contrib = w * math.log(d["ratio"])
        rows.append({"pillar": p, "weight": round(w, 4),
                     "ratio": round(d["ratio"], 4),
                     "log_contribution": round(contrib, 4),
                     "share_pct": round(contrib / total * 100.0, 1) if total else None})
    rows.sort(key=lambda r: (-abs(r["log_contribution"]), r["pillar"]))
    return rows


def indicator_contributions(pillars: Dict[str, Any],
                            composite: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Equal weight inside each pillar's geometric mean."""
    if not composite.get("computed"):
        return []
    weights = composite.get("weights") or {}
    rows = []
    for p, d in pillars.items():
        if p not in weights or not d.get("computed") or not d.get("ratio"):
            continue
        ratios = d.get("indicators") or {}
        n = len(ratios)
        if not n:
            continue
        internal = weights[p] / n
        for iid, ratio in ratios.items():
            if not ratio or ratio <= 0:
                continue
            rows.append({"pillar": p, "indicator": iid,
                         "ratio": round(ratio, 4),
                         "log_contribution": round(internal * math.log(ratio), 4)})
    rows.sort(key=lambda r: (-abs(r["log_contribution"]), r["indicator"]))
    return rows


def top_pillar(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    return rows[0] if rows else {"pillar": None, "share_pct": None}


__all__ = ["pillar_contributions", "indicator_contributions", "top_pillar"]
