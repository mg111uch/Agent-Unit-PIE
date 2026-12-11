#!/usr/bin/env python3
"""H59 checkpoint/resume example job.

Processes items 0..N-1, appending each finished id to --out (JSON list) and
rewriting --checkpoint {"done": [...]} after every item. With
--resume-from <checkpoint> (appended by the worker when the checkpoint file
exists), already-done items are skipped — each item is processed exactly
once across crash/resume. Partial --out is never treated as a result by the
orchestrator; only a succeeded job registers a run_store outcome.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--items", type=int, default=20)
    ap.add_argument("--delay", type=float, default=0.1)
    ap.add_argument("--checkpoint", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--resume-from", default="")
    a = ap.parse_args(argv)
    done: list = []
    if a.resume_from and Path(a.resume_from).exists():
        done = list(json.loads(Path(a.resume_from).read_text() or "{}").get("done") or [])
    out_path = Path(a.out)
    results = json.loads(out_path.read_text()) if out_path.exists() else []
    seen = {r["id"] for r in results}
    for i in range(a.items):
        if i in done or i in seen:
            continue
        time.sleep(a.delay)
        results.append({"id": i})
        seen.add(i)
        out_path.write_text(json.dumps(results))
        Path(a.checkpoint).write_text(json.dumps({"done": sorted(seen)}))
        print(f"done {i}", flush=True)
    print(f"complete {len(results)} items", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
