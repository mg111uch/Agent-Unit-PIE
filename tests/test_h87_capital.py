"""H87: preregistration hash pin, diagnostics/oracle artefacts, verdicts, ext hash."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREREG_SHA256 = "d7bb81e7df7f604bf6e669ba624d5725206b463447022a119ee1f0cf153cad38"
EXT_HASH = "0421bf2bf36071e040e3d8e60b8fe8a9cbc381b9d30f6ab2d99ca5cd40ba875f"


def test_preregistration_hash_pinned():
    data = (ROOT / "system_devpt_reports/sim_twn/H87_preregistration.md").read_bytes()
    assert hashlib.sha256(data).hexdigest() == PREREG_SHA256


def test_diagnostics_initial_exact_accumulation_shortfall():
    d = json.loads((ROOT / "data/reports/h87_diagnostics.json").read_text())
    inited = [o for o in d["origins"] if not o["init_refused"]]
    assert len(inited) == 6
    for o in inited:  # vault init sets KY0 = observed national K/Y by construction
        assert abs(o["model_KY0"] / o["observed_KY_start"] - 1.0) < 1e-6
        assert o["model_implied_investment_share"] < 0.5 * o["observed_csh_mean"]
    refused = [o for o in d["origins"] if o["init_refused"]]
    assert [o["cutoff"] for o in refused] == [2024]  # flagged, not silent
    assert d["urban20"]["model_KY0"] < 1.0 < d["pwt_IND_KY_median_1990_2014"]


def test_oracle_bounds_k0_inert_and_urban_rescale_small():
    o = json.loads((ROOT / "data/reports/h87_oracle.json").read_text())
    mapes = [r["percap_mape"] for r in o["g5_oracle"]]
    assert max(mapes) - min(mapes) < 1e-4  # K0 scaling inert (bound ~0)
    assert mapes[1] == min(mapes) or abs(mapes[1] - 0.3092) < 0.001  # scorer sanity ~30.92%
    base, orc = o["urban_baseline"], o["urban_oracle"]
    assert abs(base["pc_growth_20y"] - 0.1754) < 0.002
    removed_pp = (base["pc_growth_20y"] - orc["pc_growth_20y"]) * 100
    assert removed_pp < 1.0  # 0.57pp of 13.31pp overshoot — H-CAL refuted clause (b)


def test_report_memo_and_cards_present():
    report = (ROOT / "system_devpt_reports/sim_twn/H87_capital_dynamics_report.md").read_text()
    for needle in ("H-K0 REFUTED", "H-KA SUPPORTED", "H-CAL REFUTED", "WAIT"):
        assert needle in report
    memo = (ROOT / "system_devpt_reports/sim_twn/H87_delhi_capital_proxy_memo.md").read_text()
    for needle in ("National K/Y", "state-level capital stock",
                   "Perpetual inventory", "Do nothing"):
        assert needle in memo
    d8 = (ROOT / "system_devpt_reports/sim_twn/D8prime_protocol_and_candidates.md").read_text()
    assert "K6a" in d8 and "K6b" in d8


def test_silent_fallback_register_surfaces_2024_refusal():
    # AC-G02: the H87-flagged 2024 init refusal must be OPEN in the register
    # (state_brief _open_sf surfaces OPEN rows) — never silent again.
    reg = (ROOT / "system_devpt_reports/silent_fallbacks.md").read_text()
    assert "| SF-16 |" in reg and "2024 G5" in reg
    sf16 = [ln for ln in reg.splitlines() if ln.startswith("| SF-16")][0]
    assert "| OPEN" in sf16
    d8 = (ROOT / "system_devpt_reports/sim_twn/D8prime_protocol_and_candidates.md").read_text()
    assert "Mechanism boundary (AC-G02" in d8 and "K6a" in d8


def test_ext_tree_unchanged_and_no_gate_change():
    ext = ROOT / "codebase/modules/simulators/popula_dyn/ext"
    h = hashlib.sha256()
    n = 0
    for f in sorted(ext.rglob("*.py")):
        if "__pycache__" in f.parts:
            continue
        h.update(str(f.relative_to(ext)).encode() + b"\0"
                 + hashlib.sha256(f.read_bytes()).hexdigest().encode() + b"\n")
        n += 1
    assert n == 143
    assert h.hexdigest() == EXT_HASH
