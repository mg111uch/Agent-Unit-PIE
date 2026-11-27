"""STR-01 guard: fail when a frozen feature is registered or built.

    conda run -n myenv python scripts/ops/check_freeze.py

The list lives in `data/workflows/freeze.json` (master §14). This check is
deliberately mechanical: registries are scanned for forbidden feature tokens
and frozen code roots must not exist.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FREEZE = ROOT / "data" / "workflows" / "freeze.json"


def load_spec(path: Path = FREEZE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def violations(spec: dict, root: Path = ROOT) -> list[str]:
    hits: list[str] = []
    tokens = [str(t).lower() for t in spec.get("forbidden_tokens", [])]
    for rel in spec.get("registries", []):
        path = root / rel
        if not path.is_file():
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            low = line.lower()
            for token in tokens:
                pattern = r"(?<![a-z0-9])" + re.escape(token) + r"(?![a-z0-9])"
                if re.search(pattern, low):
                    hits.append(f"{rel}:{number}: frozen feature '{token}' is registered")
    for rel in spec.get("forbidden_paths", []):
        if (root / rel).exists():
            hits.append(f"{rel}: frozen feature directory exists")
    return sorted(set(hits))


def main() -> int:
    if not FREEZE.is_file():
        print(f"missing freeze list: {FREEZE}", file=sys.stderr)
        return 2
    hits = violations(load_spec())
    if hits:
        for hit in hits:
            print(f"::error::{hit}", file=sys.stderr)
        return 1
    print("freeze list OK (no frozen feature registered)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
