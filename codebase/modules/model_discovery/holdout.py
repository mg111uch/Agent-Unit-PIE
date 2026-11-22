"""Leave-one-city-out validation by tier for H12.

Two tables:

* the fitted H08 link catalog, so a refused LOCO is visible instead of hidden;
* aggregate outcomes that exist across the 20-city library (population,
  income, literacy, household size, sex ratio, caste share).

Features are chosen to be non-circular: the target never appears on the right
side, and fields that are identities of the target (for example
`density = population / area`) are avoided. Latest vault values are used, so a
Delhi row may be a projection; the report says which cities carry derived
targets.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from modules.model_discovery import fit, validation_lab
from modules.data_vault.store import VaultStore

VERSION = "holdout-v1"

OUTCOME_LINKS = (
    fit.LinkSpec("outcome_population", "population",
                 ("area_km2", "household_size", "literacy_rate"),
                 unit="people", truth="derived",
                 description="city population versus area and social profile"),
    fit.LinkSpec("outcome_nsdp_per_capita", "nsdp_per_capita",
                 ("population", "literacy_rate",
                  "workforce_participation_rate"),
                 unit="INR/person/year", truth="derived",
                 description="income versus size and human capital"),
    fit.LinkSpec("outcome_literacy_rate", "literacy_rate",
                 ("nsdp_per_capita", "household_size", "sex_ratio"),
                 unit="percent", truth="derived",
                 description="literacy versus income and household structure"),
    fit.LinkSpec("outcome_household_size", "household_size",
                 ("population", "literacy_rate", "sex_ratio"),
                 unit="people/household", truth="derived",
                 description="household size versus size and social profile"),
    fit.LinkSpec("outcome_sex_ratio", "sex_ratio",
                 ("nsdp_per_capita", "literacy_rate", "household_size"),
                 unit="females/1000 males", truth="derived",
                 description="sex ratio versus income and human capital"),
    fit.LinkSpec("outcome_sc_share", "sc_share",
                 ("nsdp_per_capita", "literacy_rate",
                  "workforce_participation_rate"),
                 unit="percent", truth="derived",
                 description="scheduled-caste share versus economy and work"),
)

OUTCOME_CATALOG = {link.link_id: link for link in OUTCOME_LINKS}


def _target_mix(dataset: fit.Dataset) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for row in dataset.rows:
        truth = str(row.get("target_truth"))
        out[truth] = out.get(truth, 0) + 1
    return dict(sorted(out.items()))


def _entry(link: fit.LinkSpec, dataset: fit.Dataset) -> Dict[str, Any]:
    report = fit.fit_link(dataset)
    report = validation_lab.select(report, dataset)
    winner = report.get("winner") or {}
    loco = winner.get("loco") or {}
    return {
        "link_id": link.link_id,
        "target": link.target,
        "features": list(link.features),
        "unit": link.unit,
        "cities": report.get("n_cities"),
        "rows": report.get("n_rows"),
        "target_truth_mix": _target_mix(dataset),
        "form": winner.get("form"),
        "selected_by": report.get("selected_by"),
        "in_sample": winner.get("in_sample"),
        "loco": loco,
        "loco_status": loco.get("status", "not_run"),
        "per_tier": loco.get("per_tier") or {},
        "limitations": _limitations(link, loco),
    }


def _limitations(link: fit.LinkSpec, loco: Dict[str, Any]) -> List[str]:
    notes = ["cross-sectional association, not a causal effect"]
    if loco.get("status") == "refused":
        notes.append(loco.get("reason") or "LOCO refused")
    if link.target in ("population", "nsdp_per_capita"):
        notes.append("latest vault value used; Delhi may contribute a projection")
    return notes


def run(store: Optional[VaultStore] = None, *,
        include_outcomes: bool = True) -> Dict[str, Any]:
    store = store or VaultStore()
    fitted = {}
    for link_id, link in fit.LINK_CATALOG.items():
        dataset = fit.load_dataset(store, link)
        fitted[link_id] = _entry(link, dataset)
    outcomes = {}
    if include_outcomes:
        for link_id, link in OUTCOME_CATALOG.items():
            dataset = fit.load_dataset(store, link)
            outcomes[link_id] = _entry(link, dataset)
    tiers = sorted({tier for table in (fitted, outcomes)
                    for entry in table.values()
                    for tier in (entry.get("per_tier") or {})})
    return {"version": VERSION,
            "minimum_loco_cities": validation_lab.MIN_LOCO_CITIES,
            "fitted_links": fitted,
            "outcome_links": outcomes,
            "tiers_seen": tiers,
            "note": ("LOCO by tier is a held-out city check; a refused entry "
                     "means fewer than four usable cities, never a pass")}


__all__ = ["VERSION", "OUTCOME_LINKS", "OUTCOME_CATALOG", "run"]
