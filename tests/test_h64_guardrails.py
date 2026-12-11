"""H64: preregistration hash, D12-C two-part concern counting, low-base, proxy."""
import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase" / "modules"))

from modules.simulators.popula_dyn.ext.earth import capability_index as ci  # noqa: E402
from modules.simulators.popula_dyn.ext.earth import capability_prereg as prereg  # noqa: E402
from modules.simulators.popula_dyn.ext.earth import capability_registry as reg  # noqa: E402
from modules.simulators.popula_dyn.ext.earth.capability_spec import CLASS_SPEC, PROXY_QUALITY  # noqa: E402


def test_prereg_valid_and_tamper_detected():
    doc = prereg.load_prereg()
    assert prereg.validate_prereg(doc) == []
    tampered = copy.deepcopy(doc)
    tampered["concerns"][0]["primary"]["absolute_ceiling_pct"] = 55.0
    assert any("sha256 mismatch" in p for p in prereg.validate_prereg(tampered))


def _variant(change, eff, noise=False):
    return {"change_pct": change, "effective_breach": eff,
            "noise": {"within_noise": noise}}


def test_two_part_rule_disagreement_case():
    variants = {"intensity": _variant(-20.38, False),
                "absolute": _variant(152.03, True),
                "per_capita": _variant(90.09, True)}
    assert prereg.environment_breach(variants, 0.0) is True
    sens = prereg.sensitivity_verdicts(variants, 0.0)
    assert sens == {"a_absolute_primary": True, "b_intensity_primary": False,
                    "c_two_part": True}
    ok = {"intensity": _variant(-20.0, False), "absolute": _variant(-5.0, False)}
    assert prereg.environment_breach(ok, 0.0) is False
    noisy = {"intensity": _variant(-20.0, False, noise=True),
             "absolute": _variant(-5.0, False)}
    assert prereg.environment_breach(noisy, 0.0) is True  # noise improvement doesn't count


def test_evaluate_counts_concerns_not_variants():
    conn = ci.connect()
    try:
        out = ci.guardrail_status(conn, "IND", 2000, 2020, {})
    finally:
        conn.close()
    assert [c["id"] for c in out["concerns"]] == ["mortality", "inequality", "environment"]
    assert out["effective_breaches"] <= 3
    assert set(out["sensitivity"]) == {"a_absolute_primary", "b_intensity_primary", "c_two_part"}
    assert out["prereg"]["problems"] == []
    assert len(out["emissions"]) == 3  # diagnostics still shown


def test_low_base_helpers():
    series = {1999: 4.0, 2000: 6.0, 2001: 5.0}
    assert ci.smoothed_baseline(series, 2000) == 5.0
    assert ci.passes_low_base("patent_applications", 500.0) is True
    assert ci.passes_low_base("patent_applications", 5.0) is False
    assert ci.passes_low_base("real_gdp_pwt", 0.001) is True  # non-count unrestricted


def test_internet_users_total_derivation():
    cache = {("internet_users_share", "IND"): {2000: 10.0},
             ("population", "IND"): {2000: 1000.0},
             ("internet_users_total", "IND"): {}}
    v = ci._indicator_value(None, "internet_users_total", "IND", 2000, cache)
    assert v == 100.0


def test_proxy_quality_coverage_and_validation():
    for iid in CLASS_SPEC:
        if iid not in PROXY_QUALITY:
            # default in proxy_quality() must still assign a valid quality
            from modules.simulators.popula_dyn.ext.earth.capability_spec import proxy_quality
            assert proxy_quality(iid)["quality"] in ("strong", "moderate", "weak")
    row = reg._class({"density": 0.5, "observations": 3}, "patent_applications")
    assert row["proxy_quality"] == "weak"
    bad = [{"id": "x", "status": "UNAVAILABLE", "proxy_quality": None}]
    problems = reg.validate_registry(bad)["problems"]
    assert any("proxy_quality" in p for p in problems)
