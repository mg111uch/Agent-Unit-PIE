"""H61 MANUAL->guard conversions (5): PR-14, PR-11, C2-5, C4-1, HI-01.
Each has a failing case (negative control) + a passing live case."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase" / "modules"))
sys.path.insert(0, str(ROOT / "scripts" / "ops"))

from modules.data_vault.anchor_guard import AnchorError, assert_anchorable  # noqa: E402


def test_fin04_ledger_busy_timeout_behavioral(tmp_path):
    from modules.economy import ledger
    con = ledger.connect(str(tmp_path / "eco.db"))
    try:
        assert con.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
        assert con.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
    finally:
        con.close()


def test_pr14_operator_login_guard_live_clean_and_catches(tmp_path):
    import operator_login_guard as guard
    assert guard.findings() == []
    (tmp_path / "codebase").mkdir()
    (tmp_path / "codebase" / "bad.py").write_text(
        "data = open(str(Path.home()) + '/.pie_operator').read()\n")
    found = guard.findings(tmp_path, allow=set())
    assert len(found) == 1 and "bad.py" in found[0]["file"]


def test_c2_5_imputed_tier_cannot_be_promoted():
    with pytest.raises(AnchorError):
        assert_anchorable({"x": {"truth": "imputed", "value": 1}})
    assert_anchorable({"x": {"truth": "observed", "value": 1}})  # passes


def test_pr11_sample_scope_never_anchors():
    with pytest.raises(AnchorError):
        assert_anchorable({"x": {"truth": "observed", "scope": "sample",
                                 "usable_as_anchor": False, "value": 5}})


def test_c4_1_bare_or_unprovenanced_row_raises():
    with pytest.raises(AnchorError):
        assert_anchorable({"x": 5})  # bare value, no provenance
    with pytest.raises(AnchorError):
        assert_anchorable({"x": {"value": 5}})  # provenance without truth


def _is_generated_header(text: str) -> bool:
    head = "\n".join(text.splitlines()[:3])
    return "**GENERATED**" in head and "do not hand-edit" in head


def test_hi01_generated_log_header():
    text = (ROOT / "system_devpt_reports/04_iteration_log.md").read_text(
        encoding="utf-8")
    assert _is_generated_header(text) is True
    assert _is_generated_header("# Iteration Log\n\n> hand edited\n") is False
    assert (ROOT / "scripts/dev/record_iteration.py").exists()
