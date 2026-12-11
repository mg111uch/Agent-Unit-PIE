"""H56 targets (e) provenance tiers, (f) data-use ledger, (g) claim ladder.

Why sequence/stateful for (e)/(f): tier = weakest contributor only emerges as
businesses accumulate; ledger disjointness is a pairwise property over the
whole slice set a sequence builds. (g) is example-property over the frozen
ladder (read-only). Rule links: (e) PR-06/C3-1/C4-1/C2-3; (f) PR-16/PR-17;
(g) PR-09/KRN-06 (frozen claim_strength, tests only).
"""
from __future__ import annotations

import sys
from pathlib import Path

import hypothesis.strategies as st
from hypothesis import given, settings
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule, run_state_machine_as_test

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "codebase"))

import h56_support  # noqa: E402,F401
from kernel.hypothesis import claim_strength as cs  # noqa: E402
from modules.common.provenance import Provenance, Scope, TruthTier  # noqa: E402
from modules.data_vault.adapters.ff_industrial_ingest import aggregate_businesses  # noqa: E402
from modules.data_vault.adapters.ff_sensor_ingest import observation_tier  # noqa: E402
from modules.data_vault.schema import Observation  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import ledger as use_ledger  # noqa: E402


class TierMachine(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        self.pool = []

    @rule(verified=st.booleans(), headcount=st.integers(0, 500))
    def add_business(self, verified, headcount):
        self.pool.append({
            "verification_status": "verified" if verified else "pending",
            "capacity": {"headcount": headcount, "shifts": 1, "offerings": ["x"]}})

    @rule(observer=st.sampled_from(["rep1", "rep2"]),
          confirmers=st.lists(st.sampled_from(["rep1", "rep2", "third", None]),
                              max_size=5),
          claimed=st.integers(0, 6))
    def observe(self, observer, confirmers, claimed):
        out = observation_tier({"reporter_id": observer, "confirmation_count": claimed},
                               confirmers)
        indep = {c for c in confirmers if c is not None and c != observer}
        assert out["independent"] == len(indep)
        want = TruthTier.OBSERVED if indep else TruthTier.PLACEHOLDER
        assert out["truth"] is want  # claimed count never promotes a tier

    @invariant()
    def aggregate_is_weakest(self):
        agg = aggregate_businesses(self.pool)
        want_all = bool(self.pool) and all(
            b["verification_status"] == "verified" for b in self.pool)
        assert agg["verified_all"] == want_all
        assert agg["network_firms_sample"] == (len(self.pool) or None)


@given(tier=st.sampled_from(list(TruthTier)), scope=st.sampled_from(list(Scope)))
@settings(max_examples=60)
def test_anchor_only_city_scope_observed_derived(tier, scope):
    value = None if tier is TruthTier.MISSING else 1
    prov = Provenance(value=value, source="h56", truth=tier, scope=scope,
                      timestamp="2026-01-01T00:00:00+00:00")
    obs = Observation(city_id="x", field="f", value=value, unit="u", year=2020,
                      scope=scope, provenance=prov, source_id="h56")
    assert obs.usable_as_anchor == (prov.usable_as_anchor and scope is Scope.CITY)
    if scope is Scope.SAMPLE or tier not in (TruthTier.OBSERVED, TruthTier.DERIVED):
        assert obs.usable_as_anchor is False


def _predicted_overlap(slices) -> bool:
    def ov(a, b):
        return not (a["years"][1] < b["years"][0] or b["years"][1] < a["years"][0])
    for i, a in enumerate(slices):
        for b in slices[i + 1:]:
            if a["source_id"] != b["source_id"] or a["variable"] != b["variable"]:
                continue
            if not ov(a, b):
                continue
            if a["use"] == "gate" and b["use"] == "gate":
                continue
            return True
    return False


class DataUseMachine(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        self.slices = []

    @rule(source=st.sampled_from(["s1", "s2"]), var=st.sampled_from(["v1", "v2"]),
          lo=st.integers(1990, 2020), span=st.integers(0, 10),
          use=st.sampled_from(["sourcing", "gate", "calibration"]))
    def add_slice(self, source, var, lo, span, use):
        row = {"source_id": source, "variable": var, "years": [lo, lo + span],
               "use": use, "parameter": f"p{len(self.slices)}",
               "gate": f"g{len(self.slices)}", "target": f"t{len(self.slices)}"}
        self.slices.append(row)

    @invariant()
    def overlap_detection_matches_spec(self):
        found = bool(use_ledger.overlaps(self.slices))
        assert found == _predicted_overlap(self.slices)


@given(seeds=st.integers(0, 6), n=st.integers(0, 120),
       requested=st.sampled_from(list(cs.LEVELS) + ["BOGUS", "validated_oos"]),
       fals_att=st.booleans(), fals_pass=st.booleans(),
       holdout=st.booleans(),
       metrics=st.dictionaries(st.sampled_from(["acc", "err"]),
                               st.floats(-1, 2, allow_nan=False), max_size=2))
@settings(max_examples=150)
def test_claim_ladder_never_exceeds_evidence(seeds, n, requested, fals_att,
                                             fals_pass, holdout, metrics):
    claim = {"claim_strength": requested, "seeds": seeds, "n": n,
             "falsification": {"attempted": fals_att, "passed": fals_pass},
             "oos": {"holdout": holdout, "metrics": metrics}}
    if str(requested).upper() not in cs.RANK:
        want = "HYPOTHESIS"  # frozen check() short-circuits unknown strengths
    elif seeds >= cs.min_seeds() and n >= cs.min_n():
        want = "REPLICATED"
        if fals_att and fals_pass:
            want = "FALSIFICATION_PASSED"
            if holdout and metrics and all(v >= 0 for v in metrics.values()):
                want = "VALIDATED_OOS"
    else:
        want = "HYPOTHESIS"
    verdict = cs.check(claim)
    assert verdict["effective"] == want
    assert cs.RANK[verdict["effective"]] <= cs.RANK["VALIDATED_OOS"]
    out = cs.enforce(claim)
    assert out["claim_strength"] == want
    req_rank = cs.RANK.get(str(requested).upper(), -1)
    if req_rank > cs.RANK[want]:
        assert out.get("claim_strength_downgraded")


def test_tier_state_machine():
    run_state_machine_as_test(TierMachine)


def test_datause_state_machine():
    run_state_machine_as_test(DataUseMachine)
