"""Source-presence guard for the tool-guard post-edit syntax gate."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_syntax_gate_present():
    text = (ROOT / ".opencode/plugins/tool-guard/index.ts").read_text()
    assert "export function syntaxCheck" in text
    assert "SYNTAX-FAIL" in text
    assert "preEdit" in text


def test_sqlite_dump_cap_present():
    text = (ROOT / ".opencode/plugins/tool-guard/index.ts").read_text()
    assert "export function sqliteDumpCap" in text
    assert "sqlite rows suppressed" in text
    assert "db_query_digest" in text


def test_frontend_map_and_check_hooks_present():
    text = (ROOT / ".opencode/plugins/tool-guard/index.ts").read_text()
    assert "export function frontendMapNote" in text
    assert "FRONTEND-MAP" in text and "ui_map" in text
    assert "export function frontendCheck" in text
    assert "UI-CHECK-FAIL" in text and "frontend_ops.py" in text
