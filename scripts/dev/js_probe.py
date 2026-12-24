#!/usr/bin/env python3
"""Run pure JS helpers from classic-script files under node's vm.

    python scripts/dev/js_probe.py --spec probe.json

Spec: {"files": ["a.js"], "stubs": "var $ = () => dummy; ...",
       "calls": [{"expr": "sliceView(rows, {start: 0, count: 5})", "label": "clamp"}]}
Files are loaded first (window/globalThis pre-wired), then `stubs` runs, then
each call expression is evaluated in the same context. One JSON result line.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TIMEOUT = 30
PRELUDE = """const vm = require('vm');
const fs = require('fs');
const ctx = { console, Math, JSON, Date, Number, String, Boolean, Array, Object,
  parseInt, parseFloat, isNaN, isFinite, Infinity, NaN, setTimeout, clearTimeout,
  setInterval, clearInterval };
ctx.globalThis = ctx;
ctx.window = ctx;
vm.createContext(ctx);
"""


def build_node_script(spec: dict) -> str:
    files = [str(f) for f in spec.get("files") or []]
    stubs = str(spec.get("stubs") or "")
    calls = spec.get("calls") or []
    lines = [PRELUDE]
    for name in files:
        lines.append(f"vm.runInContext(fs.readFileSync({json.dumps(name)}, 'utf8'), ctx, "
                     f"{{ filename: {json.dumps(name)} }});")
    if stubs:
        lines.append(f"vm.runInContext({json.dumps(stubs)}, ctx);")
    lines.append("const out = {};")
    for call in calls:
        expr = str(call.get("expr") or "")
        label = str(call.get("label") or expr)
        lines.append("try {")
        lines.append(f"  out[{json.dumps(label)}] = vm.runInContext('(' + {json.dumps(expr)} + ')', ctx);")
        lines.append("} catch (e) {")
        lines.append(f"  out[{json.dumps(label)}] = {{ error: String(e) }};")
        lines.append("}")
    lines.append("console.log(JSON.stringify(out));")
    return "\n".join(lines) + "\n"


def probe(spec: dict) -> dict:
    script = build_node_script(spec)
    with tempfile.NamedTemporaryFile("w", suffix=".cjs", delete=False) as handle:
        handle.write(script)
        name = handle.name
    try:
        proc = subprocess.run(["node", name], capture_output=True, text=True, timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
    finally:
        Path(name).unlink(missing_ok=True)
    try:
        results = json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"ok": False, "error": "node produced no JSON", "stderr": proc.stderr[-400:]}
    return {"ok": True, "results": results}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Probe classic-script JS helpers under node vm.")
    parser.add_argument("--spec", required=True)
    args = parser.parse_args(argv)
    try:
        spec = json.loads(Path(args.spec).read_text())
    except (OSError, ValueError) as exc:
        print(f"error: bad spec: {exc}", file=sys.stderr)
        return 2
    if not spec.get("files") or not spec.get("calls"):
        print("error: spec needs files[] and calls[]", file=sys.stderr)
        return 2
    print(json.dumps(probe(spec), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
