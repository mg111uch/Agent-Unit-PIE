"""H48: scratch pilot rehearsal (both variants, replay, 9 negative cases)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT))

from modules.economy import pilot_rehearsal  # noqa: E402
from modules.economy import rehearsal_support as rs  # noqa: E402
from scripts.ops import pie_scratch  # noqa: E402


@pytest.fixture()
def scratch(tmp_path):
    before = dict(os.environ)
    root = tmp_path / "pie_scratch_h48"
    root.mkdir()
    # H51 L10: earlier suites may leak PIE_DATA_ROOT; the guard must see ours.
    os.environ["PIE_DATA_ROOT"] = str(root / "data")
    yield root
    os.environ.clear()
    os.environ.update(before)


def test_guard_refuses_repo_data_and_repo_root():
    with pytest.raises(rs.GuardError):
        rs.assert_scratch(ROOT / "data")
    with pytest.raises(rs.GuardError):
        rs.assert_scratch(ROOT)


def test_cli_refuses_non_scratch_path(tmp_path, capsys):
    assert pilot_rehearsal.main(["--root", str(tmp_path / "plain")]) == 2
    assert "REFUSED" in capsys.readouterr().out


def test_both_variants_pass_with_replay_and_negatives(scratch):
    result = pilot_rehearsal.run_all(scratch)
    assert result["ok"] is True
    for variant in ("platform", "manual"):
        assert result["variants"][variant]["ok"] is True
        assert result["replay"][variant]["zero_duplicates"] is True
    assert len(result["negatives"]) == 9
    assert result["negatives_passed"] is True
    assert result["within_budget"] is True
    assert (scratch / "data" / "rehearsal" / "last_result.json").is_file()


def test_published_report_is_not_written_by_default(scratch):
    result = pilot_rehearsal.run_all(scratch)
    assert "published_result" not in result


def test_ff_leg_reports_blocked_without_command(monkeypatch):
    assert pie_scratch._ff_status({}).startswith("BLOCKED")
    monkeypatch.setattr(pie_scratch.shutil, "which", lambda _name: "/usr/bin/node")
    assert pie_scratch._ff_status(
        {"FF_START_CMD": "node server.js"}).startswith("READY")
    env = pie_scratch.ff_env({}, 5099)
    assert env["NODE_ENV"] == "test" and env["MONEY_MODE"] == "test"
    assert env["FIREFLOW_URL"].endswith(":5099")
