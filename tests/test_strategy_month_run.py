"""strategy_month_run pure helpers: block sampling + N500 loader."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/dev"))

import strategy_month_run as smr  # noqa: E402


def _dates(n=600):
    return [f"2020-01-{(1 + i % 28):02d}-{i:04d}" for i in range(n)]


def test_sample_blocks_deterministic_disjoint_and_warmup_guarded():
    dates = _dates()
    e1, train1, test1 = smr.sample_blocks(dates, 21, 61, 4, 2, 20261222)
    e2, train2, test2 = smr.sample_blocks(dates, 21, 61, 4, 2, 20261222)
    assert [b["block_id"] for b in train1] == [b["block_id"] for b in train2]
    assert [b["block_id"] for b in test1] == [b["block_id"] for b in test2]
    assert not ({b["block_id"] for b in train1} & {b["block_id"] for b in test1})
    assert all(b["start_session"] >= 61 for b in train1 + test1)
    assert all(len(b["sessions"]) == 21 for b in train1 + test1)
    assert e1[0]["start_session"] == 61


def test_sample_blocks_seed_changes_draw():
    dates = _dates()
    _, t1, _ = smr.sample_blocks(dates, 21, 61, 4, 2, 1)
    _, t2, _ = smr.sample_blocks(dates, 21, 61, 4, 2, 2)
    assert [b["block_id"] for b in t1] != [b["block_id"] for b in t2]


def test_load_n500_symbols(tmp_path):
    p = tmp_path / "n500.csv"
    p.write_text("Company Name,Industry,Symbol,Series,ISIN Code\n"
                 "A Ltd,X,AAA,EQ,INE1\nB Ltd,Y,BBB,EQ,INE2\n", encoding="utf-8")
    assert smr.load_n500_symbols(p) == {"AAA", "BBB"}
    assert smr.load_n500_symbols(tmp_path / "missing.csv") == set()


def test_restrict_universe():
    cands = [{"symbol": "AAA"}, {"symbol": "zzz"}]
    assert smr.restrict_universe(cands, "all") == cands
    assert [c["symbol"] for c in smr.restrict_universe(cands, "n500", {"AAA"})] == ["AAA"]
    assert smr.restrict_universe(cands, "n500", set()) == []
