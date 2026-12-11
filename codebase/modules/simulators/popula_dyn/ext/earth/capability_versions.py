"""H53: version registry and change log (v0, v1, v1.1 side by side).

v0 and v1 are recorded published results, not recomputed here: recomputing them
would require the old code and data state. Their source documents are cited. v1.1
is the live report. A retracted value is marked, never deleted.
"""
from __future__ import annotations

from typing import Any, Dict, List

#: Published in the H44 completion report / H44 handout.
V0 = {
    "version": "cci-v0", "baseline_year": 1990, "latest_year": 2023,
    "coverage_fraction": 0.333, "pillars_used": 3,
    "cci_ind": 2.446, "cci_wld": 1.692,
    "guardrails": "PARTIAL", "admissible": None,
    "retracted": ["WLD composite: world-aggregate cache defect fixed in H49"],
    "source": "H44 completion report (2026-12-05)",
}
#: Published in the H49 handout / H49 completion report.
V1 = {
    "version": "cci-v1", "baseline_year": 2000, "latest_year": 2020,
    "coverage_fraction": 0.778, "pillars_used": 7,
    "cci_ind": 2.439, "cci_wld": 1.546,
    "guardrails": "BREACHED", "admissible": False,
    "retracted": [],
    "source": "H49 completion report (2026-12-08)",
}

CHANGE_LOG = (
    {"change": "indicator classes", "detail": "four classes: scale, access/adoption, rate/quality, inverse-risk"},
    {"change": "Scale Index membership", "detail": "only scale indicators enter the target-bearing index; bounded access/quality shares are floors/diagnostics"},
    {"change": "window", "detail": "v0 1990→2023; v1/v1.1 2000→2020 (common coverage)"},
    {"change": "world aggregate", "detail": "v0 WLD retracted after the H49 cache-defect fix"},
    {"change": "guardrails", "detail": "emissions reported per capita, per unit output and absolute; inequality carries observation count and noise flag"},
    {"change": "pace", "detail": "rolling windows of at least 15 years with a window-choice bootstrap band"},
    {"change": "reality check", "detail": "years-to-target at the observed pace range, arithmetic only"},
    {"change": "v1.2 guardrails (H64, D12=C)", "detail": "pre-registered two-part environment rule (intensity improves effectively AND absolute within 0% ceiling); admissibility counts concerns not variants; post-hoc disclosure with a/b/c sensitivity"},
    {"change": "v1.2 indicators (H64)", "detail": "added scientific_articles, trademark_applications, electricity_production (infrastructure scale); low-base smoothed exclusion for count indicators; proxy_quality on every registry row"},
)


def build(report: Dict[str, Any]) -> Dict[str, Any]:
    ind = report["ind"]
    comp = ind["composite"]
    row = {
        "version": report["version"], "baseline_year": ind["baseline_year"],
        "latest_year": ind["latest_year"],
        "coverage_fraction": comp["coverage_fraction"],
        "pillars_used": comp["pillars_used"],
        "cci_ind": comp.get("cci"), "cci_wld": report["wld"]["composite"].get("cci"),
        "guardrails": ind["guardrails"]["status"], "admissible": ind["admissible"],
        "retracted": [], "source": "this report",
    }
    rows: List[Dict[str, Any]] = [dict(V0), dict(V1), row]
    return {"rows": rows, "change_log": list(CHANGE_LOG),
            "retraction_note": "retracted values stay visible and are never used as current"}


__all__ = ["build", "V0", "V1", "CHANGE_LOG"]
