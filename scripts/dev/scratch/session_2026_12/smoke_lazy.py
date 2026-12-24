"""Real-data smoke for pattern_timeline_lazy (not committed)."""
import json
import sys
import time

sys.path.insert(0, "codebase/modules/stock_analyser")
from research import pattern_timeline_lazy as lazy  # noqa: E402

DB, CHUNKS, D = "data/bhav_copy.db", "data/pattern_timeline_chunks.db", "2020-06-29"
cal = lazy.trading_calendar(DB)
cs, ce, si, ei, se = lazy.chunk_bounds(cal, D)
print(f"calendar={cal[0]}..{cal[-1]} sessions={len(cal)}")
print(f"date={D} chunk=[{cs}..{ce}] idx={si}..{ei} scan_end={se}")

t0 = time.time()
out = lazy.get_chunk_events(DB, CHUNKS, D)
t1 = time.time()
out2 = lazy.get_chunk_events(DB, CHUNKS, D)
t2 = time.time()
print(f"first_call_compute_s={t1 - t0:.2f} second_call_cache_s={t2 - t1:.3f}")
print(f"chunk_events_total={len(out[0]) if out else None} cached_same={out[0] == out2[0]}")

full = json.load(open("data/pattern_timeline.json"))
print(f"full_json_events={len(full)}")


def full_count(day):
    return sum(1 for e in full if e.get("from_date", "") <= day <= e.get("to_date", ""))


next_start = cal[min(ei + 1, len(cal) - 1)]
print(f"{'date':12} {'lazy':>5} {'full':>5} match")
for day in (D, "2020-07-29", ce, next_start):
    lazy_n = len(lazy.get_chunk_events(DB, CHUNKS, day)[0])
    full_n = full_count(day)
    print(f"{day:12} {lazy_n:5} {full_n:5} {'MATCH' if lazy_n == full_n else 'MISMATCH'}")
