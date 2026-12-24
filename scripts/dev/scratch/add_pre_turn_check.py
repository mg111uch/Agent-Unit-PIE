"""Insert pre_turn_check node into data/workflows/council_cycle.json (idempotent)."""
import json
from pathlib import Path

p = Path("data/workflows/council_cycle.json")
d = json.loads(p.read_text())
nodes = [n for n in d["nodes"] if n["id"] != "pre_turn_check"]
ctx = next(n for n in nodes if n["id"] == "context")
ctx["next"] = ["pre_turn_check" if t == "blind_reviews" else t for t in ctx["next"]]
nodes.append({
    "id": "pre_turn_check",
    "goal": "Gate every external council turn: member cooldown elapsed and question not already asked (ledger check + record intent before sending)",
    "inputs": ["member", "module", "topic", "question_path"],
    "preconditions": ["context_ready"],
    "actions": [
        "council_turn_clock.py check --member <M> --module <mod> --topic <topic> --question <QUESTION.md> (exit 0 ready / 2 cooldown / 3 duplicate / 4 unknown)",
        "on READY: council_turn_clock.py record --member <M> ... --kind intent BEFORE pasting into the web UI",
        "on filled reply: record --kind filled (or backfill from output mtime+marker)",
        "duplicate or cooldown: wait for eligible_at or re-scope the topic; never re-ask a settled (module, topic) — read the synthesis/kernel outcome node first",
    ],
    "outputs": ["turn_ledger_row", "eligible_at"],
    "success": ["turn_eligible"],
    "failure": ["turn_cooldown", "duplicate_question"],
    "next": ["blind_reviews", "context"],
    "pitfall": "recording after sending (clock then measures the reply, not the send); treating eligible_at as exact (web walls reset opaquely — confirm in UI); inventing windows for members with null limits",
    "skip": "pre_turn_check_skipped:<reason> — internal subagent turns (no external wall) may skip with reason recorded",
    "x": 250, "y": 300, "w": 190, "h": 80, "color": "#fff2cc", "shape": "rect",
    "mdRef": "council_cycle.md#pre_turn_check",
    "mcp": ["council_turn_clock"],
})
edges = [e for e in d["edges"] if e[0] != "pre_turn_check" and e[1] != "pre_turn_check"]
edges = [e for e in edges if not (e[0] == "context" and e[1] == "blind_reviews")]
edges += [
    ["context", "pre_turn_check", "context_ready", []],
    ["pre_turn_check", "blind_reviews", "turn_eligible",
     ["tool:council_turn_clock check (exit 0)"]],
    ["pre_turn_check", "context", "turn_cooldown",
     ["tool:council_turn_clock check (exit 2, eligible_at in output)"]],
    ["pre_turn_check", "context", "duplicate_question",
     ["tool:council_turn_clock check (exit 3, duplicates listed)"]],
]
d["nodes"], d["edges"] = nodes, edges
p.write_text(json.dumps(d, indent=2) + "\n")
print("pre_turn_check added; nodes", len(nodes), "edges", len(edges))
