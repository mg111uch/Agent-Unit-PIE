"""Print SMDE status counts (H07).

    conda run -n myenv python scripts/sim/discovery/smde_status.py
    conda run -n myenv python scripts/sim/discovery/smde_status.py --json
    conda run -n myenv python scripts/sim/discovery/smde_status.py --root data/discovery

Read-only: it never creates or edits a record.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.model_discovery.graph import RelationshipGraph  # noqa: E402
from modules.model_discovery.hypotheses import HypothesisLab  # noqa: E402
from modules.model_discovery.registry import ModelRegistry  # noqa: E402


def collect(root: Optional[str] = None) -> Dict[str, Any]:
    graph = RelationshipGraph(root=root)
    lab = HypothesisLab(root=root)
    registry = ModelRegistry(root=root)
    return {"root": str(graph.path.parent),
            "graph": graph.counts(),
            "hypotheses": lab.counts(),
            "models": registry.summary()}


def render(status: Dict[str, Any]) -> str:
    graph, hyp, models = status["graph"], status["hypotheses"], status["models"]
    lines = [f"SMDE STATUS ({status['root']})", "",
             f"graph     nodes {graph['nodes']} ({graph['nodes_active']} active) | "
             f"edges {graph['edges']} ({graph['edges_active']} active)",
             "          " + ", ".join(f"{k}={v}" for k, v in graph["edges_by_kind"].items()),
             f"hypotheses {hyp['hypotheses']} in {hyp['groups']} groups | " +
             ", ".join(f"{k}={v}" for k, v in hyp["by_status"].items()),
             f"models    {models['models']} ids, {models['versions']} versions | " +
             ", ".join(f"{k}={v}" for k, v in models["by_status"].items())]
    current = {k: v for k, v in models["current"].items() if v}
    if current:
        lines.append("promoted  " + ", ".join(f"{k}@{v}" for k, v in sorted(current.items())))
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=None,
                    help="discovery directory (default: data/discovery)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    status = collect(args.root)
    print(json.dumps(status, indent=1) if args.json else render(status))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
