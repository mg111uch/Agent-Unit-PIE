# H55 — Amendment proposals (diffs for human decision; NOT applied)

H55 P9: `PROJECT_RULES.md` and `decisions.json` are human-owned. Nothing below
was edited. Apply only on explicit human approval.

## A. PROJECT_RULES.md — FireFlow modification exception (SD-029)

Current text (§Modules and ownership) says FireFlow is an "external repo,
never modified by these handouts", while economy/FF-track handouts (H41–H52)
modified it with approval. Proposed replacement:

```diff
-- **economy (PIE):** broker between FireFlow and TWN/SIM. **FireFlow (FF):** sensors, actuators, system of record for transactions and identities; external repo, never modified by these handouts.
+- **economy (PIE):** broker between FireFlow and TWN/SIM. **FireFlow (FF):** sensors, actuators, system of record for transactions and identities; external repo. SIM/TWN/SMDE handouts never modify FF; economy/FF-track handouts may modify FF only with explicit human approval for that handout (the H41–H52 pattern), and must report the change as a conflict-free exception, not silently.
```

## B. decisions.json — D6 resolved

CONTRACT.md records approval of §1/§3/§4 on 2026-11-14; `decisions.json`
still says D6 `OPEN`.

```diff
-  "D6": {"title": "integration/CONTRACT.md approve or reject", "state": "OPEN", "decided_at": null, "owner": "human", "note": "Decide after reading the file (unseen)."},
+  "D6": {"title": "integration/CONTRACT.md approve or reject", "state": "APPROVED", "decided_at": "2026-11-14", "owner": "human", "note": "§1/§3/§4 approved by user 2026-11-14 (CONTRACT.md header). H55 proposal; apply on human confirmation."},
```

## C. Closure rule (new text for HANDOVER §Core Invariants / PROJECT_RULES)

```diff
+- **Closed means checked:** an item may be marked closed/DONE only with a named executable check (test, probe, or command) recorded in `system_devpt_reports/sim_twn/rules_registry.json`. Items without one are flagged `UNVERIFIED CLOSURE` in the State Brief until a check exists. `PARTIAL` is a legitimate, stated result — never upgrade evidence to close an item.
```

## Decisions pending (from H55)

- D6 confirmation (proposal B above).
- PROJECT_RULES FireFlow-exception wording (proposal A above).
- Closure-rule adoption (proposal C above).
