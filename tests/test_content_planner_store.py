"""Content planner store tests: topic timestamp migration/backfill + sorting."""
from __future__ import annotations

import sqlite3

from modules.content_planner import store


def _use_tmp_db(tmp_path, monkeypatch):
    db = tmp_path / "planner.db"
    monkeypatch.setattr(store, "DB_PATH", db)
    return db


def test_legacy_topics_migrate_and_backfill_created_at(tmp_path, monkeypatch):
    db = _use_tmp_db(tmp_path, monkeypatch)
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE topics(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL)")
    c.execute("""CREATE TABLE items(
        id INTEGER PRIMARY KEY, topic_id INTEGER NOT NULL, body TEXT NOT NULL,
        status TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT '')""")
    c.execute("INSERT INTO topics(id, name) VALUES(1, 'Old')")
    c.executemany("INSERT INTO items(topic_id, body, status, created_at) VALUES(?,?,?,?)", [
        (1, "a", "planned", "2026-01-02 03:04"),
        (1, "b", "done", "2026-01-01 00:00"),
    ])
    c.commit()
    c.close()

    store.init_db()
    cols = [r[1] for r in sqlite3.connect(db).execute("PRAGMA table_info(topics)")]
    assert "created_at" in cols and "last_used_at" in cols
    t = store.list_topics()[0]
    assert t["created_at"] == "2026-01-01 00:00"  # oldest item timestamp
    assert t["last_used_at"] == ""


def test_new_topic_stamps_timestamps_and_touch(tmp_path, monkeypatch):
    _use_tmp_db(tmp_path, monkeypatch)
    store.init_db()
    tid = store.create_topic("Alpha")
    t = store.list_topics()[0]
    assert t["id"] == tid and t["created_at"] and t["last_used_at"] == ""
    store.touch_topic(tid)
    assert store.list_topics()[0]["last_used_at"] != ""
    state = store.full_state()
    assert state["topics"][0]["created_at"] == t["created_at"]
    assert state["topics"][0]["last_used_at"] == store.list_topics()[0]["last_used_at"]


def test_full_state_created_at_used_in_sort_and_totals(tmp_path, monkeypatch):
    _use_tmp_db(tmp_path, monkeypatch)
    store.init_db()
    a = store.create_topic("Alpha")
    b = store.create_topic("Beta")
    store.add_item(a, "one", "planned")
    store.add_item(a, "two", "done")
    state = store.full_state()
    assert [t["id"] for t in state["topics"]] == [a, b]
    assert store.sort_topics(state["topics"], "items")[0]["id"] == a
    assert store.sort_topics(state["topics"], "alpha")[0]["id"] == a


def test_sort_topics_modes():
    rows = [
        {"id": 1, "name": "Zeta", "created_at": "2026-01-03 10:00",
         "last_used_at": "", "planned_total": 1, "done_total": 0},
        {"id": 2, "name": "alpha", "created_at": "2026-01-02 10:00",
         "last_used_at": "2026-02-01 09:00", "planned_total": 0, "done_total": 2},
        {"id": 3, "name": "Beta", "created_at": "2026-01-01 10:00",
         "last_used_at": "2026-01-05 09:00", "planned_total": 0, "done_total": 0},
    ]
    assert [t["id"] for t in store.sort_topics(rows, "date")] == [1, 2, 3]
    assert [t["name"] for t in store.sort_topics(rows, "alpha")] == ["alpha", "Beta", "Zeta"]
    assert [t["id"] for t in store.sort_topics(rows, "recent")] == [2, 3, 1]
    assert [t["id"] for t in store.sort_topics(rows, "items")] == [2, 1, 3]
