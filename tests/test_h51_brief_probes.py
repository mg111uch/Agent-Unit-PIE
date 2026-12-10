"""H51 L5: State Brief probes report pass/fail/unknown honestly and never fake a
green. Preflight reads statuses only (no evidence text); freshness compares doc
stamps with the newest file in a declared code root."""
from __future__ import annotations

import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))

import state_brief as sb  # noqa: E402


def _ts(y, m, d) -> float:
    return datetime(y, m, d, tzinfo=timezone.utc).timestamp()


def test_preflight_reads_items_without_evidence(tmp_path):
    db = tmp_path / "ff.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE outreach_policy (id INTEGER PRIMARY KEY, "
                "last_preflight_at TEXT, last_preflight_ok INTEGER, "
                "last_preflight_hash TEXT, last_preflight_snapshot TEXT)")
    snapshot = json.dumps({"checks": {
        "spf": {"status": "pass", "evidence": "secret-domain.example"},
        "dmarc": {"status": "fail", "evidence": "no record"},
        "dkim": {"status": "unknown", "evidence": "lookup 2"},
    }, "failures": 1, "unknowns": 1})
    con.execute("INSERT INTO outreach_policy VALUES (1, '2026-12-08T10:00:00Z', 0, 'h', ?)",
                (snapshot,))
    con.commit()
    con.close()
    out = sb._revenue_preflight(db)
    assert out["items"] == {"spf": "pass", "dmarc": "fail", "dkim": "unknown"}
    assert out["failures"] == 1 and out["unknowns"] == 1 and out["ok"] is False
    assert "evidence" not in json.dumps(out) and "secret-domain" not in json.dumps(out)


def test_preflight_empty_snapshot_is_an_error(tmp_path):
    db = tmp_path / "ff.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE outreach_policy (id INTEGER PRIMARY KEY, "
                "last_preflight_at TEXT, last_preflight_ok INTEGER, "
                "last_preflight_hash TEXT, last_preflight_snapshot TEXT)")
    con.execute("INSERT INTO outreach_policy VALUES (1, NULL, 0, '', '')")
    con.commit()
    con.close()
    with pytest.raises(RuntimeError, match="no stored preflight"):
        sb._revenue_preflight(db)


def test_doc_freshness_marks_older_stamps_stale(tmp_path, monkeypatch):
    monkeypatch.setattr(sb, "ROOT", tmp_path)
    reports = tmp_path / "system_devpt_reports"
    (reports / "alpha").mkdir(parents=True)
    (reports / "beta").mkdir(parents=True)
    (reports / "gamma").mkdir(parents=True)
    (reports / "alpha" / "status.md").write_text("_Last verified: 2026-02-01_\n")
    (reports / "beta" / "status.md").write_text("_Last verified: 2026-04-01_\n")
    (reports / "gamma" / "status.md").write_text("no stamp\n")
    for name, stamp in (("alpha", _ts(2026, 3, 1)), ("beta", _ts(2026, 3, 1))):
        (tmp_path / "code" / name).mkdir(parents=True)
        f = tmp_path / "code" / name / "x.py"
        f.write_text("pass\n")
        os.utime(f, (stamp, stamp))
    roots = {"alpha": ["code/alpha"], "beta": ["code/beta"]}
    out = sb._doc_freshness(reports, roots)
    assert [s["doc"] for s in out["stale"]] == ["system_devpt_reports/alpha/status.md"]
    assert out["current"] == 1
    assert any("no _Last verified_ stamp" in u["reason"] for u in out["unmapped"])


def test_doc_freshness_without_docs_raises(tmp_path):
    with pytest.raises(RuntimeError, match="no status docs"):
        sb._doc_freshness(tmp_path / "empty", {})
