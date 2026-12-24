import json
import sys
from collections import Counter

sys.path.insert(0, "codebase/modules/stock_analyser")
from research import pattern_timeline_lazy as lazy  # noqa: E402

DB, CHUNKS, D = "data/bhav_copy.db", "data/pattern_timeline_chunks.db", "2020-06-29"
lazy_ev = lazy.get_chunk_events(DB, CHUNKS, D)[0]
full = json.load(open("data/pattern_timeline.json"))
full_ev = [e for e in full if e.get("from_date", "") <= D <= e.get("to_date", "")]


def sig(e):
    return (e["symbol"], e["pattern"], e["state"], e["date"], e["from_date"], e["to_date"])


lc, fc = Counter(map(sig, lazy_ev)), Counter(map(sig, full_ev))
print("lazy", len(lazy_ev), "full", len(full_ev))
print("ONLY FULL:")
for k in (fc - lc):
    print(" ", k)
print("ONLY LAZY:")
for k in (lc - fc):
    print(" ", k)
for k in (fc - lc):
    f = next(e for e in full_ev if sig(e) == k)
    print("full event:", {x: f.get(x) for x in ("symbol", "pattern", "state", "date", "from_date", "to_date", "close")})
