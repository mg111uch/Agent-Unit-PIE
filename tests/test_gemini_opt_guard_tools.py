"""Tests for Gemini opt-guard tools: default guard, RO probe, backup plan."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sqlite3
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _capture_json(capsys) -> dict:
    return json.loads(capsys.readouterr().out)


def test_default_guard_clean_and_flipped_scratch(tmp_path, capsys):
    mod = _load("default_guard_t", "scripts/dev/default_guard.py")
    src = mod.EXT_ROOT
    scratch = tmp_path / "ext"
    for d in ("resources", "gates", "anchoring"):
        if (src / d).is_dir():
            shutil.copytree(src / d, scratch / d)
    pins = tmp_path / "pins.json"
    written = mod.write_pins(src, pins)
    assert written["written"] is True and written["defaults"] >= 1
    assert pins.exists()

    rc = mod.main(["--root", str(src), "--pins", str(pins)])
    assert rc == 0
    clean = _capture_json(capsys)
    assert clean["ok"] is True and clean["diffs"] == []
    assert clean["defaults"] == clean["pinned"]

    rc = mod.main(["--root", str(scratch), "--pins", str(pins)])
    assert rc == 0
    _capture_json(capsys)

    energy = scratch / "resources" / "energy.py"
    text = energy.read_text(encoding="utf-8")
    assert 'default: str = "legacy"' in text
    energy.write_text(text.replace('default: str = "legacy"',
                                   'default: str = "demand"', 1),
                      encoding="utf-8")
    rc = mod.main(["--root", str(scratch), "--pins", str(pins)])
    assert rc == 1
    flipped = _capture_json(capsys)
    assert flipped["ok"] is False
    assert any(d["symbol"].endswith("normalize_mode(default)")
               and d["file"] == "resources/energy.py"
               and d["old"] == "legacy" and d["new"] == "demand"
               for d in flipped["diffs"])


def test_force_ro_probe_select_works_and_writes_rejected(tmp_path, capsys):
    mod = _load("force_ro_t", "scripts/dev/force_ro_probe.py")
    db = tmp_path / "sample.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
    con.executemany("INSERT INTO items(name) VALUES (?)",
                    [("a",), ("b",), ("c",)])
    con.commit()
    con.close()

    select = mod.run_ro_query(
        db, "SELECT id, name FROM items ORDER BY id LIMIT 2")
    assert select["ok"] is True and select["rc"] == 0
    assert select["unchanged"] is True
    assert select["schema_sha_before"] == select["schema_sha_after"]
    assert select["rows_preview"] == [{"id": 1, "name": "a"},
                                      {"id": 2, "name": "b"}]
    assert select["row_counts_before"] == {"items": 3}
    assert select["row_counts_after"] == {"items": 3}
    assert select["write_attempted"] is False

    bad = mod.run_ro_query(db, "INSERT INTO items(name) VALUES ('x')")
    assert bad["ok"] is False and bad["rc"] == 1
    assert bad["write_attempted"] is True
    assert "non-SELECT" in bad["error"]
    assert bad["unchanged"] is True
    assert bad["schema_sha_before"] == bad["schema_sha_after"]

    bad2 = mod.run_ro_query(db, "DELETE FROM items")
    assert bad2["ok"] is False and bad2["rc"] == 1
    confirm = mod.run_ro_query(db, "SELECT COUNT(*) AS n FROM items")
    assert confirm["ok"] is True and confirm["rows_preview"] == [{"n": 3}]
    assert confirm["schema_sha_before"] == select["schema_sha_before"]

    rc = mod.main(["--db", str(db), "--sql",
                   "SELECT name FROM items ORDER BY id LIMIT 1"])
    assert rc == 0
    out = _capture_json(capsys)
    assert out["ok"] is True and out["rows_preview"] == [{"name": "a"}]
    rc = mod.main(["--db", str(db), "--sql", "UPDATE items SET name='z'"])
    assert rc == 1
    rejected = _capture_json(capsys)
    assert rejected["ok"] is False and rejected["write_attempted"] is True


def test_backup_planner_conservative_verdicts(tmp_path, capsys):
    mod = _load("backup_plan_t", "scripts/dev/backup_eviction_plan.py")
    root = tmp_path / "backups"
    root.mkdir()
    now = time.time()
    old = now - 30 * 86400
    recent = now - 1 * 86400

    def make(name: str, size: int, mtime: float) -> Path:
        p = root / name
        p.write_bytes(b"x" * size)
        os.utime(p, (mtime, mtime))
        return p

    newest_market = make("20261209T000000Z-data__market.db", 100, old)
    make("20240101T000000Z-data__market.db", 50, old)
    make("20261210T000000Z-data__kernel.db", 70, old)
    make("20261205T000000Z-data__planner.db", 30, recent)
    candidate = make("20250101T000000Z-data__economy.db", 40, old)
    make("20250201T000000Z-data__economy.db", 80, old)
    (root / (candidate.name + ".verified")).mkdir()

    report = mod.plan_backups(root, now=now)
    assert report["ok"] is True and report["rc"] == 0
    assert report["read_only"] is True and report["deleted"] == 0
    rows = {r["name"]: r for r in report["rows"]}
    assert rows[newest_market.name]["verdict"] == "UNSAFE_TO_EVICT"
    assert "newest for db-family prefix" in rows[newest_market.name]["reason"]
    assert rows["20261210T000000Z-data__kernel.db"]["verdict"] == "UNSAFE_TO_EVICT"
    assert "latest date 20261210" in rows[
        "20261210T000000Z-data__kernel.db"]["reason"]
    assert rows["20261205T000000Z-data__planner.db"]["verdict"] == "UNSAFE_TO_EVICT"
    assert "within 7 days" in rows[
        "20261205T000000Z-data__planner.db"]["reason"]
    assert rows["20240101T000000Z-data__market.db"]["verdict"] == "KEEP"
    assert rows[candidate.name]["verdict"] == "EVICT_CANDIDATE"
    assert rows[candidate.name]["verified_restore"] is True
    assert report["summary"]["reclaimable_files"] == 1
    assert report["summary"]["reclaimable_bytes"] == 40
    assert report["summary"]["reclaimable_gib"] == round(
        40 / (1024 ** 3), 4)
    assert all(set(r) == {"name", "bytes", "age_days", "verified_restore",
                          "verdict", "reason"} for r in report["rows"])

    rc = mod.main(["--root", str(root), "--no-delete"])
    assert rc == 0
    out = _capture_json(capsys)
    assert out["deleted"] == 0 and out["no_delete"] is True
    assert candidate.exists()
