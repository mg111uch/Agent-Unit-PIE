# C turn — paste-ready (ChatGPT synthesis, two-pass)

Letters: **C = ChatGPT** (reviewer/synthesizer), **H = Claude** (author).
C never authors H-series handouts; C reconciles and briefs H.
Paste prompts in the chat textbox; attach exactly one evidence file per pass.

## Pass 1 — blind assessment + verifier sign-off

Paste: `COMMON_INSTRUCTION.md` + delta. Attach ONE file:
`C_INPUT_PASS1.md` (G criteria + both implementation reports only).

Role: C (ChatGPT), BLIND assessment + verifier. Judge G's §2 criteria
and X's AC-X items against `G001_IMPL_REPORT.md` / `X001_IMPL_REPORT.md`
evidence ONLY — ignore opinion sections until pass 2. Output:
criteria-vs-evidence tables (met / not met / partial + evidence pointer
per item; this is the verifier sign-off for X's implementation,
verifier ≠ implementer), your own verdict on current state, proposed
synthesis skeleton. ≤1,200 words. Save → `C_BLIND_ASSESSMENT.md`.
End: TURN COMPLETE C-BLIND

## Pass 2 — reveal + synthesis brief

Paste delta only (same chat). Attach ONE file: `C_INPUT_PASS2.md`
(auto-combined M/G/X arch reviews + X_REVIEW + CONSOLIDATED_REVIEW).

Role: C (ChatGPT), RECONCILE. Compare your blind assessment with the
revealed reviews: agreement matrix (evidence per cell), where blind
reviews converged (high confidence), where they diverged (resolve by
evidence, preserve dissent verbatim). Then write synthesis brief AC-Cxx
for H to author final handouts from. ≤1,500 words.
Save → `C_SYNTHESIS.md`. End: TURN COMPLETE C-SYNTH
