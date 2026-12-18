"""H51: backup/drill units are split, disabled by default, and FireFlow coverage
is reported honestly (configured-but-missing is an issue, unset is not)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from kernel.durability import backup_issues  # noqa: E402

DEPLOY = ROOT / "deploy"


def _read(name: str) -> str:
    return (DEPLOY / name).read_text(encoding="utf-8")


def test_backup_and_drill_units_are_split_and_disabled():
    backup, drill = _read("pie-backup.service"), _read("pie-drill.service")
    assert "backup.py --encrypt" in backup
    assert "--restore-drill" not in backup          # daily job never drills
    assert "FireFlow" in backup and "FIREFLOW_DIR" in backup
    assert "backup.py --restore-drill" in drill
    assert "healthcheck.py" in drill
    for unit in ("pie-backup.timer", "pie-drill.timer"):
        text = _read(unit)
        assert "Disabled" in text or "disabled" in text


def test_drill_timer_is_monthly():
    timer = _read("pie-drill.timer")
    assert "OnCalendar=*-*-01" in timer
    assert "Persistent=true" in timer


def _base(**kw):
    out = {"stale": False, "drill_stale": False,
           "off_machine": "SATISFIED /mnt/offsite"}
    out.update(kw)
    return out


def test_configured_fireflow_missing_from_backup_is_an_issue():
    issues = backup_issues(_base(
        fireflow_configured=True,
        fireflow={"status": "skipped", "reason": "FIREFLOW_DIR not set"}))
    assert any(i.startswith("fireflow source not backed up") for i in issues)
    assert any("FIREFLOW_DIR not set" in i for i in issues)


def test_fireflow_ok_is_not_an_issue_but_unresolved_is_red():
    # H66: an unresolved FireFlow path must be RED, never silently OK
    # (standing rule: no safeguard may depend on an unset variable
    # without turning red).
    ok = backup_issues(_base(fireflow_configured=True,
                             fireflow={"status": "ok", "files": 3}))
    assert not any("fireflow" in i for i in ok)
    unset = backup_issues(_base(fireflow_configured=False, fireflow=None))
    assert any(i.startswith("fireflow unresolved") for i in unset)


def test_stale_backup_and_drill_are_issues():
    issues = backup_issues(_base(stale=True, age_hours=95.3, drill_stale=True))
    assert any("backup stale" in i and "95.3" in i for i in issues)
    assert any("restore drill missing/stale" in i for i in issues)
