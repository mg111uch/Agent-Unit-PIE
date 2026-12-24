#!/usr/bin/env python3
"""Mid-session round digest: append/read 5-line round checkpoints.

    python scripts/dev/round_digest.py append --files a.js,b.py --tests "24 passed" --threads "next: X"
    python scripts/dev/round_digest.py tail --n 5

The ledger (data/reports/round_digest.jsonl) is meant to be injected into the
next prompt so a long session does not re-read files it already wrote.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

DIGEST_PATH = Path("data/reports/round_digest.jsonl")


def _sha16(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    except OSError:
        return None


def append_entry(path: Path, files: list[str], tests: str = "", threads: str = "",
                 hash_of: list[str] | None = None) -> dict:
    entries = []
    seen = set()
    for name in list(files) + list(hash_of or []):
        if name in seen:
            continue
        seen.add(name)
        entries.append({"path": name, "sha16": _sha16(Path(name))})
    entry = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "files": entries, "tests": tests, "threads": threads}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        handle.write(json.dumps(entry) + "\n")
    return entry


def tail_entries(path: Path, n: int = 5) -> list[dict]:
    if not path.exists():
        return []
    lines = path.read_text().splitlines()[-max(1, n):]
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Append/read mid-session round digests.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    ap = sub.add_parser("append")
    ap.add_argument("--files", default="")
    ap.add_argument("--tests", default="")
    ap.add_argument("--threads", default="")
    ap.add_argument("--hash-of", nargs="*", default=[])
    ap.add_argument("--path", default=str(DIGEST_PATH))
    tp = sub.add_parser("tail")
    tp.add_argument("--n", type=int, default=5)
    tp.add_argument("--path", default=str(DIGEST_PATH))
    args = parser.parse_args(argv)

    path = Path(args.path)
    if args.cmd == "append":
        files = [f.strip() for f in args.files.split(",") if f.strip()]
        entry = append_entry(path, files, args.tests, args.threads, args.hash_of)
        print(json.dumps(entry))
        return 0
    entries = tail_entries(path, args.n)
    if not entries:
        print(f"no round digest yet at {path} — append with: round_digest.py append --files ...")
        return 0
    for entry in entries:
        files = ", ".join(f"{f['path']}@{f['sha16'] or 'missing'}" for f in entry.get("files", []))
        print(f"{entry.get('ts')} | {files} | tests: {entry.get('tests') or '—'} | {entry.get('threads') or ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
