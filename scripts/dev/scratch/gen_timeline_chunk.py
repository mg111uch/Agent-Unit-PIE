"""Generate 60-session lazy timeline chunks into data/pattern_timeline_chunks.db.

    conda run -n myenv python scripts/dev/scratch/gen_timeline_chunk.py 2020-06-26 2020-06-29

Each date maps to the 60-session chunk that contains it (CHUNK_SESSIONS=60,
0-based calendar index); already-cached chunks are reused.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase/modules/stock_analyser"))

from research.pattern_timeline_lazy import (  # noqa: E402
    get_chunk_events, trading_calendar)


def main() -> None:
    bhav = ROOT / "data/bhav_copy.db"
    chunks = ROOT / "data/pattern_timeline_chunks.db"
    calendar = trading_calendar(bhav)
    seen = set()
    for day in (sys.argv[1:] or ["2020-06-29"]):
        if day not in calendar:
            print({"requested": day, "error": "not a bhav session"})
            continue
        idx = calendar.index(day)
        events, generated_to, chunk_start, chunk_end = get_chunk_events(
            str(bhav), str(chunks), day)
        key = (chunk_start, chunk_end)
        if key in seen:
            continue
        seen.add(key)
        print({"requested": day, "session": idx + 1,
               "chunk_sessions": [calendar.index(chunk_start) + 1,
                                  calendar.index(chunk_end) + 1],
               "chunk_start": chunk_start, "chunk_end": chunk_end,
               "events_visible_at_requested": len(events),
               "generated_to": generated_to, "chunks_db": str(chunks)})


if __name__ == "__main__":
    main()
