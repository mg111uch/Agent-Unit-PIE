"""council_run_index: canonical group classification + INDEX/MANIFEST + --check."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/dev"))

import council_run_index as idx  # noqa: E402


def test_classify_legacy_and_canonical_names():
    c = idx.classify
    assert c(Path("00_context/PIE-CTX-X.md")) == "00_context"
    assert c(Path("20_opinions/H_OUTPUT.md")) == "20_opinions"
    assert c(Path("X_INPUT_PASS1.md")) == "10_views"
    assert c(Path("G_ARCH_REVIEW.md")) == "20_opinions"   # blind opinion
    assert c(Path("C_BLIND_ASSESSMENT.md")) == "20_opinions"
    assert c(Path("X_REVIEW.md")) == "30_reviews"        # cross-review
    assert c(Path("X_VERIFY.md")) == "30_reviews"
    assert c(Path("C_SYNTHESIS.md")) == "40_synthesis"
    assert c(Path("CONSOLIDATED_REVIEW.md")) == "40_synthesis"
    assert c(Path("G001_IMPL_REPORT.md")) == "50_impl"
    assert c(Path("IMP_D_R3.md")) == "50_impl"
    assert c(Path("PlanFixes3.md")) == "prior_artifacts"
    assert c(Path("QUESTION.md")) == "00_context"
    assert c(Path("mystery_notes.md")) == "unclassified"


def test_write_and_check_index_roundtrip(tmp_path):
    run = tmp_path / "run"
    (run / "00_context").mkdir(parents=True)
    (run / "00_context/PIE-CTX-X.md").write_text("ctx\n")
    (run / "H_OUTPUT.md").write_text("opinion\n")
    (run / "C_SYNTHESIS.md").write_text("synth\n")
    (run / "notes.md").write_text("?\n")
    assert idx.write_index(run)["ok"]
    assert (run / "INDEX.md").exists() and (run / "RUN_INDEX.json").exists()
    groups = idx.groups_of(idx.inventory(run))
    assert groups["00_context"] == ["00_context/PIE-CTX-X.md"]
    assert groups["unclassified"] == ["notes.md"]
    assert idx.check_index(run)["ok"]
    (run / "notes.md").write_text("changed\n")
    drift = idx.check_index(run)
    assert not drift["ok"] and drift["drifted"] == ["notes.md"]
