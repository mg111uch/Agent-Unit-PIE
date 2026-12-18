# D8′ Mechanism Attempt Workflow (formalized 2026-12-14 from H79/K3)

Drive: `conda run -n myenv python scripts/dev/handout_sm.py --graph d8prime_mechanism.json --key mech:<id> status|advance ...`
(or nested under a handout: `--handout <ID>` lifecycle wraps this loop).
Protocol text: `system_devpt_reports/sim_twn/D8prime_protocol_and_candidates.md`;
rule: **MECH-01** (hashed pre-registration + ablation baseline-equality test).

## start — approval recorded, mechanism not yet chosen
`pie.handout_kickoff({handout})` when nested; else `pie.session_delta({})` +
`pie.env_probe({})`. Record the human's per-mechanism approval verbatim —
"let Step A decide" is an approval to *test eligibility*, not a blank cheque
for the pro-ranked card (Batch 7 review: K1 looked mis-targeted for G5).

## recon — read the scored path, not the card prose
`pie.file_skeleton` on the extension area, target gate modules, splits.
Answer per gate: what does scoring actually consume (params? observed
series? standalone helpers like cohort projection?) — the oracle design
follows from gate mechanics. Check: attach point outside frozen files
(`pie.check_before_edit` flags FROZEN), orchestrator gates-job cost (~20s),
vault series actually present (absence is a finding, not a detail to fudge).

## oracle — Step A bounds in scratch copies only
- Scripts live in `/tmp/opencode/` scratch; production never imports them;
  copies are discarded after reporting (numbers + hashes go to durable docs).
- Per candidate: feed the observed path exogenously — or the exact free
  bound the mechanics allow — and re-score primary gates against the
  held-out pass bar. Denominators-only oracles (observed population ratio,
  engine output held fixed) are exact decompositions, label them as such.
- Infeasible oracle (missing vault schedules): bound = baseline, recorded
  as *no headroom shown*, never replaced with invented data.
- `pie.artifact_digest` on gates/diagnosis JSONs; tail all shell output.

## eligibility — mechanical rule, human tie-break
Eligible iff the bound crosses the primary held-out threshold. A primary
gate already passing at baseline has no headroom → not eligible. Exactly
one mechanism proceeds. Ineligible-for-all is a valid PASS outcome
(`stop_report`): report bounds per gate and stop — implementing anyway is
the failure mode this node exists to prevent.

## prereg — hash BEFORE code (the audit trail is timestamps)
Fill the D8′ template: hypothesis, primary/secondary gates with predicted
magnitudes **capped by the oracle bound**, falsifier (binding — see verdict),
regression watch (G4/G7/G9 + G6), leakage/overfit guards, ablation
definition, stop rule. `sha256sum` the file; record hash + time in produced.
Predictions fixed at hash time; post-hoc edits are void (protocol §1.2).

## implement — ext/ only, train-window only, ablation first-class
- Smallest attach point in the extension area; frozen files, thresholds,
  gate definitions, splits untouched.
- Fitting code takes an explicit train list and **refuses held-out rows**
  (leakage test with negative control written before the fit is trusted).
- Ablation switch reproduces the old arithmetic bit-for-bit (unit test);
  inert when the mechanism is not selected.
- Registry edits have hidden consumers (active budget, sourced provenance,
  defaults-in-range, ledger overlaps, units coverage): `pie.gate_loop`
  EARLY after registry changes, not just the new test file.
  `pie.json_patch_lines` for validated JSON edits (unique headers only).

## evaluate_once — one held-out run, orchestrator job, no re-tuning
`orchestrator.py submit --type gates --entrypoint scripts/sim/engine/run_gates.py`
then `worker --once` (one heavy job at a time; worker unit stays disabled).
Identical specs dedupe to the existing succeeded job — record the deduped
id as provenance instead of expecting a rerun; `--force` only for the
mandated ablation control. Job infra failure → `pie.gate_triage`, rerun the
job (not a mechanism evaluation). No parameter changes after viewing results.

## verdict — the falsifier binds even when the primary passes
SUCCESS iff primaries move as predicted AND no falsifier/regression fires.
H79 precedent: G8 primary passed, G5 secondary breached its bound →
**FAILURE**, mechanism rejected. PARTIAL only if the preregistration itself
defined an intermediate outcome. Update the strike count: two consecutive
failures pause all mechanism work for re-diagnosis (protocol §1.7).

## rollback_or_keep — settlement is part of the attempt
FAILURE → disable by switch (default back to ablation value; frozen
registry status), then the mandated ablation gates run must reproduce
baseline rows bit-for-bit. SUCCESS → keep the fitted default. Record fitted
values in registry rationale/report either way (rejected fits stay documented).

## close — hashes, tables, guards, docs
Before/after 11-gate table with attribution; engine tree hash (sorted-file
sha256 manifest) before/after; frozen check via CI; MECH-01 evidence
(prereg hash predates code; ablation test exists); protocol first-application
note + validation ledger + README history; `pie.close_handout` dry-run→confirm
when nested under a handout.

## Pitfalls (encoded above, learned H79 2026-12-14)
1. **SM state can lag the filesystem** when an attempt spans agent sessions
   (H79 Steps A–D existed while SM sat at `recon`): advance the SM at every
   step boundary in-session; an incoming agent audits artifacts (hashes,
   timestamps, orchestrator DB) before trusting SM position.
2. **Baseline measured on the wrong basis**: preregister secondary bounds
   from the same scoring path the held-out run uses ( Step-A scratch
   scoring must call the production gate helpers, deflator included).
3. **Stochastic gate noise**: near-boundary gates (G10 shock draws) flip
   between runs unrelated to the mechanism — attribute only what the
   ablation comparison actually isolates.
4. **Oracle scripts have their own bugs** (H79 first K3 oracle used base
   absorption 0.0 → identical speeds): sanity-check bounds against the
   known baseline row before trusting eligibility arithmetic.
5. **Handoff notes**: every advance carries a one-line `handoff_note` in
   produced (artifacts + next step) so a fresh session resumes from SM
   produced state, not chat memory (graph convention, Batch 8 §6.2).

## What is deliberately NOT formalized
Oracle design per gate (denominator oracles? exogenous-path copies?
free-parameter bounds?) and mechanism shape — both follow from recon
reading of the scored path. The graph requires: bounds per gate, the
eligibility rule applied mechanically, hash-before-code timestamps, one
evaluation, verdict by the hashed rule. It does not script the science.
