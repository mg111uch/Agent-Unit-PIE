"""Registry vocabulary for the Civilizational Capability Index (H44, H49).

Kept separate from computation so the pillar definitions, indicator provenance
rules and non-compensatory guardrails can be reviewed on their own. Nothing here
is a value: an indicator that is not stored is `UNAVAILABLE`, never zero.

H49 adds ten WDI/OWID indicators to reach 7 of 9 pillars, activates the
inequality and emissions guardrails, and attaches an explicit licence block
(name, URL, attribution, commercial-use note) to every indicator.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

VERSION = "cci-v1.3"
CLAIM_TIERS = ("OBSERVED_AGGREGATE", "DERIVED")
#: H53: four classes, kept deliberately small. Only `scale` indicators enter the
#: target-bearing Scale Index; bounded shares can inflate early ratios and cannot
#: carry multiplicative targets.
CLASSES = ("scale", "access_adoption", "rate_quality", "inverse_risk")
SCALE = "scale"
ACCESS = "access_adoption"
QUALITY = "rate_quality"
RISK = "inverse_risk"
#: Class metadata per indicator. `ceiling`/`floor` are natural or explicit
#: planning bounds; `None` means unbounded / no defensible bound. `direction` is
#: stated only where a direction is defensible.
CLASS_SPEC: Dict[str, Dict[str, Any]] = {
    "real_gdp_pwt": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "higher_better"},
    "capital_stock": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "higher_better"},
    "investment_share": {"class": QUALITY, "floor": 0, "ceiling": 1.0, "direction": "higher_better",
                         "note": "flow share; enters as a rate diagnostic, not a target-bearing scale"},
    "gdp_per_worker": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "higher_better"},
    "capital_per_worker": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "higher_better"},
    "labor_share": {"class": QUALITY, "floor": 0, "ceiling": 1.0, "direction": "higher_better",
                    "note": "share with no monotone welfare reading; direction is provisional"},
    "employment": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "higher_better"},
    "rd_expenditure_gdp": {"class": QUALITY, "floor": 0, "ceiling": 0.10,
                           "direction": "higher_better",
                           "note": "policy rate; 10% is a planning ceiling, not a natural bound"},
    "researchers_per_million": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "higher_better"},
    "high_tech_exports_share": {"class": QUALITY, "floor": 0, "ceiling": 100.0,
                                "direction": "higher_better",
                                "note": "composition share, not access; ambiguous"},
    "patent_applications": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "higher_better",
                            "note": "resident applications; quality differences not captured"},
    "trademark_applications": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "higher_better",
                               "note": "total trademark applications; counts differ in quality; H67 REVIEW — see REVIEW_INDICATORS (series break ~2015)"},
    "scientific_articles": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "higher_better",
                            "note": "journal article counts; field/quality mix not captured"},
    "electricity_production": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "higher_better",
                               "note": "physical generation account (kWh); H67 REVIEW — stored series implausible/declining and ends 2012, WDI EG.ELC.PROD.KH archived"},
    "internet_users_total": {"class": ACCESS, "floor": 0, "ceiling": None, "direction": "higher_better",
                             "note": "derived: internet_users_share x population; H67 reclassified to access_adoption — derived from a bounded share, inherits the bounded class (saturates at population); access-floor view, never target-bearing scale"},
    "manufacturing_va_const": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "higher_better"},
    "manufacturing_va_share": {"class": QUALITY, "floor": 0, "ceiling": 100.0,
                               "direction": "higher_better",
                               "note": "share of GDP; structural composition, not depth"},
    "energy_use_pc": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "ambiguous",
                      "note": "throughput rises with development but is not welfare; ambiguous"},
    "energy_production_pc": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "higher_better",
                             "bounded_exempt": "derived via energy_production (use_total x self-sufficiency factor): the bounded imports-share ancestor is a ratio of two unbounded levels; result is absolute per-capita production, unbounded as use grows — the share does not cap the level (H67 audit argument)"},
    "energy_self_sufficiency": {"class": QUALITY, "floor": 0, "ceiling": 100.0,
                                "direction": "higher_better"},
    "energy_imports_share": {"class": QUALITY, "floor": 0, "ceiling": 100.0,
                             "direction": "lower_better"},
    "renewable_energy_share": {"class": ACCESS, "floor": 0, "ceiling": 100.0,
                               "direction": "higher_better",
                               "note": "transition adoption; floor/milestone, excluded from Scale Index"},
    "electricity_access_share": {"class": ACCESS, "floor": 0, "ceiling": 100.0,
                                 "direction": "higher_better"},
    "internet_users_share": {"class": ACCESS, "floor": 0, "ceiling": 100.0,
                             "direction": "higher_better"},
    "death_rate": {"class": RISK, "floor": 0, "ceiling": None, "direction": "lower_better"},
    "population": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "neutral",
                   "note": "denominator helper; not in a pillar"},
    "energy_use_total": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "neutral"},
    "energy_production": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "higher_better",
                          "bounded_exempt": "use_total x (1 - imports_share/100): bounded factor is production/use ratio of two unbounded levels; result is absolute production, unbounded as use grows (H67 audit argument)"},
    "gini": {"class": RISK, "floor": 0, "ceiling": 100.0, "direction": "lower_better"},
    "co2_per_capita": {"class": RISK, "floor": 0, "ceiling": None, "direction": "lower_better"},
    "space_objects_launched": {"class": SCALE, "floor": 0, "ceiling": None, "direction": "higher_better",
                               "note": "annual objects launched (UNOOSA via OWID); weak proxy — counts conflate constellations with capability (H67)"},
}

#: H67 REVIEW exclusions: declared scale but excluded from the Scale Index
#: geometric mean until the stored series is explained/repaired. Reasons are
#: evidence-bound (fixed-reporter balanced panels + stored-unit audits), never
#: tuned to move the composite.
REVIEW_INDICATORS: Dict[str, str] = {
    "trademark_applications": (
        "series break ~2015 unexplained: fixed-reporter (85 countries, "
        "2000-2019) balanced ratio 0.194 ~= unbalanced 0.204, so not a "
        "composition effect; source_id constant (wdi_ip_tmk_totl), reporter "
        "count stable, levels implausible as annual applications (H67)"),
    "electricity_production": (
        "stored EG.ELC.PROD.KH series implausible and declining (IND "
        "2.19e13->1.16e13 kWh 2000-2011 while real generation grew; series "
        "ends 2012; WDI code now archived/not found) (H67)"),
}
#: Indicators whose class or direction is not clean. Listed, never silently
#: forced into a class.
AMBIGUOUS = {
    "energy_use_pc": "scale quantity, but throughput is not welfare; direction left ambiguous",
    "patent_applications": "counts differ in quality and residency; scale proxy only",
    "trademark_applications": "application counts differ in filings strategy and grants; scale proxy only",
    "scientific_articles": "counts differ by field and venue quality; scale proxy only",
    "high_tech_exports_share": "bounded composition share, not access or depth",
    "labor_share": "bounded share; higher is not monotone welfare",
    "investment_share": "policy rate, not a capability level",
    "rd_expenditure_gdp": "policy input; 10% ceiling is a planning convention",
    "renewable_energy_share": "transition adoption with a natural ceiling",
    "electricity_production": "stored series implausible/declining, ends 2012; WDI series archived (H67 REVIEW)",
    "internet_users_total": "derived from bounded share; saturates at population (H67 access reclass)",
}


#: H64 proxy quality per indicator: how directly the series measures the
#: capability it stands for. Weak proxies can never be a pillar's only scale
#: indicator alone — with <2 scale indicators the pillar is not counted anyway.
PROXY_QUALITY: Dict[str, Dict[str, str]] = {
    "real_gdp_pwt": {"quality": "strong", "note": "direct real output account (PWT)"},
    "capital_stock": {"quality": "strong", "note": "direct produced-capital account (PWT)"},
    "investment_share": {"quality": "moderate", "note": "flow share; policy rate not capability level"},
    "gdp_per_worker": {"quality": "moderate", "note": "derived output per worker; composition-sensitive"},
    "capital_per_worker": {"quality": "moderate", "note": "derived capital depth per worker"},
    "labor_share": {"quality": "moderate", "note": "income share; no monotone welfare reading"},
    "employment": {"quality": "strong", "note": "direct labour-force level count (PWT)"},
    "rd_expenditure_gdp": {"quality": "moderate", "note": "input intensity, not research output"},
    "researchers_per_million": {"quality": "moderate", "note": "headcount density; output quality not captured"},
    "high_tech_exports_share": {"quality": "weak", "note": "composition share; value/quality not captured"},
    "patent_applications": {"quality": "weak", "note": "counts differ in quality/residency; counts are not capability"},
    "trademark_applications": {"quality": "weak", "note": "application counts; grants/quality not captured"},
    "scientific_articles": {"quality": "moderate", "note": "publication counts; field mix and quality not captured"},
    "manufacturing_va_const": {"quality": "strong", "note": "direct constant-price production account"},
    "manufacturing_va_share": {"quality": "moderate", "note": "composition share, not depth"},
    "energy_use_pc": {"quality": "weak", "note": "throughput per capita; welfare/capability reading ambiguous"},
    "energy_production_pc": {"quality": "moderate", "note": "production per capita; throughput proxy"},
    "energy_self_sufficiency": {"quality": "moderate", "note": "ratio diagnostic, not a level"},
    "energy_imports_share": {"quality": "moderate", "note": "dependence share diagnostic"},
    "renewable_energy_share": {"quality": "moderate", "note": "transition adoption share"},
    "electricity_access_share": {"quality": "strong", "note": "direct access measure with natural ceiling"},
    "internet_users_share": {"quality": "strong", "note": "direct adoption measure with natural ceiling"},
    "death_rate": {"quality": "strong", "note": "direct mortality rate"},
    "population": {"quality": "strong", "note": "denominator helper, direct count"},
    "energy_use_total": {"quality": "strong", "note": "direct physical energy account"},
    "energy_production": {"quality": "strong", "note": "direct physical production account"},
    "electricity_production": {"quality": "strong", "note": "direct physical generation account (kWh)"},
    "internet_users_total": {"quality": "moderate", "note": "derived share x population; inherits share definition"},
    "gini": {"quality": "strong", "note": "direct inequality measure"},
    "co2_per_capita": {"quality": "strong", "note": "direct emissions per capita account"},
    "space_objects_launched": {"quality": "weak", "note": "launch counts conflate constellations with capability"},
}


def proxy_quality(indicator: str) -> Dict[str, str]:
    return dict(PROXY_QUALITY.get(indicator,
                                  {"quality": "moderate", "note": "no explicit proxy assessment"}))


def class_spec(indicator: str) -> Dict[str, Any]:
    return dict(CLASS_SPEC.get(indicator, {"class": QUALITY, "floor": None,
                                           "ceiling": None, "direction": "ambiguous"}))


indicator_class = class_spec


def scale_indicators() -> tuple:
    return tuple(i for i, s in CLASS_SPEC.items() if s["class"] == SCALE)


def access_indicators() -> tuple:
    return tuple(i for i, s in CLASS_SPEC.items() if s["class"] == ACCESS)


def quality_indicators() -> tuple:
    return tuple(i for i, s in CLASS_SPEC.items() if s["class"] == QUALITY)


def risk_indicators() -> tuple:
    return tuple(i for i, s in CLASS_SPEC.items() if s["class"] == RISK)


def _ancestors(indicator: str) -> set:
    """Transitive `inputs` closure over the INDICATORS derivation graph."""
    seen, stack = set(), list(INDICATORS.get(indicator, {}).get("inputs") or [])
    while stack:
        cur = stack.pop()
        if cur in seen:
            continue
        seen.add(cur)
        stack.extend(INDICATORS.get(cur, {}).get("inputs") or [])
    return seen


def lineage_audit() -> list:
    """H67: derivation lineage + class verdict for every pillar indicator."""
    rows = []
    for pid, pillar in PILLARS.items():
        for iid in pillar["indicators"]:
            spec = INDICATORS.get(iid, {})
            cs = CLASS_SPEC.get(iid, {})
            bounded = sorted(a for a in _ancestors(iid)
                             if CLASS_SPEC.get(a, {}).get("ceiling") is not None)
            if iid in REVIEW_INDICATORS:
                verdict = "REVIEW (excluded from Scale Index)"
            elif cs.get("class") == SCALE and bounded and not cs.get("bounded_exempt"):
                verdict = "VIOLATION (bounded-derived declared scale)"
            elif cs.get("class") == SCALE and cs.get("bounded_exempt"):
                verdict = "scale (bounded ancestor documented exempt)"
            elif cs.get("class") == SCALE:
                verdict = "scale"
            else:
                verdict = f"{cs.get('class')} (not target-bearing)"
            rows.append({"indicator": iid, "pillar": pid,
                         "class": cs.get("class"), "status": spec.get("status"),
                         "inputs": list(spec.get("inputs") or []),
                         "bounded_ancestors": bounded,
                         "bounded_exempt": bool(cs.get("bounded_exempt")),
                         "review": iid in REVIEW_INDICATORS,
                         "verdict": verdict})
    return rows


def validate_class_propagation() -> list:
    """H67 §4.1: a scale indicator derived from any bounded input (ceiling
    not None) inherits the bounded class unless a documented exemption
    argument is recorded in CLASS_SPEC. REVIEW indicators are excluded
    downstream and do not fail this check."""
    problems = []
    for iid, cs in CLASS_SPEC.items():
        if cs.get("class") != SCALE or iid in REVIEW_INDICATORS:
            continue
        if cs.get("ceiling") is not None:
            problems.append(f"{iid}: bounded indicator (ceiling "
                            f"{cs['ceiling']}) declared scale")
        bounded = sorted(a for a in _ancestors(iid)
                         if CLASS_SPEC.get(a, {}).get("ceiling") is not None)
        if bounded and not cs.get("bounded_exempt"):
            problems.append(f"{iid}: scale but derived from bounded "
                            f"{bounded} without bounded_exempt argument")
    return problems

#: 2000 is the first year every covered pillar has a non-zero observation;
#: 1990 and 2010 are still reported as baseline sensitivity.
DEFAULT_BASELINE = 2000
MIN_PILLARS = 3
MIN_INDICATORS_PER_PILLAR = 2
DRAWS = 1000
SEED = 42
#: J4: a guardrail breach flips the composite to NOT ADMISSIBLE. The tolerance is
#: explicit (0%); the threshold method is kept because no external SLA exists.
GUARDRAIL_TOLERANCE = 0.0

#: Recommended v1 pillars. A pillar with fewer than two stored indicators stays
#: UNAVAILABLE and carries a proposal for what would have to be collected.
PILLARS: Dict[str, Dict[str, Any]] = {
    "economic_capacity": {"label": "Economic capacity",
                          "indicators": ["real_gdp_pwt", "capital_stock", "investment_share"]},
    "human_productivity": {"label": "Human productivity",
                           "indicators": ["gdp_per_worker", "capital_per_worker", "labor_share"]},
    "scientific_capability": {"label": "Scientific capability",
                              "indicators": ["rd_expenditure_gdp", "researchers_per_million", "scientific_articles"]},
    "technological_capability": {"label": "Technological capability",
                                 "indicators": ["high_tech_exports_share", "patent_applications", "trademark_applications"]},
    "industrial_capacity": {"label": "Industrial capacity",
                            "indicators": ["manufacturing_va_const", "manufacturing_va_share"]},
    "energy_and_resources": {"label": "Energy & resources",
                             "indicators": ["energy_use_pc", "energy_production_pc",
                                            "energy_self_sufficiency", "renewable_energy_share"]},
    "infrastructure": {"label": "Infrastructure",
                       "indicators": ["electricity_access_share", "internet_users_share", "electricity_production", "internet_users_total"]},
    "civilizational_resilience": {"label": "Civilizational resilience",
                                  "indicators": ["death_rate"],
                                  "method": "Add a second health/adaptation series (e.g. healthy life expectancy) to reach two indicators."},
    "space_capability": {"label": "Space capability",
                         "indicators": ["space_objects_launched"],
                         "method": "Launches held since H67 (UNOOSA via OWID, weak proxy); a second series (payload mass / space-budget share) is still needed before this pillar can be computed (≥2 scale rule)."},
}

#: Raw indicators stored in `country_accounts.db`. `status` is the registry
#: status; DERIVED rows list their inputs instead of a direct sha256.
INDICATORS: Dict[str, Dict[str, Any]] = {
    "real_gdp_pwt": {"pillar": "economic_capacity", "unit": "million 2017 US$ (PWT)", "status": "AVAILABLE"},
    "capital_stock": {"pillar": "economic_capacity", "unit": "million 2017 US$ (PWT)", "status": "AVAILABLE"},
    "investment_share": {"pillar": "economic_capacity", "unit": "share of GDP", "status": "AVAILABLE"},
    "gdp_per_worker": {"pillar": "human_productivity", "unit": "2017 US$ per worker",
                       "status": "DERIVED", "inputs": ["real_gdp_pwt", "employment"]},
    "capital_per_worker": {"pillar": "human_productivity", "unit": "2017 US$ per worker",
                           "status": "DERIVED", "inputs": ["capital_stock", "employment"]},
    "labor_share": {"pillar": "human_productivity", "unit": "share of GDP", "status": "AVAILABLE"},
    "employment": {"pillar": "human_productivity", "unit": "millions", "status": "AVAILABLE"},
    "rd_expenditure_gdp": {"pillar": "scientific_capability", "unit": "% of GDP", "status": "AVAILABLE"},
    "researchers_per_million": {"pillar": "scientific_capability", "unit": "per million people", "status": "AVAILABLE"},
    "high_tech_exports_share": {"pillar": "technological_capability", "unit": "% of manufactured exports", "status": "AVAILABLE"},
    "patent_applications": {"pillar": "technological_capability", "unit": "applications (residents)", "status": "AVAILABLE"},
    "trademark_applications": {"pillar": "technological_capability", "unit": "applications (total)", "status": "AVAILABLE"},
    "scientific_articles": {"pillar": "scientific_capability", "unit": "articles", "status": "AVAILABLE"},
    "electricity_production": {"pillar": "infrastructure", "unit": "kWh", "status": "AVAILABLE"},
    "internet_users_total": {"pillar": "infrastructure", "unit": "users",
                             "status": "DERIVED", "inputs": ["internet_users_share", "population"]},
    "manufacturing_va_const": {"pillar": "industrial_capacity", "unit": "constant 2015 US$", "status": "AVAILABLE"},
    "manufacturing_va_share": {"pillar": "industrial_capacity", "unit": "% of GDP", "status": "AVAILABLE"},
    "energy_use_pc": {"pillar": "energy_and_resources", "unit": "kg oil equivalent per person", "status": "AVAILABLE"},
    "energy_production_pc": {"pillar": "energy_and_resources", "unit": "kg oil equivalent per person",
                             "status": "DERIVED", "inputs": ["energy_production", "population"]},
    "energy_self_sufficiency": {"pillar": "energy_and_resources", "unit": "percent of energy use",
                                "status": "DERIVED", "inputs": ["energy_imports_share"]},
    "energy_imports_share": {"pillar": "energy_and_resources", "unit": "percent of energy use", "status": "AVAILABLE"},
    "renewable_energy_share": {"pillar": "energy_and_resources", "unit": "% of final energy", "status": "AVAILABLE"},
    "electricity_access_share": {"pillar": "infrastructure", "unit": "% of population", "status": "AVAILABLE"},
    "internet_users_share": {"pillar": "infrastructure", "unit": "% of population", "status": "AVAILABLE"},
    "death_rate": {"pillar": "civilizational_resilience", "unit": "deaths per 1,000 people",
                   "status": "AVAILABLE", "inverse": True},
    "population": {"pillar": "economic_capacity", "unit": "people", "status": "AVAILABLE"},
    "energy_use_total": {"pillar": "energy_and_resources", "unit": "kg oil equivalent", "status": "DERIVED",
                         "inputs": ["energy_use_pc", "population"]},
    "energy_production": {"pillar": "energy_and_resources", "unit": "kg oil equivalent", "status": "DERIVED",
                          "inputs": ["energy_use_total", "energy_imports_share"]},
    # Guardrail indicators: not part of any pillar and never in the composite.
    "gini": {"pillar": None, "unit": "Gini index (0-100)", "status": "AVAILABLE", "role": "guardrail"},
    "co2_per_capita": {"pillar": None, "unit": "tonnes CO2 per person", "status": "AVAILABLE", "role": "guardrail"},
    "space_objects_launched": {"pillar": "space_capability", "unit": "objects launched per year",
                               "status": "AVAILABLE"},
}

#: Indicators that determine the latest common year. Guardrails excluded because
#: Gini is sporadic and must never shorten the window.
COMPOSITE_RAW = ("real_gdp_pwt", "capital_stock", "investment_share",
                 "employment", "labor_share", "energy_use_pc", "energy_imports_share",
                 "rd_expenditure_gdp", "researchers_per_million",
                 "patent_applications",
                 "manufacturing_va_const", "manufacturing_va_share",
                 "electricity_access_share", "internet_users_share",
                 "renewable_energy_share")
#: Ratio aggregates for the reporting world: numerator/denominator sums.
RATIO_AGG = {
    "gdp_per_worker": ("real_gdp_pwt", "employment"),
    "capital_per_worker": ("capital_stock", "employment"),
    "energy_use_pc": ("energy_use_total", "population"),
    "energy_production_pc": ("energy_production", "population"),
}
#: GDP-weighted or population-weighted mean of a share (weight, value).
WEIGHTED_MEAN = {
    "investment_share": ("real_gdp_pwt", "investment_share"),
    "labor_share": ("real_gdp_pwt", "labor_share"),
    "energy_imports_share": ("energy_use_total", "energy_imports_share"),
    "death_rate": ("population", "death_rate"),
    "rd_expenditure_gdp": ("gdp_current", "rd_expenditure_gdp"),
    "researchers_per_million": ("population", "researchers_per_million"),
    "renewable_energy_share": ("energy_use_total", "renewable_energy_share"),
    "manufacturing_va_share": ("gdp_current", "manufacturing_va_share"),
    "high_tech_exports_share": ("exports", "high_tech_exports_share"),
    "internet_users_share": ("population", "internet_users_share"),
    "electricity_access_share": ("population", "electricity_access_share"),
    "gini": ("population", "gini"),
    "co2_per_capita": ("population", "co2_per_capita"),
}
#: World-only helper indicators. Empty in v1: shares are weighted means above.
#: H64: internet_users_total derived at world level as weighted share x world pop.
WORLD_HELPERS: Dict[str, Any] = {
    "internet_users_total": ("internet_users_share", "population", "share_of"),
}
GUARDRAILS = (
    {"id": "mortality", "indicator": "death_rate", "direction": "lower_better",
     "threshold_method": "not worse than the baseline year", "tolerance": 0.0,
     "threshold_status": "UNSOURCED", "assessed": True},
    {"id": "inequality", "indicator": "gini", "direction": "lower_better",
     "threshold_method": "not worse than the baseline year", "tolerance": 0.0,
     "threshold_status": "UNSOURCED", "assessed": True},
    {"id": "emissions", "indicator": "co2_per_capita", "direction": "lower_better",
     "threshold_method": "not worse than the baseline year", "tolerance": 0.0,
     "threshold_status": "UNSOURCED", "assessed": True},
)
#: H53: emissions are reported three ways. A breach on any variant counts; an
#: intensity improvement never offsets an absolute or per-capita increase.
EMISSION_VARIANTS = (
    {"id": "per_capita", "label": "per capita", "unit": "tonnes CO2 per person"},
    {"id": "intensity", "label": "per unit output", "unit": "tonnes CO2 per million 2017 US$"},
    {"id": "absolute", "label": "absolute", "unit": "tonnes CO2"},
)
#: H53 noise rule: a breach is "within noise" when fewer than 5 annual
#: observations exist, or the 95% OLS interval on the change straddles zero.
NOISE_MIN_OBS = 5
NOISE_Z = 1.96
#: Sparse data does not neutralise a large breach: below this change a short
#: series is treated as within noise; above it the breach is effective.
NOISE_MAX_CHANGE_PCT = 10.0
#: Rolling-window pace and bootstrap band.
PACE_MIN_YEARS = 15
PACE_BOOTSTRAP = 1000
PACE_SEED = 42
#: H53 D9 options memo (proposal, not a decision).
D9_MEMO = "system_devpt_reports/sim_twn/D9_capability_targets_memo.md"
#: Next data batch candidates (space, resilience, materials). These are gaps,
#: not indicators: no source is added by H53.
NEXT_BATCH = (
    {"id": "space_capability", "label": "Space capability", "indicators_held": 1,
     "value_of_information": "high",
     "why": "launches held since H67 (weak proxy); payload mass/budget still unmeasured — pillar cannot compute on one series",
     "would_unblock": "space launch and payload-mass comparison"},
    {"id": "civilizational_resilience", "label": "Civilizational resilience",
     "indicators_held": 1, "value_of_information": "high",
     "why": "one health series; adaptation and recovery are unmeasured",
     "would_unblock": "resilience floor and mortality guardrail breadth"},
    {"id": "materials_intensity", "label": "Materials intensity", "indicators_held": 0,
     "value_of_information": "medium",
     "why": "no material-flow series; resource decoupling cannot be checked",
     "would_unblock": "materials/energy decoupling diagnostics"},
)

#: J2: explicit licence blocks. `retrieved_at` is filled from the stored row so
#: it is evidence, not a constant typed here.
LICENCES: Dict[str, Dict[str, str]] = {
    "wdi": {"name": "World Bank Open Data (WDI)", "spdx": "CC-BY-4.0",
            "url": "https://datacatalog.worldbank.org/public-licenses",
            "attribution": "World Bank, World Development Indicators",
            "commercial_use": "permitted with attribution"},
    "pwt_110": {"name": "Penn World Table 11.0", "spdx": "CC-BY-4.0",
                "url": "https://www.rug.nl/ggdc/productivity/pwt/",
                "attribution": "Feenstra, Inklaar & Timmer (2015), PWT 11.0",
                "commercial_use": "permitted with attribution"},
    "owid": {"name": "Our World in Data", "spdx": "CC-BY-4.0",
             "url": "https://ourworldindata.org/licences",
             "attribution": "Our World in Data; CO2: Global Carbon Budget",
             "commercial_use": "permitted with attribution"},
}
LICENCE_FIELDS = ("name", "url", "attribution", "commercial_use", "spdx")


def licence_family(source_id: Optional[str]) -> Optional[str]:
    if not source_id:
        return None
    if source_id.startswith("wdi_"):
        return "wdi"
    if source_id.startswith("derived:wdi"):
        return "wdi"
    if source_id == "pwt_110":
        return "pwt_110"
    if source_id.startswith("owid_"):
        return "owid"
    return None


def licence_block(source_id: Optional[str], retrieved_at: Optional[str] = None) -> Optional[Dict[str, str]]:
    family = licence_family(source_id)
    if family is None:
        return None
    block = dict(LICENCES[family])
    block["source_id"] = source_id
    block["retrieved_at"] = retrieved_at
    return block


def licence(source_id: Optional[str]) -> str:
    family = licence_family(source_id)
    if family is None:
        return "UNKNOWN"
    block = LICENCES[family]
    return f"{block['spdx']} ({block['name']})"
