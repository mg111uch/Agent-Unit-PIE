#!/usr/bin/env python3
"""Apply agreed pilot verdicts (Savant+D blind agreement 2026-12-19)."""
import json, sqlite3
from pathlib import Path

DB = Path("/home/manigupt/Hello/Agentic_Unit_PIE/data/kernel.db")
PATCHES = {
    "argu_project_history_Fact_fireflow_app_gap_9b5e506538fa": ("PARTIAL", True),
    "argu_project_history_Fact_fireflow_app_mechanism_785a5105417b": ("PARTIAL", True),
    "argu_project_history_Fact_fireflow_app_mechanism_5ba5bfc817b6": ("NOT MET", True),
    "argu_project_history_Fact_fireflow_app_metric_f79cb94025c4": ("MET", False),
    "argu_project_history_Fact_fireflow_app_mechanism_32c3d1b6ee94": ("MET", False),
}
con = sqlite3.connect(DB)
try:
    con.execute("BEGIN")
    for nid, (verdict, review) in PATCHES.items():
        row = con.execute("SELECT metadata_json FROM semantic_nodes WHERE node_id=?", (nid,)).fetchone()
        assert row, nid
        meta = json.loads(row[0] or "{}")
        meta.update({"verdict": verdict, "review_required": review,
                     "verified_by": "Savant+DeepSeek (blind double verdict)",
                     "verified_at": "2026-12-19"})
        con.execute("UPDATE semantic_nodes SET metadata_json=? WHERE node_id=?",
                    (json.dumps(meta, sort_keys=True), nid))
    con.commit()
    print("applied", len(PATCHES))
except Exception:
    con.rollback(); raise
finally:
    con.close()
