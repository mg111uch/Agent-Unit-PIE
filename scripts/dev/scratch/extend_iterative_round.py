"""Add iterative_round subgraph to handout_implementation.json (idempotent)."""
import json
from pathlib import Path

p = Path("data/workflows/handout_implementation.json")
d = json.loads(p.read_text())
nodes = [n for n in d["nodes"] if n["id"] != "iterative_round"]
impl = next(n for n in nodes if n["id"] == "implement")
if "iterative_round" not in impl["next"]:
    impl["next"].append("iterative_round")
nodes.append({
    "id": "iterative_round",
    "goal": "Iterative frontend/UI round loop (skeleton -> edit -> page harness -> smoke -> digest), capped; carry state = files touched + last diff; smoke-fail exits back to implement",
    "inputs": ["changed_files"],
    "preconditions": ["implementation_done"],
    "actions": [
        "pie.file_skeleton on the target file first (never whole-file read to change 5 lines)",
        "pie.dev_scratch for harness scripts (repo-persistent; /tmp only for true throwaways)",
        "ui_round chain: skeleton -> exact edits -> node --check -> server_smoke -> round_digest",
        "page harness (concat scripts in load order + DOMContentLoaded): assert the user-visible behaviour, not just syntax",
        "round cap: max 3 rounds per slice, then escalate to awaiting_human with the failing assertion verbatim",
    ],
    "outputs": ["round_report"],
    "success": ["round_pass", "round_skipped"],
    "failure": ["round_fail"],
    "next": ["verify", "implement"],
    "pitfall": "double verification (re-running subagent tests in full); re-deriving harnesses from memory; tmp-only scripts lost on reboot",
    "skip": "iterative_round_skipped:<reason> — non-UI handouts skip honestly",
    "x": 250, "y": 570, "w": 190, "h": 80, "color": "#fff2cc", "shape": "rect",
    "mdRef": "handout_implementation.md#iterative_round",
    "mcp": ["pie.run_affected", "server_smoke", "pie.file_skeleton"],
})
edges = [e for e in d["edges"] if e[0] != "iterative_round" and e[1] != "iterative_round"]
edges += [
    ["implement", "iterative_round", "implementation_done", ["tool:server_smoke — ephemeral boot+probe+kill for server-touching handouts"]],
    ["iterative_round", "verify", "round_pass", ["tool:pie.run_affected"]],
    ["iterative_round", "implement", "round_fail", ["tool:pie.file_skeleton"]],
    ["iterative_round", "verify", "round_skipped", []],
]
d["nodes"] = nodes
d["edges"] = edges
p.write_text(json.dumps(d, indent=2) + "\n")
print("iterative_round added; nodes", len(nodes), "edges", len(edges))
