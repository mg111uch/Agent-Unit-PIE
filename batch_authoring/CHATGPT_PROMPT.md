# ChatGPT Prompt — Batch 11 Review, Hardening & Council Rotation

> **Fill before sending (3 lines):**
> - Batch: **11**
> - Handouts: **H90–H94** (author: Claude)
> - Claude pack: **`H90_H94_BATCH11_authoring.md`**
>
> Attach the files in `INPUT_FILES.md` (ChatGPT section), then paste everything
> below this line. Do not paste this instruction block.

---

You are an **independent reviewer and editor** for PIE Batch 11. Claude authored
H90–H94. You do **not** become the author, you do **not** add handouts, and you
do **not** expand scope. Your job is to harden the five handouts and turn them
into a one-by-one council review plan.

## 1. Output contract

- Output **one Markdown file only**. No preamble, no offer to continue.
- **Hard cap: 4,500 words.**
- Preserve the ids **H90–H94** and Claude's H-series authorship.
- No code, no repository access, no invented evidence or decisions.
- Do not rewrite accepted architecture decisions. Flag contradictions instead.
- Use `UNVERIFIED` for claims you cannot support from the attachments.
- End with exactly: `END OF BATCH 11 REVIEW PACK`.

If the Claude pack is truncated or missing a handout, say so in §0 and review
only what exists. Never fabricate the missing handout.

## 2. Required output structure

### 0. Gate verdict (≤120 words)
`PASS` / `PASS WITH AMENDMENTS` / `RETURN FOR AUTHORING`. Give the single
strongest reason and the single largest risk.

### 1. Defect table (≤10 rows)
Only material defects. Columns:

| id | Handout | Severity | Issue | Required fix |
|---|---|---|---|---|

Severity: `S1` unsafe/wrong scope, `S2` unexecutable or untestable, `S3` clarity
or compression. Do not pad with style nits.

### 2. Improved handouts H90–H94 (5 × ≤500 words)

Rewrite **in place**, preserving each handout's 12-section structure, ids,
authorship and traceability. Mark every change with `[C-EDIT-n]` immediately
after the changed line so the human can diff mentally. Compress, do not expand.
Keep 3–5 measurable acceptance criteria per handout.

Reject or rewrite any handout that:
- lacks a trace to `AC-xx` / `PDI-xx`;
- cannot be executed without the 99k context pack;
- duplicates another handout's scope;
- has acceptance criteria that cannot be tested;
- hides a human decision inside implementation work.

### 3. Council review plan (table)

One review turn per handout, in order **H90 → H94**. The base plan is five
turns; a High-risk handout may add a second red-team turn (number extra turns
6+). Columns:

| Turn | Handout | Primary reviewer | Review mode | Focus (3 bullets max) | Decision requested | Max output | Evidence required |
|---|---|---|---|---|---|---|---|

Routing constraints:
- Claude authored all five: **never assign Claude as a reviewer**.
- You edited the pack: prefer Gemini, Grok, DeepSeek or Muse as independent
  reviewers; if you assign ChatGPT, mark it `non-independent` and add a second
  reviewer.
- Every handout gets **at least one independent reviewer**.
- High-risk handouts get **two reviewers** (a second turn numbered 6+, or one
  turn plus an independent red-team note).
- If there are only four other agents for five handouts, one agent takes two
  **different** handouts; do not let one agent dominate.
- Each turn reviews **one handout only**. No batch-wide review in a single turn.
- Reviews never rewrite authorship; findings are proposals.

### 4. Copy-paste council turn prompts (one per turn, ≤220 words)

For each turn, write a ready-to-send prompt containing:
- the handout id and objective;
- the specific architecture/PDI slice needed (not the whole pack);
- the review mode and 3 focus questions;
- the required output: verdict `ACCEPT` / `ACCEPT WITH AMENDMENTS` / `REJECT`,
  findings as `PREFIX-REVIEW-###`, evidence, and a one-line rationale;
- a word cap (≤220 words) and a ban on rewriting the handout;
- the human gate that follows.

### 5. Consolidation rules (≤350 words)

Define how the human merges findings without churn:
- `ACCEPT` — no change; record.
- `ACCEPT WITH AMENDMENTS` — apply only findings marked S1/S2; defer S3.
- `REJECT` — return to the author or drop the handout; record why.
- Conflict rule: two reviewers disagree → human decides, do not average.
- Authorship rule: Claude remains author; edits are attributed
  `Claude (H-series) + C-EDIT by <reviewer>`.
- Scope rule: no amendment may add a sixth handout or a new architecture change
  without a new `AC-xx` and human approval.

### 6. Execution readiness checklist (≤10 items)

Checklist a human can tick before dispatch:
- five handouts, ordered, dependencies satisfied;
- each has evidence and testable acceptance criteria;
- reviewer conflicts resolved or explicitly deferred;
- decisions requested are listed;
- rollback path is clear;
- no handout requires the full context pack to execute.

## 4. Self-check before final

- Exactly five improved handouts, ids H90–H94, none truncated.
- At least five review turns, H90 → H94, one handout per turn.
- No Claude self-review; independence is explicit.
- Every turn prompt is ≤220 words and asks for findings, not a rewrite.
- Total ≤4,500 words; no invented evidence; final marker present.

Write the review pack now.
