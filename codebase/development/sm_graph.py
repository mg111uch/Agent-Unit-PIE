"""Meta state machine that authors state-machine graphs.

The LLM supplies spec/states/events/transitions; WorkflowEngine enforces the
node sequence and contracts.validate_workflow checks the produced graph.
Export writes graph_editor tuple JSON into data/workflows/ (the canonical store).

CLI: python codebase/development/sm_graph.py {status|advance|validate|revise|export|reset}
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from development.contracts import validate_workflow
from development.workflow_engine import WorkflowEngine

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / "data" / "workflows"
GRAPH = WORKFLOWS / "sm_graph_authoring.json"
SESSION = "sm_graph_authoring"


def _rows(items, key):
    """Normalize a list of strings or objects into labelled row dicts."""
    out = []
    for item in items or []:
        if isinstance(item, str):
            out.append({key: item, "label": item})
        elif isinstance(item, dict):
            row = dict(item)
            row.setdefault(key, "")
            row.setdefault("label", str(row[key]))
            out.append(row)
    return out


def states_of(art):
    rows = _rows(art.get("states"), "id")
    if len(rows) > 1 and not any(r.get("initial") for r in rows):
        rows[0]["initial"] = True  # plain-string convention: first is initial
    return rows


def events_of(art):
    return _rows(art.get("events"), "id")


def contract_graph(art):
    """Project the artifact into the shape contracts.validate_workflow accepts."""
    ids = {str(s["id"]) for s in states_of(art)}
    nexts = {sid: [] for sid in ids}
    edges = []
    for t in art.get("transitions") or []:
        a, b = str(t.get("from", "")), str(t.get("to", ""))
        if a in ids and b in ids:
            edges.append([a, b])
            if b not in nexts[a]:
                nexts[a].append(b)
    nodes = [{"id": sid, "goal": "state", "outputs": [],
              "success": [], "next": nexts[sid]} for sid in ids]
    return {"nodes": nodes, "edges": edges}


def validate_artifact(art):
    """Return (ok, errors) for the authored state machine."""
    states, events = states_of(art), events_of(art)
    sids = [str(s["id"]) for s in states]
    eids = [str(e["id"]) for e in events]
    transitions = art.get("transitions") or []
    errors = []
    if not sids:
        errors.append("no states")
    if len(sids) != len(set(sids)):
        errors.append("duplicate state ids")
    initial = [str(s["id"]) for s in states if s.get("initial")]
    if len(initial) != 1:
        errors.append(f"expected exactly one initial state, got {len(initial)}")
    if not any(s.get("terminal") for s in states):
        errors.append("no terminal state")
    if not transitions:
        errors.append("no transitions")
    for t in transitions:
        for key, pool, kind in (("from", sids, "state"),
                                ("to", sids, "state"),
                                ("event", eids, "event")):
            if str(t.get(key, "")) not in pool:
                errors.append(f"unknown {kind} '{t.get(key, '')}' in transition")
    ok, errs = validate_workflow(contract_graph(art))
    errors.extend(errs)
    if sids and initial:
        adj = {}
        for t in transitions:
            adj.setdefault(str(t.get("from", "")), []).append(str(t.get("to", "")))
        seen, stack = set(), [initial[0]]
        while stack:
            node = stack.pop()
            if node not in seen:
                seen.add(node)
                stack.extend(adj.get(node, []))
        unreachable = [s for s in sids if s not in seen]
        if unreachable:
            errors.append("unreachable states: " + ", ".join(unreachable))
    return (not errors), errors


def export_graph(art, name, force=False):
    """Write graph_editor tuple JSON; name must be a .json basename."""
    name = Path(str(name)).name
    if not name.endswith(".json") or name == ".json":
        raise ValueError("name must be a .json basename")
    target = WORKFLOWS / name
    if target.exists() and not force:
        raise ValueError(f"{name} exists; pass --force to overwrite")
    nodes, edges = [], []
    for i, s in enumerate(states_of(art)):
        sid = str(s["id"])
        shape = "ellipse" if s.get("initial") or s.get("terminal") else "rect"
        color = ("#d4f0c0" if s.get("initial") else
                 "#f0c0c0" if s.get("terminal") else "#ffffff")
        nodes.append([sid, s.get("label", sid), shape, color,
                      260, 80 + i * 110, 150, 70])
    for t in art.get("transitions") or []:
        edges.append([str(t.get("from", "")), str(t.get("to", "")),
                      str(t.get("label") or t.get("event", "")), []])
    target.write_text(json.dumps({"nodes": nodes, "edges": edges}, indent=2) + "\n",
                      encoding="utf-8")
    return target, len(nodes), len(edges)


class SMGraphAuthor:
    """Session over the meta-workflow; state persists under its own id."""

    def __init__(self):
        self.engine = WorkflowEngine(simulator=SESSION)
        self.engine.load_json(GRAPH)
        self.last_validation = None

    @property
    def node(self):
        return self.engine.nodes.get(self.engine.current, {})

    def status(self):
        art = self.engine.outputs
        return {
            "current": self.engine.current,
            "goal": self.node.get("goal", ""),
            "inputs": self.node.get("inputs", []),
            "outputs": self.node.get("outputs", []),
            "success": self.node.get("success", []),
            "allowed": self.engine.allowed(),
            "fragment": self.node.get("mdRef", ""),
            "artifact": {k: art.get(k) for k in
                         ("spec", "states", "events", "transitions", "validation")},
        }

    def advance(self, target, produced=None, success=""):
        # WorkflowEngine checks the *current* node's outputs in `produced`;
        # merge the accumulated artifact so callers only supply new data.
        merged = dict(self.engine.outputs)
        merged.update(produced or {})
        return self.engine.advance(target, merged, success)

    def validate(self):
        if self.engine.current != "validate":
            raise ValueError("advance to the validate node first")
        ok, errors = validate_artifact(self.engine.outputs)
        result = {"ok": ok, "errors": errors,
                  "states": len(states_of(self.engine.outputs)),
                  "events": len(events_of(self.engine.outputs)),
                  "transitions": len(self.engine.outputs.get("transitions") or [])}
        self.last_validation = result
        if ok and self.engine.current == "validate":
            step = self.engine.advance("export", {"validation": result}, "validated")
            result["advanced_to"] = step["to"]
        return result

    def revise(self, produced):
        """Recovery edge validate -> transitions after a failed validation."""
        if self.engine.current != "validate":
            raise ValueError("revise is only available at the validate node")
        produced = dict(produced or {})
        produced.setdefault("validation", self.last_validation or {"ok": False})
        return self.engine.advance("transitions", produced)

    def export(self, name, force=False):
        if self.engine.current != "export":
            raise ValueError("validate successfully before export")
        target, n, e = export_graph(self.engine.outputs, name, force)
        rel = str(target.relative_to(ROOT))
        self.engine.advance("stop", {"graph_json": rel}, "exported")
        return {"ok": True, "path": rel, "nodes": n, "edges": e,
                "current": self.engine.current}

    def reset(self):
        self.engine.reset()
        self.engine._save()  # reset() does not persist on its own
        self.last_validation = None
        return {"ok": True, "current": self.engine.current}


def _produced(args):
    if args.produced_file:
        return json.loads(Path(args.produced_file).read_text(encoding="utf-8"))
    return json.loads(args.produced or "{}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    adv = sub.add_parser("advance")
    adv.add_argument("target")
    adv.add_argument("--produced")
    adv.add_argument("--produced-file")
    adv.add_argument("--success", default="")
    sub.add_parser("validate")
    rev = sub.add_parser("revise")
    rev.add_argument("--produced")
    rev.add_argument("--produced-file")
    exp = sub.add_parser("export")
    exp.add_argument("--name", required=True)
    exp.add_argument("--force", action="store_true")
    sub.add_parser("reset")
    a = ap.parse_args(argv)
    s = SMGraphAuthor()
    actions = {
        "status": s.status,
        "advance": lambda: s.advance(a.target, _produced(a), a.success),
        "validate": s.validate,
        "revise": lambda: s.revise(_produced(a)),
        "export": lambda: s.export(a.name, a.force),
        "reset": s.reset,
    }
    print(json.dumps(actions[a.cmd](), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
