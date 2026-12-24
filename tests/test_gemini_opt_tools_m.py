"""Gemini ARCH-OPT M-track: NOV-G01 pack manifest, NOV-G02 digest, OPT-G01 reconciliation."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _mod(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_pack_manifest_flags_omitted_ids(tmp_path, tmp_data_root):
    mod = _mod("context_pack_sm", "scripts/dev/context_pack_sm.py")
    src = tmp_path / "PLAN_STATE.md"
    src.write_text("\n".join(f"| H{i} | t |" for i in (27, 85, 89))
                   + "\n| D_010 | t |\n")
    sha = hashlib.sha256(src.read_bytes()).hexdigest()
    bundle = tmp_path / "pack.md"
    bundle.write_text(
        "excerpt only: `PLAN_STATE.md` includes 1 of 4 lines\n\n"
        "#### `PLAN_STATE.md`\n"
        f"- sha256: `{sha}`\n\n"
        "| H27 | old row |\n")
    m = mod.pack_manifest(bundle, root=tmp_path)
    assert m["ok"] is False  # excerpt hides newer IDs (H27-H33 bug class)
    assert set(m["omitted_ids"]) == {"H85", "H89", "D_010"}
    sec = m["sections"][0]
    assert sec["status"] == "OK" and sec["highest_h"] == "H27"
    assert m["est_tokens"] > 0


def test_pack_manifest_full_source_ok(tmp_path, tmp_data_root):
    mod = _mod("context_pack_sm", "scripts/dev/context_pack_sm.py")
    src = tmp_path / "a.md"
    body = "# A\n| H89 | x |\n| D_010 | y |\n"
    src.write_text(body)
    sha = hashlib.sha256(src.read_bytes()).hexdigest()
    bundle = tmp_path / "pack.md"
    bundle.write_text(f"#### `a.md`\n- sha256: `{sha}`\n\n{body}")
    m = mod.pack_manifest(bundle, root=tmp_path)
    assert m["ok"] is True and m["omitted_ids"] == []
    assert m["sections"][0]["highest_d"] == "D_010"


def test_digest_detects_mutated_digit(tmp_path):
    mod = _mod("packet_probe", "scripts/dev/packet_probe.py")
    cur, prev = tmp_path / "cur", tmp_path / "prev"
    cur.mkdir(); prev.mkdir()
    (cur / "d.json").write_text(json.dumps({"rows": [{"id": "R-05", "required": 0.998}]}))
    (prev / "d.json").write_text(json.dumps({"rows": [{"id": "R-05", "required": 0.989}]}))
    d = mod.build_digest(cur, ["d.json#rows[id=R-05].required"], prev_root=prev)
    assert d["ok"] and d["rows"][0]["value"] == 0.998
    assert d["rows"][0]["delta"].startswith("CHANGED")
    assert d["rows"][0]["sha12"] == hashlib.sha256(
        (cur / "d.json").read_bytes()).hexdigest()[:12]
    assert len(d["markdown"]) < 2048


def test_reconcile_counts_guard():
    mod = _mod("tool_dormancy", "scripts/dev/tool_dormancy.py")
    ok = mod.reconcile_counts(96, 9, 46, 50, 96, 4, 105, 96)
    assert ok["ok"] and ok["total_registered"] == 105
    drift = mod.reconcile_counts(99, 9, 46, 53, 99, 4, 105, 96)
    assert drift["ok"] is False  # catalog predates new registrations
    assert drift["checks"]["catalog_registered_matches"] is False
    broken = mod.reconcile_counts(96, 9, 46, 49, 96, 4)
    assert broken["checks"]["called_plus_never_eq_pie"] is False


def test_classify_records_judgement_wins_on_mixed():
    mod = _mod("council_close_check", "scripts/dev/council_close_check.py")
    out = mod.classify_records([
        {"id": "R1", "note": "probe rc=0 sha256 abc123 count 5"},
        {"id": "R2", "note": "timestamp update only"},
        # falsifier: mechanical stamp + judgement threshold in one record
        {"id": "R3", "note": "timestamp refreshed; threshold rule changed"},
        {"id": "R4", "note": "wording tidy"},
    ])
    assert [r["id"] for r in out["receipts"]] == ["R1", "R2"]
    assert [r["id"] for r in out["imp_queue"]] == ["R3", "R4"]
    assert all(r["status"] == "PROPOSED" for r in out["imp_queue"])
