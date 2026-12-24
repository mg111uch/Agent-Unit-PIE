"""Tests for Phase 2 generators: PLAN_STATE sidecar + data budget check."""
from __future__ import annotations

import importlib.util
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _synthetic_db(path: Path) -> Path:
    con = sqlite3.connect(path)
    con.execute(
        "CREATE TABLE semantic_nodes ("
        "node_id TEXT PRIMARY KEY, node_type TEXT, title TEXT, content TEXT, "
        "metadata_json TEXT, topic_id TEXT)")
    rows = [
        ("node_h01", "Handout H01", '{"kind":"handout_log","handout":"H01",'
         '"title":"Base, conventions, guards","date":"2026-11-08",'
         '"body":"- first decision line\\n- second line"}', "project_history"),
        ("node_h26", "Handout H26",
         '{"kind":"handout_log","handout":"H26",'
         '"title":"Calibration, identifiability, parsimony",'
         '"date":"2026-11-23","body":"Decision budget\\nMore notes"}',
         "project_history"),
        ("node_h44", "Handout H44",
         '{"kind":"handout_log","handout":"H44",'
         '"title":"Civilizational Capability Index v0","date":"2026-12-05",'
         '"body":"| H44 | Civilizational Capability Index v0 | '
         'partial (measurement only) | 2026-12-05 |"}',
         "project_history"),
        ("node_d001", "Handout D_001",
         '{"kind":"handout_log","handout":"D_001",'
         '"title":"Close-prep operational verification",'
         '"date":"2026-12-17","body":"| D_001 | '
         'Close-prep operational verification | **complete** | '
         '2026-12-17 |"}', "project_history"),
        ("node_d002", "Handout D_002",
         '{"kind":"handout_log","handout":"D_002",'
         '"title":"Truth-sync / RIDS residual close-out",'
         '"date":"2026-12-17","body":"| D_002 | Truth-sync / RIDS '
         'residual close-out | **complete** | 2026-12-17 | '
         'Full detail verbatim |"}', "project_history"),
        ("other_topic", "Other", '{"kind":"handout_log","handout":"H99",'
         '"title":"Ignore","date":"2026-12-19","body":"x"}', "other"),
        ("other_kind", "Other kind", '{"kind":"decision","handout":"H98"}',
         "project_history"),
        ("bad_json", "Bad", "{not json", "project_history"),
    ]
    con.executemany(
        "INSERT INTO semantic_nodes "
        "(node_id,node_type,title,content,metadata_json,topic_id) "
        "VALUES (?,?,?,?,?,?)",
        [(nid, "argument", title, "", md, topic)
         for nid, title, md, topic in rows])
    con.commit()
    con.close()
    return path


def _plan_text(cells_list: list[list[str]]) -> str:
    lines = ["# PLAN_STATE", "",
             "| ID | Title | Status | Date | Notes / deviations |",
             "|---|---|---|---|---|"]
    for cells in cells_list:
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def _clear(capsys):
    captured = capsys.readouterr()
    return captured.out


def test_gen_plan_state_renders_synthetic_nodes(tmp_path, capsys):
    mod = _load("gen_plan_state_t", "scripts/dev/gen_plan_state.py")
    db = _synthetic_db(tmp_path / "kernel.db")
    out = tmp_path / "PLAN_STATE.generated.md"
    rc = mod.main(["--db", str(db), "--out", str(out)])
    assert rc == 0
    summary = json.loads(_clear(capsys))
    assert summary["ok"] is True and summary["rows"] == 5

    text = out.read_text()
    assert "GENERATED sidecar" in text
    assert "PLAN_STATE.md" in text
    assert "remains authoritative until the migration decision" in text
    assert "| H01 | Base, conventions, guards | — | 2026-11-08 | - first decision line |" in text
    assert "| H26 | Calibration, identifiability, parsimony | — | 2026-11-23 | Decision budget |" in text
    assert "| H44 | Civilizational Capability Index v0 | partial (measurement only) | 2026-12-05 |" in text
    assert "| D_001 | Close-prep operational verification | **complete** | 2026-12-17 |" in text
    assert "| D_002 | Truth-sync / RIDS residual close-out | **complete** | 2026-12-17 | Full detail verbatim |" in text
    positions = [text.index(f"| {hid} |") for hid in
                 ("H01", "H26", "H44", "D_001", "D_002")]
    assert positions == sorted(positions)
    assert "H99" not in text and "H98" not in text


def test_gen_plan_state_strict_compare_exit_codes(tmp_path, capsys):
    mod = _load("gen_plan_state_cmp", "scripts/dev/gen_plan_state.py")
    db = _synthetic_db(tmp_path / "kernel.db")
    out = tmp_path / "sidecar.md"
    rc = mod.main(["--db", str(db), "--out", str(out)])
    assert rc == 0
    _clear(capsys)
    rows = mod.build_rows(mod.load_handout_nodes(db))
    assert len(rows) == 5

    matching = tmp_path / "PLAN_STATE.match.md"
    matching.write_text(_plan_text([r["cells"] for r in rows]))
    rc = mod.main(["--db", str(db), "--out", str(out),
                   "--plan-state", str(matching), "--strict"])
    assert rc == 0
    summary = json.loads(_clear(capsys))
    assert summary["diffs"] == 0 and summary["cell_diffs"] == 0

    mismatched_cells = [list(r["cells"]) for r in rows]
    mismatched_cells[-1][4] = "different detail"
    mismatched_cells = mismatched_cells[:-1]
    drift = tmp_path / "PLAN_STATE.drift.md"
    drift.write_text(_plan_text(mismatched_cells))
    # --strict-compare alone is report-only, exit 0.
    rc = mod.main(["--db", str(db), "--out", str(out),
                   "--plan-state", str(drift), "--strict-compare"])
    assert rc == 0
    report = json.loads(_clear(capsys))
    assert report["diffs"] > 0 and report["missing_in_plan"] == 1
    assert report["missing_in_generated"] == 0
    # --strict exits 1 when diffs > 0.
    rc = mod.main(["--db", str(db), "--out", str(out),
                   "--plan-state", str(drift), "--strict"])
    assert rc == 1
    assert json.loads(_clear(capsys))["diffs"] == report["diffs"]


def test_data_budget_flags_only_over_budget_cache_and_backups(tmp_path,
                                                               monkeypatch,
                                                               capsys):
    mod = _load("data_budget_t", "scripts/dev/data_budget_check.py")
    gib = 1024 ** 3
    mib = 1024 ** 2
    entries = [
        {"name": "chroma_db", "kind": "cache", "owner": "rag",
         "bytes_sum": 600 * mib},
        {"name": "small_cache", "kind": "cache", "owner": "",
         "bytes_sum": 500 * mib},
        {"name": "backups", "kind": "cache", "owner": "",
         "bytes_sum": gib + 1},
        {"name": "kernel.db", "kind": "authoritative", "owner": "kernel",
         "bytes_sum": 10 * gib},
        {"name": "runs", "kind": "runs", "owner": "",
         "bytes_sum": 5 * gib},
    ]
    report = mod.build_report(entries)
    assert report["ok"] is False
    flags = {e["name"]: e["flag"] for e in report["entries"]}
    assert flags == {"backups": True, "chroma_db": True,
                     "kernel.db": False, "runs": False,
                     "small_cache": False}
    assert mod.flag_for("backups", "cache", gib) is False
    assert mod.flag_for("backups", "cache", gib + 1) is True
    assert mod.flag_for("cache", "cache", 500 * mib) is False
    assert mod.flag_for("x", "cache", 500 * mib + 1) is True

    monkeypatch.setattr(
        mod, "load_entries",
        lambda data_root, registry: ([
            {"name": "chroma_db", "kind": "cache", "owner": "rag",
             "bytes_sum": 600 * mib},
            {"name": "kernel.db", "kind": "authoritative", "owner": "kernel",
             "bytes_sum": 1},
        ], 0))
    rc = mod.main(["--data-root", str(tmp_path),
                   "--registry", str(tmp_path / "registry.json")])
    assert rc == 1
    out = json.loads(_clear(capsys))
    assert out["ok"] is False and len(out["entries"]) == 2
    assert set(out["entries"][0]) == {"name", "kind", "owner", "bytes", "flag"}
    assert out["entries"][0]["name"] == "chroma_db"
    assert out["entries"][0]["flag"] is True
    assert out["entries"][1]["flag"] is False
