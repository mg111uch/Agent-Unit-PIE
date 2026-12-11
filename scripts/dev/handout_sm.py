#!/usr/bin/env python3
"""Driver for contract-format workflows (handout_implementation, auto_improvement).

State persists in data/kernel.db under the workflow key (`handout:<ID>` by
default, or `--key`), so any session can resume mid-flight. The LLM supplies
each node's produced artifact; WorkflowEngine enforces order/outputs/tokens.

    conda run -n myenv python scripts/dev/handout_sm.py --handout H60 status
    conda run -n myenv python scripts/dev/handout_sm.py --handout H60 advance intake \
        --produced '{"packet": {...}}' --success entered
    conda run -n myenv python scripts/dev/handout_sm.py --graph auto_improvement.json \
        --key auto_improvement:ses1 status
    conda run -n myenv python scripts/dev/handout_sm.py validate [--graph FILE]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))
sys.path.insert(0, str(ROOT / "scripts/dev"))

from development.workflow_engine import WorkflowEngine  # noqa: E402
from development.contracts import validate_workflow  # noqa: E402

DEFAULT_GRAPH = ROOT / "data/workflows/handout_implementation.json"


def _graph_path(name: str) -> Path:
    p = Path(name)
    return p if p.is_absolute() or p.exists() else ROOT / "data/workflows" / p.name


def _engine(key: str, graph: Path, persist: bool = True) -> WorkflowEngine:
    eng = WorkflowEngine(simulator=key, persist=persist)
    eng.load_json(graph)
    return eng


def _compact(eng: WorkflowEngine) -> dict:
    """One-screen status (H62 rec): current/allowed/history/token only."""
    return {"current": eng.current, "allowed": eng.allowed(),
            "history": eng.history, "produced_keys": sorted(eng.outputs.keys()),
            "last_token": eng.outputs.get("last_token"),
            "last_outcome": eng.outputs.get("last_outcome")}


def _status(eng: WorkflowEngine) -> dict:
    node = eng.nodes.get(eng.current, {})
    return {"current": eng.current, "goal": node.get("goal", ""),
            "inputs": node.get("inputs", []), "outputs": node.get("outputs", []),
            "success": node.get("success", []), "allowed": eng.allowed(),
            "history": eng.history,
            "produced_keys": sorted(eng.outputs.keys())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--handout", default="", help="handout id, e.g. H60 (state key handout:<ID>)")
    ap.add_argument("--graph", default=str(DEFAULT_GRAPH),
                    help="workflow JSON (basename under data/workflows/ or a path)")
    ap.add_argument("--key", default="", help="full workflow-state key (overrides --handout)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    st = sub.add_parser("status")
    st.add_argument("--compact", action="store_true")
    sub.add_parser("compact")
    adv = sub.add_parser("advance")
    adv.add_argument("target")
    adv.add_argument("--produced", default="")
    adv.add_argument("--produced-file", default="")
    adv.add_argument("--success", default="")
    adv.add_argument("--compact", action="store_true")
    sub.add_parser("reset")
    sub.add_parser("validate")
    a = ap.parse_args(argv)

    graph = _graph_path(a.graph)
    if a.cmd == "validate":
        data = json.loads(graph.read_text())
        ok, errs = validate_workflow(data)
        print(json.dumps({"valid": ok, "errors": errs,
                          "nodes": len(data.get("nodes") or [])}, indent=1))
        return 0 if ok else 1
    key = a.key or (f"handout:{a.handout}" if a.handout else "")
    if not key:
        ap.error("--handout or --key is required for this command")
    eng = _engine(key, graph)
    if a.cmd == "status":
        print(json.dumps(_compact(eng) if a.compact else _status(eng), indent=1, default=str))
        return 0
    if a.cmd == "compact":
        print(json.dumps(_compact(eng), indent=1, default=str))
        return 0
    if a.cmd == "reset":
        eng.reset()
        eng._save()
        print(json.dumps({"ok": True, "current": eng.current}))
        return 0
    if a.cmd == "advance":
        produced = {}
        if a.produced_file:
            produced = json.loads(Path(a.produced_file).read_text())
        elif a.produced:
            produced = json.loads(a.produced)
        merged = dict(eng.outputs)
        merged.update(produced)
        # Engine skips its output check when `produced` is empty (Phase-6
        # permissiveness); the driver is strict: every required output of
        # the current node must be present in the merged artifacts.
        node = eng.nodes.get(eng.current, {})
        missing = [o for o in node.get("outputs", []) if o not in merged]
        if missing:
            print(json.dumps({"ok": False, "error":
                              f"node {eng.current} requires outputs {missing}"}))
            return 1
        try:
            step = eng.advance(a.target, merged, a.success)
        except ValueError as e:
            print(json.dumps({"ok": False, "error": str(e)}))
            return 1
        if a.compact:
            print(json.dumps({"ok": True, **step, "compact": _compact(eng)},
                             indent=1, default=str))
        else:
            print(json.dumps({"ok": True, **step, "status": _status(eng)},
                             indent=1, default=str))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
