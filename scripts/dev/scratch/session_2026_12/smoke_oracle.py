import sys

sys.path.insert(0, "codebase/modules/stock_analyser")
from research import pattern_timeline_lazy as lazy  # noqa: E402
from research.pattern_timeline import build_timeline  # noqa: E402

DB, D = "data/bhav_copy.db", "2020-06-29"
syms = ["SUPREMEINF", "PRADIP", "IVC"]
open("/tmp/opencode/syms.txt", "w").write("\n".join(syms))
oracle = [e for e in build_timeline(DB, "/tmp/opencode/syms.txt")
          if e["from_date"] <= D <= e["to_date"]]
lazy_ev = [e for e in lazy.get_chunk_events(DB, "data/pattern_timeline_chunks.db", D)[0]
           if e["symbol"] in syms]
sig = lambda e: (e["symbol"], e["pattern"], e["state"], e["date"], e["from_date"], e["to_date"])
print("oracle_current_code", len(oracle))
for s in sorted(map(sig, oracle)):
    print(" ", s)
print("lazy", len(lazy_ev), "oracle==lazy:", sorted(map(sig, lazy_ev)) == sorted(map(sig, oracle)))
