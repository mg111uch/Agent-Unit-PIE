"""Regression: shadow_ic must unpack the 5-column shadow_scores SELECT.

Old code unpacked `for _, s, _, _ in rows` -> ValueError with 5 columns.
"""

import sys
from pathlib import Path

for _c in [Path(__file__).resolve().parents[3], Path(__file__).resolve().parents[4]]:
    if str(_c) not in sys.path:
        sys.path.insert(0, str(_c))

from modules.stock_analyser.data.store import connect, ensure_schema  # noqa: E402
from modules.stock_analyser.paper.league import shadow_ic  # noqa: E402


def test_shadow_ic_handles_five_column_rows(tmp_path):
    db = tmp_path / "market.db"
    ensure_schema(str(db))
    con = connect(str(db))
    con.execute("CREATE TABLE IF NOT EXISTS shadow_scores "
                "(strategy TEXT, symbol TEXT, signal_ts TEXT, score REAL, model TEXT)")
    con.executemany("INSERT INTO shadow_scores VALUES(?,?,?,?,?)", [
        ("T1", "AAA", "2026-01-02", 1.0, "m1"),
        ("T1", "BBB", "2026-01-02", 0.5, "m1"),
    ])
    con.commit()
    con.close()
    out = shadow_ic(str(db))  # no equity bars: must return without raising
    assert out["strategies"] == {}
    assert "note" in out
