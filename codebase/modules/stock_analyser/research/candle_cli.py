"""Standalone-compatible parsers and CLI for the candle pattern detector.

Usage: ``python -m modules.stock_analyser.research.candle_cli INPUT -o signals.json
[--strictness strict|moderate|relaxed]``. Accepts trades YAML export files
(lookahead section deliberately ignored) or OHLCV CSV files.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path

try:
    from .candle_patterns import Candle
    from .candle_report import build_output
except ImportError:  # direct script execution from the research directory
    from candle_patterns import Candle
    from candle_report import build_output


def number(x):
    if x is None or x == "":
        return None
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def parse_export(path: Path) -> dict[str, list[Candle]]:
    """Parse the custom trades_*.yaml export; deliberately ignores lookahead."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    bars: dict[str, list[Candle]] = {}
    in_bars = False
    symbol = None
    for raw in lines:
        line = raw.rstrip()
        if line.strip() == "lookahead_bars:":
            in_bars = True
            continue
        if not in_bars:
            continue
        m = re.match(r"^  ([A-Z0-9_.&-]+):\s*$", line)
        if m:
            symbol = m.group(1)
            bars.setdefault(symbol, [])
            continue
        m = re.match(r"^\s{4,}(\d+(?:\.\d+)?(?:,\s*[-+]?\d+(?:\.\d+)?){6})\s*$", line)
        if m and symbol:
            vals = [number(v.strip()) for v in m.group(1).split(",")]
            if len(vals) == 7 and all(v is not None for v in vals):
                o, h, l, c, qty, turnover, delivery = vals
                bars[symbol].append(Candle(o, h, l, c, qty, turnover, delivery))
    return {s: cs for s, cs in bars.items() if cs}


def parse_csv(path: Path) -> dict[str, list[Candle]]:
    out: dict[str, list[Candle]] = {}
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        required = {"symbol", "open", "high", "low", "close"}
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError(f"CSV requires columns: {sorted(required)}")
        for r in reader:
            s = r["symbol"].strip().upper()
            c = Candle(*(number(r.get(k)) for k in ("open", "high", "low", "close")),
                       number(r.get("qty")), number(r.get("turnover")),
                       number(r.get("delivery")), r.get("date") or None)
            out.setdefault(s, []).append(c)
    for cs in out.values():
        cs.sort(key=lambda x: x.date or "")
    return out


def main():
    ap = argparse.ArgumentParser(
        description="Scan OHLCV candles for mechanical candlestick patterns.")
    ap.add_argument("input", type=Path,
                    help="Input trades_*.yaml export or OHLCV CSV")
    ap.add_argument("-o", "--output", type=Path, default=Path("signals.json"))
    ap.add_argument("--strictness", choices=("strict", "moderate", "relaxed"),
                    default="moderate")
    args = ap.parse_args()
    data = (parse_export(args.input)
            if args.input.suffix.lower() in (".yaml", ".yml") else parse_csv(args.input))
    result = build_output(data, args.strictness)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False),
                           encoding="utf-8")
    print(f"Scanned {len(data)} symbols; emitted {result['signals_count']} pattern matches.")
    print(f"JSON written to: {args.output}")


if __name__ == "__main__":
    main()
