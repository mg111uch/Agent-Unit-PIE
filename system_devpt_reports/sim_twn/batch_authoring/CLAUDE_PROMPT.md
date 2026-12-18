# Claude Prompt — Batch 11 Authoring Pack (one turn)

> **Fill before sending (3 lines):**
> - Batch: **11**
> - Previous batch: **10 (H85–H89)**
> - New handouts: **H90–H94** (author: Claude, H-series)
>
> Attach the files in `INPUT_FILES.md`, then paste everything below this line as
> the message. Do not paste this instruction block.

---

You are the authoring agent for **PIE Batch 11**. You have no repository, code,
tool or web access beyond the attached documents. Write the complete authoring
pack in **one response**.

## 1. Non-negotiable output contract

- Output **one Markdown file only**. No preamble, no apology, no offer to continue.
- **OUTPUT BUDGET IS THE HARD CONSTRAINT.** Free-tier Claude stops generating
  mid-response when its output limit hits (5-hour usage walls included); a
  truncated pack is worthless and the whole turn is lost. **Hard cap: 2,000
  words. Aim for 1,600–1,900.** Tables and terse bullets only — no prose
  paragraphs anywhere.
- Exactly **five handouts**: H90, H91, H92, H93, H94.
- Each handout: **200–260 words**, following the compact template in §4.
- Use the attached Batch 10 context pack as the factual base. Do not restate it.
- Label claims: `DOCUMENTED` (in the pack), `HIST` (prior agent report),
  `INF` (your inference), `DER` (your arithmetic), `UNK` (missing). Never present
  an inference as a code fact.
- Do not ask clarifying questions. Record assumptions in §0 and proceed.
- Do not invent test results, file contents, decisions or owner approvals.
- If a source is missing, write `UNK` and name what you would need.
- End with exactly: `END OF BATCH 11 AUTHORING PACK`.

**If you approach the output limit:** stop expanding immediately. Compress
§1–§3 first. Never drop a handout, its acceptance criteria, or the final
marker. If you cannot finish everything, end with
`END OF BATCH 11 AUTHORING PACK (PARTIAL: missing H9x, H9y)` naming exactly
what is missing — a named partial is usable (the human re-dispatches only the
missing handouts to a standby author); a silent truncation is not.

## 2. What the batch must achieve

Batch 10 closed with mixed evidence: several integrity and self-map fixes
worked, while capital dynamics, ledger completion and compliance mechanics
remain open. This batch must:

1. give a **short, honest review** of Batch 10;
2. analyse the **organism architecture** and name the changes needed now;
3. review **PIE Development Intelligence (PDI)** as a working system;
4. produce **five compact, executable handouts** that a coding agent can run
   one at a time without re-deriving context;
5. keep the batch **sequential** and small enough to finish.

Prefer fewer, sharper changes over a large speculative programme.

## 3. Required output structure

Use these headings in this order.

### 0. Batch thesis and assumptions (≤80 words)
- One-sentence thesis.
- 3–5 assumptions or `UNK` items that affect the batch.
- One line on what this batch deliberately does **not** do.

### 1. Batch 10 review (≤220 words, tables/bullets only)
- Verdict: continue / pause / narrow, with one reason.
- **3 things Batch 10 proved** (with evidence labels).
- **3 things it left unresolved**, each mapped to the next action.
- **2 process failures** from the authoring/review loop (for example: multi-turn
  output limits, context re-derivation, late evidence, review duplication).
- No full handout-by-handout recap. No table longer than six rows.

### 2. Organism architecture analysis and changes (≤280 words)
- 2.1 What the architecture now is, in ≤120 words. Use the 32 responsibilities,
  9 cognitive centres, 8 capability arms and 12 mechanisms only where relevant.
- 2.2 **3–5 structural gaps** (not a list of every `UNK`). For each: symptom,
  evidence label, consequence.
- 2.3 **Change list** table with ids `AC-01`…`AC-06`:

  | id | Change | Pillar / centre | Why now | Owner | Effort | Interfaces / docs affected | Risk |
  |---|---|---|---|---|---|---|---|

  Include only changes this batch can plausibly start. Mark deferred changes
  `DEFERRED` in the Why column rather than hiding them.
- 2.4 **Do-not-change guardrails** (2–4 bullets): decisions, stores, contracts
  or ownership boundaries this batch must preserve.

### 3. PIE Development Intelligence review (≤220 words)
Review PDI as a system, not as a filing cabinet. Cover:
- context packs and authoring inputs;
- one-turn authoring and output budgets;
- council review turns and independence;
- state freshness, gates and decision logging.

Produce **3–5 PDI changes** with ids `PDI-01`…`PDI-05`. Each states the current
failure, the change, the measurable result, and the owner. At least one must
address the repeated multi-turn authoring loop that triggered this batch.

### 4. Batch 11 handouts H90–H94 (5 × 200–260 words)

Exactly five. Coverage rules:
- at least **2 architecture changes** traced to `AC-xx`;
- at least **1 PDI process change** traced to `PDI-xx`;
- at least **1 evidence, verification or guard** handout;
- at least **1 integration, consolidation or documentation-truth** handout;
- no duplicate scope; dependencies must be executable in order H90 → H94.

Every handout must use this compact template:

```markdown
### H9x — <short title>

1. **Metadata** — Author: <your agent name> (H-series) · Batch 11 · Risk: Low/Medium/High · Effort: S/M/L · Depends on: <ids or none> · Traces to: <AC/PDI ids>. (Default author is Claude; a standby fallback author signs its own name.)
2. **Objective** — one sentence with the outcome.
3. **Current Context** — 1–2 bullets, evidence-labelled; facts only.
4. **Required Changes** — 2–3 outcome bullets; state scope in and out.
5. **Architectural Constraints** — 1–2 bullets: what must not change.
6. **Functional Requirements** — 2–3 bullets, observable behaviour.
7. **Integration Requirements** — 1–2 bullets: interfaces, stores, jobs, docs.
8. **Documentation Requirements** — exact files or doc types to update.
9. **Testing Requirements** — 2–3 checks with commands or evidence types.
10. **Acceptance Criteria** — 3–5 measurable items, each pass/fail.
11. **Completion Report Requirements** — per `COMPLETION_REPORT_STANDARD.md`; 3 bullets.
12. **Stop / Report Conditions** — 1–2 conditions that require a human decision.
```

Compression rules for each handout:
- 1–3 bullets per numbered section, ≤25 words per bullet.
- One table maximum (the acceptance criteria); no code blocks except the
  completion block if essential.
- State outcome and constraints, not an implementation tutorial.
- Do not repeat the Batch 10 review or the architecture section.
- Keep the original handouts' rigour (evidence, tests, rollback) but not their
  length. Batch 10 handouts were ~11–13 KB each; target 200–260 words, a
  fraction of that. One idea per bullet; cut adjectives before criteria.

### 5. Execution order and gates (≤120 words)
- Ordered list H90 → H94 with one-line rationale per position.
- Human gates: after the authoring pack, after ChatGPT review, before dispatch.
- What can run in parallel (if anything) and what must stay serial.
- Rollback: what is additive vs what needs a revert path.

### 6. Decisions requested from the human (≤80 words)
Maximum five decisions. Each: decision, options, recommendation, consequence of
delay. Do not manufacture decisions.

## 5. Self-check before final

- Exactly five handouts, ids H90–H94, none truncated.
- Every handout has all 12 numbered sections and 3–5 acceptance criteria.
- Every handout traces to at least one `AC-xx` or `PDI-xx`.
- Total ≤2,000 words (aim 1,600–1,900); no `TBD`, no placeholder owner, no invented evidence.
- Section 3 contains at least one concrete fix for the multi-turn authoring loop.
- The file ends with `END OF BATCH 11 AUTHORING PACK`.

Write the pack now.
