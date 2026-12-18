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
#: Published H53 snapshot (data/reports/capability_index_v1_1_snapshot.json).
V1_1 = {
    "version": "cci-v1.1", "baseline_year": 2000, "latest_year": 2020,
    "coverage_fraction": 0.333, "pillars_used": 3,
    "cci_ind": 2.41, "cci_wld": 1.489,
    "guardrails": "BREACHED", "admissible": False,
    "retracted": [],
    "source": "H53 v1.1 snapshot (2026-12-10)",
}
#: Published H64 report (data/reports/capability_index_v1_2_snapshot.json).
V1_2 = {
    "version": "cci-v1.2", "baseline_year": 2000, "latest_year": 2020,
    "coverage_fraction": 0.556, "pillars_used": 5,
    "cci_ind": 3.007, "cci_wld": 1.306,
    "guardrails": "BREACHED", "admissible": False,
    "retracted": [],
    "source": "H64 v1.2 report (2026-12-11)",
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
    {"change": "v1.3 class integrity (H67)", "detail": "class-propagation validator over derived_from (bounded-derived inherits bounded unless documented exempt); internet_users_total reclassified scale->access_adoption; trademark_applications + electricity_production REVIEW-excluded (series break / implausible stored series); balanced fixed-reporter WLD aggregates headline alongside available-country sums; low-base verdicts on underlying quantities; space_objects_launched (UNOOSA via OWID, weak) held as second-series-pending"},
)

#: v1.2 statements retracted by v1.3 (visible, never used as current).
V1_3_RETRACTIONS = (
    "v1.2 IND infrastructure pillar 7.598 and composite 3.007 inflated by internet_users_total (bounded-derived share x population, ratio 109.1) — pillar dropped in v1.3",
    "v1.2 WLD technological 0.766 relied on trademark_applications series with an unexplained ~2015 break (balanced fixed-reporter ratio 0.194) — indicator REVIEW-excluded in v1.3",
    "v1.2 IND pace 5.68%/yr and baseline sensitivity inherit the infrastructure artefact — superseded by v1.3 pace/baseline tables",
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
        "retracted": list(V1_3_RETRACTIONS) if report["version"] == "cci-v1.3" else [],
        "source": "this report",
    }
    rows: List[Dict[str, Any]] = [dict(V0), dict(V1), dict(V1_1), dict(V1_2), row]
    return {"rows": rows, "change_log": list(CHANGE_LOG),
            "retraction_note": "retracted values stay visible and are never used as current"}


__all__ = ["build", "V0", "V1", "V1_1", "V1_2", "V1_3_RETRACTIONS", "CHANGE_LOG"]
