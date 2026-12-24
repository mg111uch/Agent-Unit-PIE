"""IMP-D25 packet_probe: canonical fraction whitelist + citation resolution."""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _mod():
    spec = importlib.util.spec_from_file_location(
        "packet_probe", ROOT / "scripts/dev/packet_probe.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_probe_flags_strays_and_unresolved(tmp_path):
    mod = _mod()
    (tmp_path / "real.md").write_text("# real\n")
    canon = "archived 5/512 seed 7; replay 0/512"
    art = ("baseline 5/512 ok; stray 9/512 bad; see `real.md` exists, "
           "`missing/gone.md` does not")
    r = mod.probe_text(art, canon, tmp_path)
    assert not r["ok"]
    assert r["stray_fractions"] == ["9/512"]
    assert r["unresolved_refs"] == ["missing/gone.md"]


def test_probe_clean_artifact(tmp_path):
    mod = _mod()
    (tmp_path / "real.md").write_text("# real\n")
    r = mod.probe_text("only 5/512 and `real.md`", "5/512 canonical", tmp_path)
    assert r["ok"] and r["stray_fractions"] == [] and r["unresolved_refs"] == []


def test_probe_multi_canonical_union(tmp_path):
    mod = _mod()
    r = mod.probe_text("counts 5/512 and 55/47", ["5/512 canon", "55/47 canon"],
                       tmp_path)
    assert r["ok"] and not r["stray_fractions"]
    assert set(r["admitted_fractions"]) == {"5/512", "55/47"}


def test_probe_bare_paths_and_section_anchors(tmp_path):
    mod = _mod()
    (tmp_path / "a.md").write_text("# A\n\n## 1. Alpha\n\nbody\n")
    art = "see missing/be.md plus `a.md` §1 fine and `a.md` §9 bad"
    r = mod.probe_text(art, "5/512", tmp_path)
    assert "missing/be.md" in r["unresolved_bare_refs"]
    assert r["unresolved_sections"] == ["a.md §9"]


def test_probe_status_block_and_tokens(tmp_path):
    mod = _mod()
    art = ("---\nAC-G02: PARTIAL\nAC-X09: WRONGVALUE\n---\n"
           "fill ____ here\nHUMAN-FILL(date) ok\n`0c6577c8a22c990a` hash\n")
    src = "`AC-G02`: **PARTIAL** — rest"
    r = mod.probe_text(art, "5/512", tmp_path, src)
    assert r["status_block"]["AC-G02"] == "PARTIAL"
    assert any("AC-X09" in b for b in r["status_bad_enum"])
    assert not any("AC-G02" in m for m in r["status_mismatch"])
    assert len(r["bare_placeholders"]) == 1  # HUMAN-FILL line exempt
    assert r["untyped_hashes"] == ["0c6577c8a22c990a"]


def test_require_fields_register(tmp_path):
    mod = _mod()
    (tmp_path / "reg.md").write_text(
        "| ID | Owner | Date |\n|---|---|---|\n"
        "| REG-01 | m | HUMAN-FILL(date) |\n"
        "| REG-02 |  | 2026-12-18 |\n")
    r = mod.check_requirements(tmp_path, [("REG-01", "reg.md"),
                                          ("REG-02", "reg.md"),
                                          ("REG-03", "reg.md")])
    assert not r["ok"]
    assert r["blank_cells"] == ["REG-02"]
    assert r["missing_rows"] == ["REG-03"]


def test_require_fields_census_and_duplicate_warning(tmp_path):
    mod = _mod()
    (tmp_path / "reg.md").write_text(
        "| ID | Question | Evidence | Status |\n|---|---|---|---|\n"
        "| REG-01 | same question here | `a.md` §1 | OPEN |\n"
        "| REG-02 | same question here | `a.md` §1 | OPEN |\n"
        "| REG-03 | distinct other thing | `a.md` §1 | UNK-not-observed(x) |\n")
    (tmp_path / "a.md").write_text("# A\n\n## 1. Alpha\n")
    r = mod.check_requirements(tmp_path, [("REG-01", "reg.md"),
                                          ("REG-02", "reg.md"),
                                          ("REG-03", "reg.md")])
    assert r["token_census"]["reg.md"]["UNK-not-observed"] == 1
    assert any("REG-03" in v and "Status" in v for v in r["token_violations"])
    assert any("REG-01" in w and "REG-02" in w for w in r["duplicate_warnings"])
    assert not r["ok"]


def test_unresolved_symbols(tmp_path):
    mod = _mod()
    code = tmp_path / "codebase" / "pkg"
    code.mkdir(parents=True)
    (code / "m.py").write_text("def foo():\n    pass\n\nclass Bar:\n    pass\n")
    art = "call `m.foo()` ok; `m.missing_fn()` bad; `json.dumps(x)` stdlib skipped"
    assert mod.unresolved_symbols(art, tmp_path) == ["missing_fn"]


def test_ledger_check_json_paths(tmp_path):
    mod = _mod()
    (tmp_path / "led.json").write_text(
        '{"rows": [{"id": "R-05", "required": {"100x": 0.998}},'
        ' {"id": "R-10", "required": {"100x": null}}]}')
    r = mod.check_ledger(tmp_path, [
        "led.json#rows[id=R-05].required.100x=0.998",
        "led.json#rows[id=R-10].required.100x=0.5",
    ])
    assert r[0]["ok"] is True and r[0]["actual"] == 0.998
    assert r[1]["ok"] is False  # null required never matches a number


def test_snapshot_manifest_roundtrip(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "council_turn_init", ROOT / "scripts/dev/council_turn_init.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    d = tmp_path / "dir"
    d.mkdir()
    (d / "a.md").write_text("one\n")
    snap = mod.snapshot_manifest([d])
    assert mod.check_manifest(snap, [d])["ok"]
    (d / "a.md").write_text("changed\n")
    (d / "b.md").write_text("new\n")
    res = mod.check_manifest(snap, [d])
    assert not res["ok"] and res["changed"] and res["added"] == ["dir/b.md"]
