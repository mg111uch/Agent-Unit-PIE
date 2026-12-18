# IMP_D_R6 — D (DeepSeek) improvement suggestions, round 6 (cycle close)

Source: D persistent subagent session `ses_d7dbf240affeV9O529szn91C4m`,
transcribed by M from its report (2026-12-18). Advisory; triage by M/operator.

| ID | Observation | Suggestion | Effort | Priority |
|---|---|---|---|---|
| IMP-D41 | Report header "A-first, then B" + "PASS packets" while open-actions row 1 says authorization entry still blank. Skimming reader can take A-first as approval to bisect. | Bold line under header: "No Packet A authorization recorded — read-only bisection is NOT authorized"; keep sole authorization record in `D_003_decision_packets.md` Operator records, cite it from report. | S | high |
| IMP-D42 | Open-actions row 2 owner gate "Authorized scope only" (not an owner), no blocked-by link; row 3 unclear whether B waits on authorization (row 1) or bisection run (row 2). | Add `Blocked by` column (`—`, `#1`, `#1+#2`); state in header whether "then B" means after authorization or after bisection. | S | med |
| IMP-D43 | Consistency section cites bare hash prefixes while D_005 required typed `HASH(recorded, <source>)` form. | Apply typed-hash rule to completion reports too; run probe on them; record source + observation status per hash. | S | low |
| IMP-D44 | REG-26 token corrected after artifact passed require-field/probe; no re-probe/re-close record shown. | Post-verification edits append re-probe result + approver line to the report. | S | med |
| IMP-D45 | All 22 open actions are operator/counsel/Claude; lessons stay inside `runs/batch11/`. | Batch 12 kickoff: gate dispatch on open-actions table; copy index + open IMP-D items into batch12 run dir with applied/open marker. | S | med |

TURN COMPLETE IMP-D-R6 (as reported by D)
