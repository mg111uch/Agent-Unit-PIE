# X turn — Grok (three passes: blind arch → verify → reconcile)

**X = Grok.** Paste prompts in the chat textbox (like Gemini); attach
exactly one evidence file per pass. Saved outputs go in the prepared
blanks in this folder.

## Pass 1 — blind architecture review (pack ONLY)

Paste: `COMMON_INSTRUCTION.md` + delta:
Role: X (Grok), BLIND architecture review. Attach ONE file:
`X_INPUT_PASS1.md` (context pack only — identical corpus G received).
No peer reviews exist in this file, by design. Write your independent arch review: verdict (3–4 binding constraints), gaps table with file citations, change list AC-Xxx (max 6, or NO_CHANGE_REQUIRED), one PDI suggestion. ≤1,200 words. End: TURN COMPLETE ARCH-X

Save reply → `X_ARCH_REVIEW.md`.

## Pass 2a — verify implementation (evidence before opinions)

Role: X (Grok), VERIFY pass. Attach `X_INPUT_PASS2.md`. Judge §2 criteria (AC-G01…G03) against G001_IMPL_REPORT.md evidence ONLY — ignore §1 opinions until pass 2b. Output: criteria table (met / not met + evidence pointer per criterion), discrepancies found, and disposition of the blocked AC-G01 approval ask (proceed or park?). Save → `X_VERIFY.md`. End: TURN COMPLETE X-VERIFY

## Pass 2b — reconcile (reveal)

Paste delta only (same chat — your pass-1/2a replies are in this history;
in a fresh chat also paste `X_ARCH_REVIEW.md` + `X_VERIFY.md`). Attach ONE
file: `X_INPUT_PASS2B.md` (auto-combined M + G blind arch reviews).

Role: X (Grok), RECONCILE pass. Attach `X_INPUT_PASS2B.md`. Compare
M's and G's blind reviews against your pass-1 arch review and pass-2a
verification: agreement matrix (claim × agree/disagree, evidence per
cell), findings you withdraw or add, strongest counter-argument to the
consensus. Then AC-Xxx corrective items or `NO_CHANGE_REQUIRED`, and
confirm/overturn your AC-G01 disposition (proceed or park?).
≤1,200 words. Save → `X_REVIEW.md`. End: TURN COMPLETE X-REVIEW
