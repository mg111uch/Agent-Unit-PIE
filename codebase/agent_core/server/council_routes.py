"""Council Context Pack API.

Projects an allowlisted documentation manifest into one Markdown pack so
external council agents receive an identical corpus + pack_id. Build/list are
read-only. The single write path is the explicit human-gated publish, which
reuses the existing `require_auth` and closes the `context_pack` workflow.

Also serves the council turn-rotation table (read-only): live
`batch_authoring:<batch>` workflow state from kernel.db plus the one-file
input bundles on disk, so the human sees author/turn status without
reconstructing it from chat (free-tier authors stall on usage walls;
`author_fallback` reassigns to a standby member).
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from fastapi import Depends, HTTPException, Query

from agent_core.server import app
from agent_core.server.auth import require_auth
from agent_core.server import council_pack as pack
from agent_core.server import council_publish as publish

_WS = Path(__file__).resolve().parents[3]
_RUNS = _WS / "batch_authoring/runs"
SENTINEL = "<!-- TEMPLATE:BLANK -->"  # keep in sync council_turn_init.py


def _rotation_state(batch: str) -> dict:
    """Live batch_authoring state (read-only sqlite), {} when never started."""
    db = _WS / "data/kernel.db"
    if not db.exists():
        return {}
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            row = con.execute(
                "SELECT current, history_json, outputs_json FROM workflow_states "
                "WHERE simulator=?", (f"batch_authoring:{batch}",)).fetchone()
        finally:
            con.close()
    except sqlite3.Error:
        return {}
    if not row:
        return {}
    return {"current": row[0],
            "history": json.loads(row[1] or "[]"),
            "outputs": json.loads(row[2] or "{}")}


def rotation_payload(batch: str = "batch11") -> dict:
    st = _rotation_state(batch)
    outputs = st.get("outputs") or {}
    history = st.get("history") or []
    current = st.get("current")
    plan = outputs.get("review_plan") or {}
    planned = plan.get("turns") if isinstance(plan.get("turns"), list) else None
    # Batch 11 handouts were standby-authored by D (DeepSeek): D-series ids.
    # H-series ids are reserved for Claude-authored handouts (operator rule).
    if batch == "batch11":
        handout_ids = [f"D_{i + 1:03d}" for i in range(5)]
    else:
        handout_ids = [f"H{90 + i}" for i in range(5)]
    turns_done = max(0, history.count("council_rotation") - 1)
    turns = []
    for i, hid in enumerate(handout_ids):
        p = planned[i] if planned and i < len(planned) else {}
        reviewer = (p.get("reviewer") if isinstance(p, dict) else None) or "— (plan pending)"
        if i < turns_done:
            status = "done"
        elif current == "council_rotation" and i == turns_done:
            status = "current"
        elif current in ("plan_gate", "chatgpt_review"):
            status = "awaiting plan"
        else:
            status = "pending"
        turns.append({"turn": i + 1, "handout": hid, "reviewer": reviewer,
                      "status": status})
    # Author/failure truth lives in council_cycle outputs (the batch_authoring
    # track is legacy rotation state and went stale when D standby-authored).
    cyc_outputs = _cycle_state(batch).get("outputs") or {}
    # Single-track (OPT M9): author/failure truth lives ONLY in council_cycle
    # outputs; the legacy batch_authoring track no longer backfills them.
    assignment = cyc_outputs.get("author_assignment") or {}
    bundles = []
    names = ["CLAUDE_INPUT.md", "CHATGPT_INPUT.md", "CLAUDE_OUTPUT.md",
             "DEEPSEEK_OUTPUT.md", "D_REVIEW.md", "D_INPUT_PASS.md",
             "CHATGPT_OUTPUT.md"]
    run_dir = _RUNS / batch
    if run_dir.exists():  # architecture-review turn artifacts (Muse/Gemini/Grok)
        names += sorted(p.name for p in run_dir.glob("*_ARCH_REVIEW.md"))
    for name in names:
        p = _RUNS / batch / name
        bundles.append({
            "path": str(p.relative_to(_WS)),
            "exists": p.exists(),
            "bytes": p.stat().st_size if p.exists() else 0,
        })
    def _filled_file(p: Path) -> bool:
        # Blank paste-targets carry the TEMPLATE:BLANK sentinel (created by
        # council_turn_init.py); existence alone must not flip a stage done.
        return _is_filled(p)

    def _exists(name: str) -> bool:
        p = _RUNS / batch / name
        return p.exists() and _filled_file(p)

    def _glob(pattern: str) -> bool:
        d = _RUNS / batch
        return d.exists() and any(_filled_file(p) for p in d.glob(pattern))

    # G -> implement -> X -> implement -> consolidate -> C cycle (FixesIssues
    # §3, two-pass blind protocol). Status from artifact existence; first
    # incomplete stage is "current".
    raw_stages = [
        ("context", "Context pack", "Context tab",
         "Build pack (preset authoring) → PIE-CTX-B10-….md",
         "PIE-CTX-B10 pack_id + hash",
         "The one evidence file every member receives — identical for all, so "
         "reviews are comparable. Contains Batch 10 outcomes, architecture "
         "docs, live state, rules and decisions. Build it once per cycle."),
        ("m_arch", "M blind arch review", "M (Muse)",
         "Common pack + COMMON_INSTRUCTION",
         "M_ARCH_REVIEW.md",
         "Muse's independent architecture review, written blind (no peer "
         "reviews seen). Expected: verdict, gaps with citations, ranked "
         "change proposals. Frozen before any reveal."),
        ("g_arch", "G blind review + handout", "G (Gemini)",
         "Same pack + COMMON_INSTRUCTION + G delta (blind)",
         "G_ARCH_REVIEW.md (+ G handout items / NO_CHANGE_REQUIRED)",
         "Gemini's independent review PLUS its implementable items (AC-Gxx) "
         "with acceptance criteria — the work the coding agent will build. "
         "Also blind: G has not seen M's review."),
        ("x_arch", "X blind arch review", "X (Grok)",
         "Context pack ONLY (identical to G) + COMMON_INSTRUCTION",
         "X_ARCH_REVIEW.md",
         "Grok's independent architecture review, pack only. Three blind "
         "reviews (M/G/X) converging independently = high-confidence signal; "
         "added later in reveal via agreement matrix."),
        ("impl_g", "Implement G handout", "Coding agent (M/D)",
         "Approved G items only + acceptance criteria",
         "G001_IMPL_REPORT.md (changed files, tests, evidence)",
         "The coding agent builds G's approved items and reports facts only: "
         "changed files, tests run, evidence, deviations, blocked items. "
         "No opinions — verification comes next, from a different agent."),
        ("x_blind", "X verify implementation", "X (Grok)",
         "G criteria + raw implementation evidence (NOT M review)",
         "X_VERIFY.md, frozen before reveal",
         "X checks each acceptance criterion against implementation evidence "
         "BEFORE seeing anyone's opinions. Frozen first-pass verdicts keep "
         "verification honest; saved before the reveal pass."),
        ("x_reconcile", "X reconcile + handout", "X (Grok)",
         "Own blind review + M review + implementation report",
         "X handout items or NO_CHANGE_REQUIRED",
         "Now X sees M's review and its own findings side by side: agreement "
         "matrix with evidence, then corrective items (AC-Xxx) — or an "
         "explicit NO_CHANGE_REQUIRED if evidence justifies none."),
        ("impl_x", "Implement X handout + verify", "Coding agent ≠ verifier",
         "Approved X items; verifier ≠ implementer",
         "X001_IMPL_REPORT.md + verifier sign-off",
         "A coding agent implements X's corrections. Verification is signed "
         "by a different agent (C's blind pass) — nobody approves their own "
         "implementation. This loop repeats until verified or human stops it."),
        ("consolidate", "Consolidate M+G+X", "Synthesizer (≠ authors)",
         "All blind reviews + implementation evidence; dissent preserved",
         "CONSOLIDATED_REVIEW.md (blind-weighted)",
         "One synthesis of all blind reviews + verified evidence. Blind "
         "convergence weighs most; minority dissent is kept verbatim, never "
         "averaged away. Majority agreement alone proves nothing."),
        ("c_synth", "C blind → reconcile", "C (ChatGPT)",
         "Own blind assessment first, then M/G/X reviews",
         "C synthesis brief for H (reconciled findings, dissent preserved)",
         "ChatGPT first assesses the evidence alone (blind), then reconciles "
         "with M/G/X reviews and writes the brief H will author from. C "
         "synthesizes; C does not author H-series handouts."),
        ("h_author", "H authors final handouts", "H (Claude)",
         "C synthesis brief + consolidated evidence",
         "Final handouts (H-series by Claude; standby D-series by D) (human gate: draft_gate)",
         "Claude turns the synthesis into the final executable handouts "
         "(H-series). Output budget ≤2,000 words; if Claude's limit hits, "
         "the standby-author fallback takes the remainder."),
        ("execute", "Execute batch handouts", "Coding agents",
         "Final handouts via handout_implementation, one at a time",
         "§10 reports + batch combined report",
         "Each handout runs through the normal implementation workflow and "
         "closes with its §10 report. Serial by default — later handouts may "
         "depend on earlier evidence. Batch closes with the combined report."),
    ]
    sm = _cycle_state(batch)
    sm_outputs = sm.get("outputs") or {}
    # Operator-console "Skip turn": turns recorded unavailable (outputs.
    # skipped_turns) render as skipped, never as silently done.
    skip_key_by_stage = {"m_arch": "M:blind_arch", "g_arch": "G:blind_arch",
                         "x_arch": "X:blind_arch", "x_blind": "X:blind_verify",
                         "x_reconcile": "X:reconcile",
                         "consolidate": "consolidate:main", "c_synth": "C:synth",
                         "h_author": "H:author"}
    skipped_keys = _skipped_keys(sm_outputs)
    done_flags = {
        "context": bool(st),
        "m_arch": _exists("M_ARCH_REVIEW.md"),
        "g_arch": _exists("G_ARCH_REVIEW.md"),
        "x_arch": _exists("X_ARCH_REVIEW.md"),
        "impl_g": _glob("G*_IMPL_REPORT.md"),
        "x_blind": _exists("X_VERIFY.md"),
        "x_reconcile": _exists("X_REVIEW.md") or _glob("HANDOUT_X*.md"),
        "impl_x": _glob("X*_IMPL_REPORT.md"),
        "consolidate": _exists("CONSOLIDATED_REVIEW.md"),
        "c_synth": _exists("C_SYNTHESIS.md") or _exists("CHATGPT_OUTPUT.md"),
        "h_author": _exists("CLAUDE_OUTPUT.md") or _exists("DEEPSEEK_OUTPUT.md"),
        "execute": bool(outputs.get("execution_state")),
    }
    stages, seen_open = [], False
    for sid, title, agent, give, expect, detail in raw_stages:
        done = done_flags.get(sid, False)
        skipped = (skip_key_by_stage.get(sid) in skipped_keys) and not done
        status = ("done" if done else "skipped" if skipped
                  else ("current" if not seen_open else "pending"))
        seen_open = seen_open or not (done or skipped)
        stages.append({"id": sid, "title": title, "agent": agent,
                       "give": give, "expect": expect, "detail": detail,
                       "status": status, "skipped": skipped})
    nxt = next_transition(sm.get("current"), sm_outputs,
                          _filled_names(batch))
    sk = skip_transition(sm.get("current"), sm_outputs, _filled_names(batch))
    return {
        "ok": True, "batch": batch, "key": f"batch_authoring:{batch}",
        "current": current, "history": history,
        "started": bool(st),
        "author": assignment.get("author") or "Claude (default)",
        "draft_failure": cyc_outputs.get("draft_failure"),
        "turns": turns, "turns_done": turns_done, "bundles": bundles,
        "stages": stages,
        "skipped_turns": _skipped_turns(sm_outputs),
        "sm": {"key": f"council_cycle:{batch}",
               "current": sm.get("current"), "history": sm.get("history") or [],
               "allowed": sm.get("allowed") or [],
               "next": nxt,
               "next_skip": {"enabled": sk["ready"], "member": sk["member"],
                             "stage": sk["stage"], "target": sk["target"],
                             "hint": sk["hint"]},
               "can_back": len(sm.get("history") or []) > 0},
    }


def _cycle_state(batch: str) -> dict:
    """Live council_cycle SM state (read-only); {} when never started."""
    db = _WS / "data/kernel.db"
    if not db.exists():
        return {}
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            row = con.execute(
                "SELECT current, history_json, outputs_json FROM workflow_states "
                "WHERE simulator=?", (f"council_cycle:{batch}",)).fetchone()
        finally:
            con.close()
    except sqlite3.Error:
        return {}
    if not row:
        return {}
    return {"current": row[0], "history": json.loads(row[1] or "[]"),
            "outputs": json.loads(row[2] or "{}")}


def _is_filled(p: Path) -> bool:
    """Filled = no template sentinel, or reply pasted below header whose
    tail carries the end marker. Canonical rule: kernel.dev_artifacts."""
    from kernel.dev_artifacts import is_filled
    return is_filled(p)


def _filled_names(batch: str) -> set:
    from kernel.dev_artifacts import filled_names
    return filled_names(_RUNS / batch)


_BLIND_MEMBERS = [("M", "M_ARCH_REVIEW.md"), ("G", "G_ARCH_REVIEW.md"),
                  ("X", "X_ARCH_REVIEW.md")]

def _load_edge_tokens() -> dict:
    """Graph-canonical edge tokens (ARCH-D07 increment): derived from
    council_cycle.json edges (first token per (from,to) wins, matching the
    historical happy-path preferences); static fallback if graph unreadable.
    Drift vs the synthesizer is caught by scripts/dev/graph_projection_check.py."""
    try:
        doc = json.loads((_WS / "data/workflows/council_cycle.json").read_text())
        tokens: dict = {}
        for e in doc.get("edges", []):
            if len(e) >= 3:
                tokens.setdefault((e[0], e[1]), e[2])
        if tokens:
            return tokens
    except Exception:
        pass
    return {
        ("start", "context"): "entered",
        ("context", "pre_turn_check"): "context_ready",
        ("pre_turn_check", "blind_reviews"): "turn_eligible",
        ("pre_turn_check", "context"): "turn_cooldown",
        ("blind_reviews", "blind_reviews"): "more_blind",
        ("blind_reviews", "handout_select"): "all_blind_done",
        ("handout_select", "implement"): "approved",
        ("handout_select", "blind_reviews"): "rejected",
        ("implement", "x_blind_review"): "implemented",
        ("implement", "handout_select"): "blocked_approval",
        ("x_blind_review", "x_reconcile"): "blind_done",
        ("x_reconcile", "implement_correct"): "reconciled",
        ("implement_correct", "consolidate"): "verified",
        ("implement_correct", "handout_select"): "blocked_approval",
        ("consolidate", "c_synth"): "consolidated",
        ("c_synth", "h_author"): "synth_done",
        ("h_author", "execute"): "draft_ready",
        ("h_author", "author_fallback"): "output_limit",
        ("author_fallback", "execute"): "fallback_ready",
        ("author_fallback", "handout_select"): "author_blocked",
        ("execute", "close"): "executed",
        ("close", "done"): "closed",
    }


EDGE_TOKENS = _load_edge_tokens()


def _skipped_turns(outputs: dict) -> list:
    turns = (outputs or {}).get("skipped_turns") or []
    return [t for t in turns if isinstance(t, dict) and t.get("key")]


def _skipped_keys(outputs: dict) -> set:
    return {t["key"] for t in _skipped_turns(outputs)}


def _with_skip(outputs: dict, key: str, member: str, stage: str) -> list:
    turns = list(_skipped_turns(outputs))
    if key not in {t["key"] for t in turns}:
        turns.append({"key": key, "member": member, "stage": stage,
                      "reason": "unavailable", "via": "console skip"})
    return turns


# Single-agent stages a console skip may bypass: stage -> (member, skip key,
# target, token, produced-without-skipped_turns). Tokens live in each node's
# success list (h_author's pre-existing output_limit failure token routes to
# author_fallback; author_fallback's author_blocked routes to handout_select).
_SINGLE_SKIP = {
    "x_blind_review": ("X (Grok)", "X:blind_verify", "x_reconcile",
                       "blind_unavailable",
                       {"blind_assessment": {"member": "X (Grok)",
                                             "artifact": None, "skipped": True}}),
    "x_reconcile": ("X (Grok)", "X:reconcile", "implement_correct",
                    "reconcile_unavailable",
                    {"x_handout": {"artifact": None, "skipped": True}}),
    "consolidate": ("Synthesizer", "consolidate:main", "c_synth",
                    "consolidate_unavailable",
                    {"consolidated_review": {"path": None, "skipped": True}}),
    "c_synth": ("C (ChatGPT)", "C:synth", "h_author", "synth_unavailable",
                {"synthesis": {"path": None, "skipped": True}}),
    "h_author": ("H (Claude)", "H:author", "author_fallback", "output_limit",
                 {"draft": {"author": "standby",
                            "expected_path": "DEEPSEEK_OUTPUT.md"},
                  "draft_failure": {"reason": "author_unavailable",
                                    "detail": "H turn skipped via operator "
                                              "console (agent unavailable)"},
                  "author_assignment": {"author": "standby (console)"}}),
    "author_fallback": ("standby author", "standby:fallback", "handout_select",
                        "author_blocked",
                        {"draft": {"author": "none", "skipped": True},
                         "author_assignment": {"author": "none — fallback "
                                                         "turn skipped"}}),
}
_STAGE_ARTIFACTS = {
    "x_blind_review": ["X_ARCH_REVIEW.md"],
    "x_reconcile": ["X_REVIEW.md"],
    "consolidate": ["CONSOLIDATED_REVIEW.md"],
    "c_synth": ["C_SYNTHESIS.md"],
    "h_author": ["CLAUDE_OUTPUT.md", "DEEPSEEK_OUTPUT.md"],
    "author_fallback": ["CLAUDE_OUTPUT.md", "DEEPSEEK_OUTPUT.md"],
}


def skip_transition(current, outputs: dict, filled: set,
                    standby_author: str | None = None) -> dict:
    """Pure synthesizer for the console Skip-turn button.

    Skipping records the turn in outputs.skipped_turns (reason=unavailable)
    and advances past it with an honest skip token — the stage renders as
    skipped, never as done. Disabled when the stage artifact is already
    filled (Advance is the right button then) or no agent turn is pending.
    """
    outputs = outputs or {}
    filled = filled or set()
    cur = current or "start"
    base = {"target": None, "token": None, "produced": None, "member": None,
            "stage": cur, "key": None, "ready": False,
            "hint": "no agent turn to skip at this stage"}
    if cur == "blind_reviews":
        keys = _skipped_keys(outputs)
        for member, fname in _BLIND_MEMBERS:
            if fname not in filled and f"{member}:blind_arch" not in keys:
                key = f"{member}:blind_arch"
                return {**base, "target": "blind_reviews",
                        "token": "member_unavailable", "member": member,
                        "key": key, "ready": True,
                        "hint": f"skip {member} blind review (recorded unavailable)",
                        "produced": {"review_round": {"member": member,
                                                      "artifact": fname,
                                                      "skipped": True},
                                     "skipped_turns": _with_skip(
                                         outputs, key, member, cur)}}
        return {**base, "hint": "all blind reviews done or skipped — use Advance"}
    spec = _SINGLE_SKIP.get(cur)
    if not spec:
        return base
    member, key, target, token, produced = spec
    if any(a in filled for a in _STAGE_ARTIFACTS.get(cur, [])):
        return {**base, "member": member, "key": key,
                "hint": "artifact already filled — use Advance"}
    if key in _skipped_keys(outputs):
        return {**base, "member": member, "key": key,
                "hint": f"{member} turn already recorded skipped"}
    p = dict(produced)
    if cur == "h_author" and standby_author:
        # Console standby picker: record WHO takes the fallback turn.
        letter = standby_author.split(" ", 1)[0]
        p["author_assignment"] = {"author": f"{standby_author} (standby via console skip)"}
        p["draft"] = {"author": letter,
                      "expected_path": "DEEPSEEK_OUTPUT.md" if letter == "D"
                      else "CLAUDE_OUTPUT.md"}
    p["skipped_turns"] = _with_skip(outputs, key, member, cur)
    return {**base, "target": target, "token": token, "member": member,
            "key": key, "ready": True,
            "hint": f"skip {member} turn at {cur} (recorded unavailable)",
            "produced": p}


def next_transition(current, outputs: dict, filled: set) -> dict:
    """Pure synthesizer: console Advance button → (target, token, produced).

    ready=False with a hint when the stage's artifact is not filled yet.
    """
    def need(names, target, token, produced):
        missing = [n for n in names if n not in filled]
        if missing:
            return {"target": target, "token": token, "produced": produced,
                    "ready": False,
                    "hint": f"waiting for filled artifact(s): {', '.join(missing)}"}
        return {"target": target, "token": token, "produced": produced,
                "ready": True, "hint": ""}

    cur = current or "start"
    if cur == "start":
        return {"target": "context", "token": "entered", "produced": None,
                "ready": True, "hint": ""}
    if cur == "context":
        ctx = outputs.get("context") or {
            "pack_id": "PIE-CTX-AUTH-45983E9369",
            # Preflight roster (OPT-D07): every letter assigned or explicitly
            # skipped at bind; standby order pre-registered for author_fallback.
            "roster": {"standby_order": ["D", "M", "C"],
                       "note": "assign or explicitly skip every letter at bind; "
                               "quota/availability preflight before blind stage"}}
        return {"target": "pre_turn_check", "token": "context_ready",
                "produced": {"context": ctx}, "ready": True, "hint": ""}
    if cur == "pre_turn_check":
        return {"target": "blind_reviews", "token": "turn_eligible",
                "produced": {"turn_ledger_row": {"via": "console advance"},
                             "eligible_at": None},
                "ready": True, "hint": ""}
    if cur == "blind_reviews":
        keys = _skipped_keys(outputs)
        for member, fname in _BLIND_MEMBERS:
            if fname not in filled and f"{member}:blind_arch" not in keys:
                return {"target": "blind_reviews", "token": "more_blind",
                        "produced": {"review_round": {"member": member,
                                                      "artifact": fname}},
                        "ready": True, "hint": f"next blind review: {member} ({fname})"}
        return {"target": "handout_select", "token": "all_blind_done",
                "produced": {"review_round": {"member": "X",
                                              "artifact": "X_ARCH_REVIEW.md"}},
                "ready": True, "hint": ""}
    if cur == "handout_select":
        sel = outputs.get("selected_work") or {
            "items": ["AC-G01 (blocked: approval)", "AC-G02", "AC-G03"]}
        return {"target": "implement", "token": "approved",
                "produced": {"selected_work": sel}, "ready": True, "hint": ""}
    if cur == "implement":
        impl = sorted(n for n in filled if n.startswith("G") and n.endswith("_IMPL_REPORT.md"))
        if not impl:
            return {"target": "x_blind_review", "token": "implemented",
                    "produced": {"implementation_report": {"path": None}},
                    "ready": False,
                    "hint": "waiting for filled G*_IMPL_REPORT.md"}
        return need(impl[:1], "x_blind_review", "implemented",
                    {"implementation_report": {"path": impl[0]}})
    if cur == "x_blind_review":
        return need(["X_ARCH_REVIEW.md"], "x_reconcile", "blind_done",
                    {"blind_assessment": {"member": "X (Grok)",
                                          "artifact": "X_ARCH_REVIEW.md"}})
    if cur == "x_reconcile":
        return need(["X_REVIEW.md"], "implement_correct", "reconciled",
                    {"x_handout": {"artifact": "X_REVIEW.md"}})
    if cur == "implement_correct":
        impl = sorted(n for n in filled if n.startswith("X") and n.endswith("_IMPL_REPORT.md"))
        if not impl:
            return {"target": "consolidate", "token": "verified",
                    "produced": {"implementation_report": {"path": None},
                                 "verification": {"by": "C (ChatGPT) pass 1",
                                                  "artifact": "C_BLIND_ASSESSMENT.md"}},
                    "ready": False,
                    "hint": "waiting for filled X*_IMPL_REPORT.md"}
        return need(impl[:1], "consolidate", "verified",
                    {"implementation_report": {"path": impl[0]},
                     "verification": {"by": "C (ChatGPT) pass 1",
                                      "artifact": "C_BLIND_ASSESSMENT.md"}})
    if cur == "consolidate":
        return need(["CONSOLIDATED_REVIEW.md"], "c_synth", "consolidated",
                    {"consolidated_review": {"path": "CONSOLIDATED_REVIEW.md"}})
    if cur == "c_synth":
        return need(["C_SYNTHESIS.md"], "h_author", "synth_done",
                    {"synthesis": {"path": "C_SYNTHESIS.md"}})
    if cur == "h_author":
        for name in ("CLAUDE_OUTPUT.md", "DEEPSEEK_OUTPUT.md"):
            if name in filled:
                return {"target": "execute", "token": "draft_ready",
                        "produced": {"draft": {"path": name}},
                        "ready": True, "hint": ""}
        return {"target": "execute", "token": "draft_ready",
                "produced": {"draft": {"path": "CLAUDE_OUTPUT.md"}},
                "ready": False,
                "hint": "waiting for filled artifact(s): CLAUDE_OUTPUT.md "
                        "(or standby DEEPSEEK_OUTPUT.md)"}
    if cur == "author_fallback":
        assign = outputs.get("author_assignment") or {"author": "standby (console)"}
        for name in ("CLAUDE_OUTPUT.md", "DEEPSEEK_OUTPUT.md"):
            if name in filled:
                return {"target": "execute", "token": "fallback_ready",
                        "produced": {"draft": {"path": name},
                                     "author_assignment": assign},
                        "ready": True, "hint": ""}
        return {"target": "execute", "token": "fallback_ready",
                "produced": {"draft": {"path": "CLAUDE_OUTPUT.md"},
                             "author_assignment": assign},
                "ready": False,
                "hint": "waiting for filled standby draft: CLAUDE_OUTPUT.md "
                        "or DEEPSEEK_OUTPUT.md"}
    if cur == "execute":
        return {"target": "close", "token": "executed",
                "produced": {"execution_state": {"via": "console advance"}},
                "ready": True, "hint": ""}
    if cur == "close":
        return {"target": "done", "token": "closed",
                "produced": {"cycle_report": {"status": "closed via console"}},
                "ready": True, "hint": ""}
    return {"target": None, "token": None, "produced": None, "ready": False,
            "hint": f"no transition from {cur}"}


def _engine(batch: str):
    from development.workflow_engine import WorkflowEngine
    eng = WorkflowEngine(simulator=f"council_cycle:{batch}", persist=True)
    eng.load_json(_WS / "data/workflows/council_cycle.json")
    return eng


def ctl_transition(batch: str, action: str, author: str | None = None) -> dict:
    """Advance/back/skip the council_cycle SM by one step (human-gated)."""
    eng = _engine(batch)
    st = eng.status()
    if action == "skip":
        sk = skip_transition(st["current"], st["outputs"], _filled_names(batch),
                             standby_author=author or None)
        if not sk["ready"]:
            raise HTTPException(status_code=409, detail=sk["hint"] or "nothing to skip")
        eng.advance(sk["target"], sk["produced"], sk["token"])
        return {"transition": sk, "state": eng.status()}
    if action == "advance":
        nxt = next_transition(st["current"], st["outputs"], _filled_names(batch))
        if not nxt["ready"]:
            raise HTTPException(status_code=409, detail=nxt["hint"] or "not ready")
        eng.advance(nxt["target"], nxt["produced"], nxt["token"])
        return {"transition": nxt, "state": eng.status()}
    if action == "back":
        visited = list(st["history"]) + [st["current"]]
        if len(visited) < 2:
            raise HTTPException(status_code=409, detail="already at start")
        outputs = dict(st["outputs"])
        # Replay passes the FINAL outputs dict at every step, so skipped_turns
        # would leak past the landing node; truncate to skips strictly before it.
        order = {n: i for i, n in enumerate(eng.nodes)}
        landed = visited[-2]
        outputs["skipped_turns"] = [
            t for t in _skipped_turns(outputs)
            if order.get(t.get("stage"), 99) < order.get(landed, 99)]
        eng.reset()
        prev = "start"
        for target in visited[1:-1]:
            token = EDGE_TOKENS.get((prev, target), "")
            eng.advance(target, outputs, token)
            prev = target
        return {"transition": {"target": eng.current, "token": "step_back"},
                "state": eng.status()}
    raise HTTPException(status_code=400, detail=f"unknown action: {action}")


@app.get("/api/operator/context-pack/presets")
def context_pack_presets(_user: dict = Depends(require_auth)):
    return {"ok": True, "presets": pack.preset_summaries()}


@app.get("/api/operator/context-pack")
def context_pack(
    preset: str = Query("architecture", min_length=1, max_length=40),
    question: str = Query("", max_length=4000),
    _user: dict = Depends(require_auth),
):
    try:
        return pack.build_pack(preset, question)
    except KeyError:
        raise HTTPException(status_code=404,
                            detail=f"unknown context pack preset: {preset}")


@app.get("/api/operator/catalog-stamp")
def catalog_stamp(_user: dict = Depends(require_auth)):
    """Catalog version handshake (ARCH-D02 increment): clients compare this
    hash against their cached MCP catalog to detect staleness instead of
    silently using outdated tool schemas after code edits."""
    import hashlib
    import json as _json
    from agent_core.tools import registry
    from agent_core.tools.exposure import exposed_categories
    tools = registry.to_mcp_tools(categories=sorted(exposed_categories()))
    digest = hashlib.sha256(
        _json.dumps(tools, sort_keys=True).encode()).hexdigest()[:16]
    generation = 0
    try:
        from kernel.persistence.db import kernel_db_ro
        generation = kernel_db_ro.catalog_generation()
    except Exception:
        pass
    return {"ok": True, "hash": digest, "exposed": len(tools),
            "generation": generation}


@app.get("/api/operator/council")
def council_rotation(batch: str = Query("batch11", min_length=1, max_length=40),
                     _user: dict = Depends(require_auth)):
    """Turn-rotation table for one batch-authoring run (read-only)."""
    return rotation_payload(batch)


@app.post("/api/operator/council/ctl")
def council_ctl(payload: dict, user: dict = Depends(require_auth)):
    """Advance/back one council_cycle SM step (human JWT; console buttons)."""
    batch = str(payload.get("batch") or "batch11")
    action = str(payload.get("action") or "")
    author = str(payload.get("author") or "").strip() or None
    result = ctl_transition(batch, action, author=author)
    return {"ok": True, "batch": batch, "result": result,
            "rotation": rotation_payload(batch)}


@app.get("/api/operator/context-pack/published")
def context_pack_published(_user: dict = Depends(require_auth)):
    return {"ok": True, "items": publish.list_packs()}


@app.post("/api/operator/context-pack/publish")
def context_pack_publish(payload: dict,
                         user: dict = Depends(require_auth)):
    """Human-gated publish: the caller confirms review, then the pack is copied
    into agent_packets/context/published/ and workflow state is closed."""
    preset = str(payload.get("preset") or "")
    question = str(payload.get("question") or "")
    approved_by = str(payload.get("approved_by")
                      or user.get("username") or user.get("id") or "").strip()
    try:
        built = pack.build_pack(preset, question)
    except KeyError:
        raise HTTPException(status_code=404,
                            detail=f"unknown context pack preset: {preset}")
    if payload.get("confirm") is not True:
        raise HTTPException(status_code=400,
                            detail="publish requires confirm=true after human review")
    if not approved_by:
        raise HTTPException(status_code=400, detail="approved_by is required")
    reviewed = str(payload.get("pack_id") or "").strip()
    if reviewed and reviewed != built["pack_id"]:
        raise HTTPException(
            status_code=409,
            detail="sources changed since review; rebuild the pack and review again")
    try:
        return publish.publish_pack(built, approved_by)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
