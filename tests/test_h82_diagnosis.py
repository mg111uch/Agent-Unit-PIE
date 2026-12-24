"""H82: preregistration integrity, decomposition artifact, seed stability."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREREG = ROOT / "system_devpt_reports/sim_twn/H82_preregistration.md"
PREREG_SHA = "d4daf700fd5d77ba6e2ee48249f18eb5e275b54f14f055b5bc30a6c70c4ac6c1"
EXT_TREE_SHA = "0421bf2bf36071e040e3d8e60b8fe8a9cbc381b9d30f6ab2d99ca5cd40ba875f"


def test_preregistration_hash_pinned():
    assert hashlib.sha256(PREREG.read_bytes()).hexdigest() == PREREG_SHA
    text = PREREG.read_text(encoding="utf-8")
    for token in ("H-CAP", "H-TFP", "H-LAB", "H-CATCH", "Refuted", "0..19"):
        assert token in text


def test_decomposition_artifact_capital_dominant():
    d = json.loads((ROOT / "data/reports/h82_decomposition.json").read_text())
    gaps = d["gaps_vs_IND_1990_2014"]
    g5 = gaps["g5_origins_mean"]
    shares = g5["shares_of_abs_gap"]
    assert abs(sum(abs(v) for v in shares.values()) - 1.0) < 1e-6
    assert abs(shares["capital"]) > 0.5  # dominant, pre-registered threshold
    assert abs(shares["tfp"]) < 0.5 and abs(shares["labor_pc"]) < 0.5
    ind = d["observed"]["IND"]["1990-2014"]
    assert ind["capital"] > ind["tfp"] > 0  # IND growth is capital-led
    sub = d["model"]
    assert sub["urban_0_5"]["tfp_share_pc"] < sub["urban_15_20"]["tfp_share_pc"]


def test_seed_stability_artifact():
    d = json.loads((ROOT / "data/reports/h82_seed_stability.json").read_text())
    g10 = d["gates"]["G10"]
    assert g10["pass_rate"] == 0.2 and g10["class"] == "noisy" and g10["seeds"] == 20
    assert g10["wilson95"][0] <= 0.2 <= g10["wilson95"][1]
    g2 = d["gates"]["G2"]
    assert g2["pass_rate"] == 0.0 and g2["class"] == "stable"
    for gate in ("G1", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "G11"):
        assert d["gates"][gate]["class"] == "deterministic"
    assert d["determinism_checks"]["G1_multiple_repeat_equal"] is True
    assert d["determinism_checks"]["G5_origin_path_repeat_equal"] is True
    assert d["baseline_stamp"]["expected_passes"] == 3.2
    assert d["baseline_stamp"]["range"] == [3, 4]


def test_ext_tree_unchanged_by_diagnosis():
    root = ROOT / "codebase/modules/simulators/popula_dyn/ext"
    h = hashlib.sha256()
    for p in sorted(root.rglob("*.py")):
        if "__pycache__" in p.parts:
            continue
        h.update(str(p.relative_to(root)).encode() + b"\0"
                 + hashlib.sha256(p.read_bytes()).hexdigest().encode() + b"\n")
    assert h.hexdigest() == EXT_TREE_SHA


def test_run_gates_stamp_carries_seed_distribution():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "run_gates_h82", ROOT / "scripts/sim/engine/run_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    dist = mod._seed_distribution()
    assert dist is not None
    assert dist["expected_passes"] == 3.2 and dist["range"] == [3, 4]
    assert dist["stochastic_pass_rates"] == {"G2": 0.0, "G10": 0.2}
    assert dist["seeds"] == 20


def test_combine_reports_finds_handouts_not_combined():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "combine_reports", ROOT / "system_devpt_reports/sim_twn/combine_reports.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for n in (80, 81, 82):
        p = mod.find_handout(n)
        assert p is not None and "combined" not in p.name.lower(), n
        assert "pie_batch9_handouts" in str(p), n


def test_report_recommendation_and_amendment_adopted():
    text = (ROOT / "system_devpt_reports/sim_twn/H82_diagnosis_ii_report.md") \
        .read_text(encoding="utf-8")
    assert "WAIT" in text and "strike 2" in text.lower()
    assert "NOT applied" in text or "not applied" in text.lower()
    proto = (ROOT / "system_devpt_reports/sim_twn/D8prime_protocol_and_candidates.md") \
        .read_text(encoding="utf-8")
    assert "ADOPTED 2026-12-19" in proto
    assert "strike 2 NOT spent" in proto
