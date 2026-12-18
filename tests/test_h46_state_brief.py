"""H46 G1-G3/G5/G9: state brief is generated, measured, deterministic, honest."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
sys.path.insert(0, str(ROOT / "codebase"))

import state_brief as sb  # noqa: E402

TIMESTAMP_KEYS = {"measured_at", "generated_at"}


def _strip(obj):
    if isinstance(obj, dict):
        return {k: _strip(v) for k, v in obj.items() if k not in TIMESTAMP_KEYS}
    if isinstance(obj, list):
        return [_strip(x) for x in obj]
    return obj


def _cheap_sections(monkeypatch):
    monkeypatch.setattr(sb, "SECTIONS", (
        ("revenue", lambda: {"x": sb._m({"a": 1}, "test")}),
        ("work", lambda: {"decisions": sb._m({"D4": "CONFIRMED"}, "decisions.json")}),
    ))


def test_g1_regeneration_is_deterministic(monkeypatch):
    _cheap_sections(monkeypatch)
    first, second = sb.build_brief(), sb.build_brief()
    assert _strip(first) == _strip(second)


def test_g2_failed_probe_is_unknown_not_zero():
    def boom():
        raise RuntimeError("probe exploded")
    m = sb._probe("test:probe", boom)
    assert m["value"] is None and m["status"] == "unknown"
    assert "probe exploded" in m["reason"] and m["source"] == "test:probe"


def test_g2_failed_section_surfaces_in_unknowns(monkeypatch):
    def boom():
        raise ValueError("no db")
    monkeypatch.setattr(sb, "SECTIONS", (("broken", boom),))
    brief = sb.build_brief()
    assert brief["sections"]["broken"]["probe"]["status"] == "unknown"
    assert any(u["section"] == "broken" for u in brief["unknowns"])


def test_g3_all_section_groups_declared():
    names = {name for name, _ in sb.SECTIONS}
    assert names == {"revenue", "kernel", "ops", "security", "tests",
                     "docs", "index", "cost", "readiness", "rehearsal",
                     "rules", "mission", "work",
                     "safeguards"}  # rules H55, mission H69, safeguards H71


def test_g9_decisions_registry_matches_file(monkeypatch):
    monkeypatch.setattr(sb, "SECTIONS", (("work", sb.sec_work),))
    brief = sb.build_brief()
    got = brief["sections"]["work"]["decisions"]["value"]
    saved = json.loads(sb.DECISIONS.read_text())
    assert set(got) == set(saved["decisions"])
    assert got["D4"]["state"] == "CONFIRMED"


def test_markdown_puts_unknowns_first(monkeypatch):
    _cheap_sections(monkeypatch)
    md = sb.render_md(sb.build_brief())
    assert md.index("## Unknowns") < md.index("## Revenue")


def test_g5_freeze_guard_green_with_audit_entry():
    from scripts.ops import freeze_manifest as fm
    diff = fm.check()
    assert diff["changed"] == [] and diff["missing"] == []
    audit = json.loads(fm.AUDIT_LOG.read_text())
    changed = [path for entry in audit["entries"] for path in entry.get("changed", [])]
    assert "codebase/modules/digital_twins/calibration_engine.py" in changed
