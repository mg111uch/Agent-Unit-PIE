"""Extend stock_analyser_dev.json with trap->gate->trial->server-scan branch.
Idempotent: re-running replaces nodes/edges with the same ids."""
import json
from pathlib import Path

p = Path("data/workflows/stock_analyser_dev.json")
d = json.loads(p.read_text())
nodes = [n for n in d["nodes"] if n["id"] not in {
    "trap_diagnosis", "gate_design", "shadow_eval", "trial_prereg",
    "server_scan", "verdict_register", "ui_verify"}]
edges = [e for e in d["edges"] if e[0] not in {
    "manual_screen", "gate_design", "shadow_eval", "trial_prereg",
    "server_scan", "verdict_register", "ui_verify"} and e[1] not in {
    "trap_diagnosis", "gate_design", "shadow_eval", "trial_prereg",
    "server_scan", "verdict_register", "ui_verify"}]
# drop the two manual_screen outgoing edges (replaced below), keep ingest->screen
edges = [e for e in edges if not (e[0] == "manual_screen")]

def node(id_, goal, actions, next_, pitfall, skip, outputs, success, mcp=None):
    n = {"id": id_, "goal": goal, "actions": actions, "next": next_,
         "pitfall": pitfall, "skip": skip, "outputs": outputs, "success": success}
    if mcp: n["mcp"] = mcp
    return n

nodes += [
    node("trap_diagnosis",
         "Reproduce the bad trade byte-for-byte before designing any gate (CGPOWER locked-run, AMBUJACEM marginal breakout, SKFINDIA gap-through).",
         ["pull the exact bars + timeline event + journal row for the loss (scripts/dev/scratch/ pattern: one-off probes live in repo, /tmp only for true throwaways)",
          "evaluate_filter on the trap with actual entry price; list which existing gates fired and which missed",
          "kernel_query --topic sim_stock --kind strategy_result|filter_rule (check falsified registry before proposing anything)"],
         ["gate_design", "manual_backtest"],
         "designing a gate from the story instead of the bars; re-testing a kernel-falsified strategy",
         "trap_diagnosis_skipped:<reason> — only with operator waiver recorded",
         ["trap_evidence"],
         ["diagnosed"],
         mcp=["pie.file_skeleton", "pie.structured_read"]),
    node("gate_design",
         "Draft negation/affirmation gates as falsifiable rules (threshold + reason code), Python first, JS mirror only where the UI must evaluate.",
         ["research/filter_v1.py evaluate_filter(..., gates='vN') new gate behind version flag — never edit locked-trial constants in place",
          "mirror in paper_replace.js evaluateFilterV1 only if browser evaluates it (server scan usually supersedes)",
          "golden parity cases in tests/test_filter_parity.py (same fixtures both sides, incl. the trap)"],
         ["shadow_eval"],
         "thresholds tuned on the trap itself with no held-out read; Python/JS divergence (profiles lesson)",
         "gate_design_skipped:<reason>",
         ["gate_spec"],
         ["gates_drafted"],
         mcp=["pie.check_before_edit", "pie.file_skeleton"]),
    node("shadow_eval",
         "Shadow-track PASS and every REJECT reason cohort on actual-entry outcomes before promoting any gate to production scan.",
         ["research/filter_shadow.py (fast preloaded simulator; equivalence-checked vs manual_journal.simulate_row)",
          "read FALSE_NEGATIVE_REPORT.md cohorts: expectancy per gate, PASS vs REJECT, by pattern",
          "if PASS cohort expectancy <= REJECT, say so plainly — gate stays trap-avoidance only"],
         ["trial_prereg"],
         "calling a gate an edge because it blocks the one remembered trap; multi-label reason cohorts summed as if disjoint",
         "shadow_skipped:<reason> — trial may still preregister, but report must carry basis note",
         ["shadow_report"],
         ["shadow_read"],
         mcp=["pie.structured_read"]),
    node("trial_prereg",
         "Hash-lock a NEW preregistration (arms incl. none) BEFORE the full run; append-only ledger; tamper = refuse.",
         ["filter_backtest(_v3).py preregister (params_sha over thresholds snapshot + profiles + gap consts)",
          "smoke --limit run to /tmp ledger first; full run only after smoke timing is known",
          "never edit a locked preregistration in place — supersede-copy + new prereg (prereg_supersede.py)"],
         ["manual_backtest"],
         "tuning thresholds after seeing trial results; editing REASON_ORDER/constants breaks the old locked sha (freeze old snapshots)",
         "trial_skipped:<reason>",
         ["prereg_doc"],
         ["registered"],
         mcp=["pie.check_before_edit"]),
    node("server_scan",
         "Promote the gate into the live scan path server-side: one POST evaluates the pool, browser gets winner+funnel only.",
         ["POST /api/paper/manual/scan-replace (Python evaluate_filter with profiles+gates; stepwise floors 8/5/3/0)",
          "verdicts append to data/filter_verdicts_dump.md server-side (batched per scan, deduped); timeline endpoint strips filter_* fields",
          "TestClient smoke + page harness: scan must fill/empty per funnel, zero per-candidate requests"],
         ["ui_verify"],
         "browser-side per-candidate fetches (full-history days=0 storm); JS/Python profile divergence deciding trades differently",
         "server_scan_skipped:<reason> — client scan allowed only with recorded reason",
         ["scan_endpoint"],
         ["scan_live"],
         mcp=["server_smoke", "pie.run_affected"]),
    node("ui_verify",
         "Verify the D6 surface the operator actually sees: funnel line, census, charts step 1:1, step-back restores exactly.",
         ["concat harness over all 9 paper scripts (temp file, DOMContentLoaded dispatch) — auto-start, Next/Prev/jump, peek, scan fill",
          "node --check every touched JS; wc -l <500 per file (split or compress, never silently exceed)",
          "replay-stepper snapshot semantics: -1 restores prior UI incl. removing auto-replace rows"],
         ["manual_review"],
         "script load-order/TDZ wiring (ensureManualWired) — new wiring goes through DOMContentLoaded in paper_manual.js; parity claims from syntax-check only",
         "ui_verify_skipped:<reason>",
         ["ui_evidence"],
         ["ui_verified"],
         mcp=["pie.file_skeleton"]),
    node("verdict_register",
         "Register the outcome where the next agent will find it: kernel strategy_result/filter_rule + trials ledger + docs registry.",
         ["kernel topic_ops batch (dry-run gate preview first; shorten premise if similarity-blocked — never force without recorded reason)",
          "kernel_query fetch-verify the new node + ledger_parity_check --strict",
          "docs_update loop (DATA_POLICY registry rows for new artifacts)"],
         ["register"],
         "verdict only in chat (next session re-runs the falsified trial); long premises tripping the contradiction gate",
         "verdict_skipped:<reason> — must be revisited before any promotion claim",
         ["verdict_node"],
         ["registered"],
         mcp=["pie.kernel_retrieve", "pie.session_summary(record)"]),
]
nodes += []
by_id = {n["id"]: n for n in nodes}
# manual_screen: route trap suspicion to diagnosis, keep the two existing exits
ms = by_id["manual_screen"]
ms["next"] = ["manual_backtest", "manual_review", "trap_diagnosis"]
ms["actions"] = list(ms["actions"]) + [
    "if a taken trade traps (gap-through-stop, locked-run chase, marginal breakout): route to trap_diagnosis before any new gate work"]
mb = by_id["manual_backtest"]
mb["next"] = ["manual_review", "shadow_eval"]
pm = by_id["paper_mtm"]
pm["actions"] = list(pm["actions"]) + [
    "replay charges: roundtripCost deducted once per entered position in capital strip (entry estimate incl. exit leg); PnL% net subtracts flat 46bps — know which number you are quoting"]

E = [
    ["manual_screen", "manual_backtest", "screened", []],
    ["manual_screen", "manual_review", "screened", []],
    ["manual_screen", "trap_diagnosis", "trap_spotted", ["tool:scripts/dev/kernel_query.py --topic sim_stock --kind strategy_result|filter_rule"]],
    ["trap_diagnosis", "gate_design", "diagnosed", []],
    ["trap_diagnosis", "manual_backtest", "diagnosed_no_gate", []],
    ["gate_design", "shadow_eval", "gates_drafted", ["tool:research/filter_v1.py evaluate_filter + tests/test_filter_parity.py"]],
    ["shadow_eval", "trial_prereg", "shadow_read", ["tool:research/filter_shadow.py -> FALSE_NEGATIVE_REPORT.md"]],
    ["trial_prereg", "manual_backtest", "registered", ["gate: params_sha must verify before run (tamper = refuse)"]],
    ["manual_backtest", "manual_review", "falsified_or_survived", []],
    ["manual_backtest", "shadow_eval", "needs_shadow_read", []],
    ["server_scan", "ui_verify", "scan_live", ["tool:server_smoke + TestClient scan-replace smoke"]],
    ["ui_verify", "manual_review", "ui_verified", []],
    ["manual_review", "paper_mtm", "decided", []],
    ["paper_mtm", "verdict_register", "marked", ["tool:scripts/dev/ledger_parity_check.py --strict"]],
    ["verdict_register", "register", "registered", ["tool:pie.kernel_retrieve (fetch-verify new node)"]],
]
edges = edges + E
d["nodes"] = nodes
d["edges"] = edges
d["meta"]["flexibility"] = ("Skip tokens on every advisory node record a reason and keep the graph moving; "
                           "only preregistration hash-match and kernel verdict registration are gating. "
                           "MCP annotations are hints with shell equivalents legitimate — no tool-forcing.")
d["meta"]["pitfalls_2026_12"] = [
    "browser scan downloading full history (days=0) per rejected candidate -> server scan-replace",
    "JS/Python profile divergence deciding trades differently -> parity golden tests",
    "editing REASON_ORDER/constants breaking a locked trial sha -> freeze old snapshots",
    "re-stepping an exit duplicating dump/journal appends -> server dedupe keys + run_id",
    "tmp-only harnesses lost on reboot -> repo scripts/dev/scratch per AGENTS.md script-placement rule",
    "load-order TDZ wiring (ensureManualWired) -> DOMContentLoaded in paper_manual.js, var flags",
    "long kernel premises tripping the similarity gate -> dry-run first, shorten, never force silently",
]
p.write_text(json.dumps(d, indent=2) + "\n")
print("extended", p, "nodes", len(nodes), "edges", len(edges))
