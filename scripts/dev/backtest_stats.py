#!/usr/bin/env python3
"""Compact table over pattern_trials.jsonl (base / variant / trial2 lines).

    python scripts/dev/backtest_stats.py [--trials PATH] [--sha SUBSTR] [--type TYPE] [--json]

TYPE is base|variant|trial2; the line shape decides when omitted.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DEFAULT = "codebase/modules/stock_analyser/research/pattern_trials.jsonl"


def classify(line: dict) -> str:
    if line.get("trial_type") == "trial2":
        return "trial2"
    if line.get("trial_type") == "variant" or "variant" in line:
        return "variant"
    return "base"


def pattern_rows(line: dict) -> dict:
    kind = classify(line)
    results = line.get("results")
    if kind == "trial2":
        return results or {}
    if kind == "variant" and isinstance(results, dict):
        # Variant lines nest results as {variant: {pattern: {n, exp_net46, placebo_p}}}.
        flat = {}
        for variant, pats in results.items():
            if isinstance(pats, dict):
                for name, stats in pats.items():
                    flat[f"{variant}:{name}"] = stats
        return flat
    if isinstance(results, dict):
        return results
    patterns = line.get("patterns")
    return patterns if isinstance(patterns, dict) else {}


def load(path: Path, sha: str | None = None, kind: str | None = None) -> list[dict]:
    out = []
    if not path.exists():
        return out
    for raw in path.read_text().splitlines():
        try:
            line = json.loads(raw)
        except ValueError:
            continue
        if sha and not str(line.get("params_sha", "")).startswith(sha):
            continue
        if kind and classify(line) != kind:
            continue
        out.append(line)
    return out


def render(lines: list[dict]) -> str:
    out = []
    for line in lines:
        kind = classify(line)
        sha = str(line.get("params_sha", ""))[:8]
        pats = pattern_rows(line)
        cells = []
        for name, stats in pats.items():
            if not isinstance(stats, dict):
                continue
            cells.append(f"{name} n={stats.get('n', stats.get('n_trades', '?'))}"
                         f" exp={stats.get('exp_net46', stats.get('expectancy', {}).get('net46') if isinstance(stats.get('expectancy'), dict) else '?')}"
                         f" p={stats.get('placebo_p', '?')}")
        out.append(f"{line.get('ts', '?')} | {kind:7} | {sha} | " + "; ".join(cells))
    return "\n".join(out) if out else "(no matching trial lines)"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Summarize the pattern trial ledger.")
    parser.add_argument("--trials", default=DEFAULT)
    parser.add_argument("--sha")
    parser.add_argument("--type", choices=("base", "variant", "trial2"))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    lines = load(Path(args.trials), args.sha, args.type)
    if args.json:
        print(json.dumps([{"ts": l.get("ts"), "type": classify(l),
                           "params_sha": l.get("params_sha"),
                           "patterns": pattern_rows(l)} for l in lines], indent=2))
    else:
        print(render(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
