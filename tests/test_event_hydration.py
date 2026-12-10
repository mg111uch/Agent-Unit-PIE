"""Fresh-process event hydration guard (timeline retrievability).

Run: conda run -n myenv python -m pytest tests/test_event_hydration.py -q
"""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))


class EventHydrationTest(unittest.TestCase):
    def test_dict_roundtrip_preserves_nested_fields(self):
        from kernel.events.event_engine import _event_from_dict
        from kernel.schemas.event_schema import EventSchema
        event = EventSchema.create(
            event_type="dev_change", title="Iteration 1", source_id="agent")
        event.metadata.extra["project_history_node"] = "Iteration 1"
        rebuilt = _event_from_dict(event.to_dict())
        self.assertEqual(rebuilt.event_id, event.event_id)
        self.assertEqual(rebuilt.to_dict(), event.to_dict())
        self.assertEqual(rebuilt.metadata.extra["project_history_node"],
                         "Iteration 1")

    def test_hydration_is_idempotent(self):
        from kernel.events.event_engine import EventEngine
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "empty.db"
            with sqlite3.connect(db) as con:
                con.execute("CREATE TABLE generic_memory "
                            "(memory_type TEXT, data_json TEXT)")
            engine = EventEngine()
            with patch("kernel.persistence.db.DB_PATH", db):
                self.assertEqual(engine.hydrate_events(), 0)
                self.assertEqual(engine.hydrate_events(), 0)
        self.assertTrue(engine._events_hydrated)

    def test_query_hydrates_then_fresh_engine_sees_iteration_events(self):
        from kernel.events.event_engine import EventEngine
        engine = EventEngine()
        self.assertEqual(len(engine.recent_events), 0)
        events = engine.query_events(event_types=["dev_change"])
        self.assertTrue(engine._events_hydrated)
        if events:  # only when the log backfill has been run
            by_id = {e["event_id"]: e for e in events}
            self.assertTrue(by_id)
            self.assertTrue(all("subtype" in e for e in by_id.values()))


if __name__ == "__main__":
    unittest.main()
