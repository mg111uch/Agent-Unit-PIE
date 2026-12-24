"""council_turn_clock + kernel council_turn ledger (2026-12-22)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "codebase"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/dev"))

import council_turn_clock as clock  # noqa: E402
from kernel.session_log import list_council_turns, record_council_turn  # noqa: E402

LIMITS = {"H": {"window_h": 5}, "C": {"window_h": None}}
NOW = 1_800_000_000.0


class FakeDB:
    def __init__(self):
        self.rows = {}

    def save_generic_memory(self, key, typ, data):
        self.rows.setdefault(typ, {})[key] = {"data": data}

    def list_generic_memory_ids(self, typ):
        return list(self.rows.get(typ, {}))

    def load_generic_memory(self, key):
        for bucket in self.rows.values():
            if key in bucket:
                return bucket[key]
        return None


def _row(member="H", ts=NOW - 3600, module="stock_analyser",
         topic="strategy-improvement", qsha="abc123", kind="intent"):
    return {"member": member, "ts": ts, "module": module, "topic": topic,
            "question_sha": qsha, "kind": kind}


def test_ledger_roundtrip_fake_db():
    db = FakeDB()
    rec = record_council_turn(db=db, member="h", module="stock_analyser",
                              topic="t1", question_sha="q1", kind="intent",
                              ts=NOW)
    assert rec["member"] == "H"
    rows = list_council_turns(db=db)
    assert len(rows) == 1 and rows[0]["question_sha"] == "q1"


def test_check_cooldown_ready_and_unknown():
    rows = [_row()]
    r = clock.build_check("H", "other", "other-topic", "", rows, LIMITS, NOW)
    assert r["status"] == "COOLDOWN" and r["remaining_h"] == 4.0
    assert clock._exit_code(r) == 2
    r2 = clock.build_check("H", "other", "other-topic", "", rows, LIMITS, NOW + 5 * 3600)
    assert r2["status"] == "READY" and clock._exit_code(r2) == 0
    r3 = clock.build_check("Z", "m", "t", "", [_row(member="Z")], LIMITS, NOW)
    assert r3["status"] == "UNKNOWN" and clock._exit_code(r3) == 4
    r4 = clock.build_check("C", "m", "t", "", [_row(member="C")], LIMITS, NOW)
    assert r4["status"] == "READY" and r4["eligible_at"] is None


def test_check_duplicate_by_topic_and_sha():
    rows = [_row()]
    by_topic = clock.build_check("H", "stock_analyser",
                                 "strategy-improvement", "", rows, LIMITS, NOW + 9 * 3600)
    assert by_topic["duplicates"] == 1 and clock._exit_code(by_topic) == 3
    by_sha = clock.build_check("H", "other_mod", "other", "abc123", rows, LIMITS, NOW + 9 * 3600)
    assert by_sha["duplicates"] == 1


def test_backfill_rows_filled_only(tmp_path):
    run = tmp_path / "stock_strategy_x"
    (run / "20_opinions").mkdir(parents=True)
    (run / "20_opinions/H_OUTPUT.md").write_text(
        "review\n\nTURN COMPLETE H\n", encoding="utf-8")
    (run / "20_opinions/C_OUTPUT.md").write_text(
        "# C_OUTPUT\n\n<!-- TEMPLATE:BLANK -->\n\nTURN COMPLETE C\n",
        encoding="utf-8")  # blank template: sentinel + marker, small -> skip
    (run / "CLAUDE_OUTPUT.md").write_text("x" * 2000, encoding="utf-8")
    rows = clock.backfill_rows(tmp_path)
    got = {(r["member"], Path(r["output"]).name) for r in rows}
    assert ("H", "H_OUTPUT.md") in got
    assert ("H", "CLAUDE_OUTPUT.md") in got
    assert ("C", "C_OUTPUT.md") not in got
    assert all(r["module"] == "stock_analyser" for r in rows if r["member"] == "H")
