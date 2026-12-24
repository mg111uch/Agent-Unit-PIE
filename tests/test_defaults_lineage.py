"""K-COG-04 tests: default_guard pins stamped into validity lineage."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))


def _load_validity():
    spec = importlib.util.spec_from_file_location(
        "validity_lineage_t", ROOT / "codebase/kernel/validity.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_pins_sha_fixture_stable_and_changes(tmp_path):
    mod = _load_validity()
    pins = tmp_path / "pins.json"
    data = {
        "schema": "pie-default-guard/1",
        "defaults": {
            "resources/energy.py::normalize_mode(default)": {
                "value": "legacy", "kind": "param"},
            "gates/ledger.py::gate_slices:get(countries)": {
                "value": "all", "kind": "get"},
        },
    }
    pins.write_text(json.dumps(data, indent=2), encoding="utf-8")
    sha1 = mod.default_pins_sha(pins)
    assert len(sha1) == 16 and all(c in "0123456789abcdef" for c in sha1)
    assert mod.default_pins_sha(pins) == sha1

    # canonical JSON: formatting differences do not change the sha
    pins.write_text(json.dumps(data, sort_keys=True, separators=(",", ":")),
                    encoding="utf-8")
    assert mod.default_pins_sha(pins) == sha1
    assert mod.lineage_pins(pins) == {"default_pins_sha": sha1, "pin_count": 2}

    # flipping one pin value changes the sha
    data["defaults"]["resources/energy.py::normalize_mode(default)"]["value"] = "demand"
    pins.write_text(json.dumps(data, indent=2), encoding="utf-8")
    sha2 = mod.default_pins_sha(pins)
    assert len(sha2) == 16 and sha2 != sha1

    # missing / invalid pins file -> "" with no crash
    missing = tmp_path / "absent.json"
    assert mod.default_pins_sha(missing) == ""
    assert mod.lineage_pins(missing) == {"default_pins_sha": "", "pin_count": 0}
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert mod.default_pins_sha(bad) == ""
    assert mod.lineage_pins(bad) == {"default_pins_sha": "", "pin_count": 0}


_SUBPROCESS_HEAD = """
import json, os, sys
os.environ["PIE_DATA_ROOT"] = sys.argv[1]
sys.path.insert(0, sys.argv[2])
ROOT = sys.argv[3]
"""


def _run(tmp_path, body):
    code = _SUBPROCESS_HEAD + textwrap.dedent(body)
    p = subprocess.run([sys.executable, "-c", code, str(tmp_path),
                        str(ROOT / "codebase"), str(ROOT)],
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr[-1500:]
    return json.loads(p.stdout.strip().splitlines()[-1])


def test_mark_stale_stamps_pins_sha_in_metadata_and_report(tmp_path):
    body = """
    import sqlite3
    from kernel.persistence.db import kernel_db
    from kernel.simulator_registry import sim_topic
    from kernel.memory.semantic_memory import SemanticNode, semantic_memory
    from kernel.validity import (mark_stale_findings, default_pins_sha,
                                 lineage_pins)
    kernel_db.save_simulation_version(
        "popula_dyn@H77", None, "h",
        affected_concepts=["population_growth"], simulator="popula_dyn")
    topic = sim_topic("popula_dyn")
    def node(nid, concepts, status="ACTIVE", sim="popula_dyn"):
        return SemanticNode(
            node_id=nid, node_type="finding", title="t", content="finding",
            concepts=concepts, topic_id=topic,
            metadata={"affected_concepts": concepts,
                      "validity": {"status": status, "simulator": sim,
                                   "valid_for_version": "popula_dyn@OLD"}})
    semantic_memory.add_node(node("hit", ["population_growth"]), persist=False)
    semantic_memory.add_node(node("far", ["sectoral_gva"]), persist=False)
    semantic_memory.add_node(node("old", ["population_growth"],
                                 status="HISTORICAL"), persist=False)
    rep = mark_stale_findings("popula_dyn", "popula_dyn@H77", with_report=True)
    hit = semantic_memory.get_node("hit").metadata
    far = semantic_memory.get_node("far").metadata
    old = semantic_memory.get_node("old").metadata
    # no-match version still returns the sha in the report
    kernel_db.save_simulation_version(
        "popula_dyn@H78", None, "h",
        affected_concepts=["unmatched_concept"], simulator="popula_dyn")
    rep_none = mark_stale_findings("popula_dyn", "popula_dyn@H78",
                                   with_report=True)
    con = sqlite3.connect(str(kernel_db.db_path))
    row = con.execute("SELECT metadata_json FROM semantic_nodes "
                      "WHERE node_id='hit'").fetchone()
    con.close()
    dbmd = json.loads(row[0]) if row else {}
    print(json.dumps({
        "report": rep, "report_none": rep_none,
        "hit_validity": hit.get("validity"),
        "hit_obs_validity": (hit.get("observation") or {}).get("validity"),
        "far_status": (far.get("validity") or {}).get("status"),
        "old_status": (old.get("validity") or {}).get("status"),
        "db_validity": dbmd.get("validity"),
        "pins_sha": default_pins_sha(), "lineage": lineage_pins()}))
    """
    out = _run(tmp_path, body)
    pins_sha = out["pins_sha"]
    assert len(pins_sha) == 16
    assert out["lineage"]["default_pins_sha"] == pins_sha
    assert out["lineage"]["pin_count"] == 3
    assert out["report"] == {"invalidated": ["hit"],
                             "default_pins_sha": pins_sha}
    assert out["report_none"] == {"invalidated": [],
                                  "default_pins_sha": pins_sha}
    for v in (out["hit_validity"], out["hit_obs_validity"],
              out["db_validity"]):
        assert v["default_pins_sha"] == pins_sha
        assert v["status"] == "HISTORICAL"
        assert v["invalidated_by"] == "popula_dyn@H77"
        assert v["affected_concepts"] == ["population_growth"]
        assert v["valid_for_version"] == "popula_dyn@OLD"
    # invalidation scope unchanged: far/old unaffected
    assert out["far_status"] == "ACTIVE"
    assert out["old_status"] == "HISTORICAL"
