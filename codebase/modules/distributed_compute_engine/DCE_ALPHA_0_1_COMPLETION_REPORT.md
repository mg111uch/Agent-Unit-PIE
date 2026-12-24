# DCE Alpha 0.1 — Completion Report (2026-12-19)

**IMPLEMENTATION COMPLETE — HARDWARE VALIDATION PENDING**
(A08/A12 hardware criteria untested: no Pis attached in dev
environment. No benchmark results fabricated, per handout §24.)

## 1. Implementation summary
Coordinator (laptop, FastAPI+stdlib SQLite) + worker agents (Pi,
stdlib-only Python) implementing handout DCE-A01: authenticated
provisioning/registration, heartbeat/resource reports, rule-based
scheduler, atomic job leasing with retry, bounded `prime_count`
workload executed in a subprocess allowlist runner. Design docs in
`system_devpt_reports/distributed_compute_engine/` (README,
architecture, vision, roadmap).

## 2. Files created
Coordinator (DeepSeek, M-verified): `coordinator/{api,main,config,
auth,database,models,cli}.py`, `coordinator/services/{registry,
scheduler,jobs}.py`, `requirements-coordinator.txt` (fastapi, uvicorn),
`scripts/setup_coordinator.sh`.
Worker (Savant): `node_agent/{main,config,client,hardware_discovery,
resource_monitor,executor,task_runner}.py`, `workloads/prime_count.py`,
`configs/pi01|pi02.example.json`, `scripts/setup_worker.sh`,
`deployment/systemd/pie-dce-worker.service`.
Tests: `tests/test_{registry,scheduler,jobs,auth,integration,
workloads,hardware_discovery}.py`.
Docs: `system_devpt_reports/distributed_compute_engine/{README,
architecture,vision,roadmap}.md` (M) + this report.

## 3. Architecture implemented
Per architecture.md: `/v1` API + health; nodes/jobs SQLite tables
(WAL, FK on, token/lease hashes only); scheduler eligibility =
enabled + heartbeat-fresh (45s) + capabilities + RAM ≥ max(req,128MB)
+ single-active-job + target match; order priority→oldest;
claim via BEGIN IMMEDIATE; lease 90s, attempts-bounded retry,
coordinator-decided outcomes; injectable clock for expiry tests.

## 4. Security
Unique node tokens (SHA-256 at rest, compare_digest, identity-match
enforced, disabled/unknown rejected), plaintext written once at
provisioning with 0600 (live-smoke verified), separate admin token,
Tailscale-only bind guidance with public-bind warning, allowlisted
workload only (subprocess, shell=False, child re-validates, no
eval/exec — grepped clean), bounded inputs, results size-bounded by
workload shape, tokens never logged (auth tests assert no-secret-in-
views).

## 5. Tests (M-run 2026-12-19)
`pytest distributed_compute_engine/tests/ -q` → **48 passed**
(worker 35: workloads+discovery; coordinator 13: auth×2, registry,
scheduler×3, jobs×5 incl. concurrent-claim atomicity + injected-clock
expiry, integration end-to-end). Plus live CLI smoke: provision-node
on fresh DB → token file mode 600, hash-only row in nodes.

## 6. Hardware tests
NONE — no Pis available. A08 (targeted job per Pi) and reconnect
behaviour on real hardware NOT TESTED. OS/arch, throughput, memory
under load: all unmeasured, none invented.

## 7. Resource usage
Unmeasured on target hardware. Coordinator overhead expected small
(FastAPI+SQLite, single-digit MB idle class — NOT a measurement).

## 8. Known issues
- DeepSeek hit free-tier usage limit during coordinator build;
  M completed verification (suite + CLI smoke) — coordinator code
  stands on test evidence, not authorship.
- Worker reconnect-after-outage logic unit-tested only at component
  level; no laptop-simulated two-worker end-to-end run yet (A12).
- 2022-08-08 bhav XLSX decode (stock_analyser, unrelated) pending.

## 9. Deviations from handout
None functional. Docs placed per operator instruction under
`system_devpt_reports/distributed_compute_engine/` (handout §5
proposed DCE-root docs; README pointer + this report at root).

## 10. Acceptance matrix (A01–A15, spec §19)
| ID | Verdict | Evidence |
|---|---|---|
| A01 coordinator+SQLite init | PASS (automated) | integration test; CLI smoke fresh DB |
| A02 two nodes provisioned distinct | PASS (automated) | provision-once test; smoke pi01 |
| A03 authenticate+register | PASS (automated) | auth/registry tests |
| A04 hardware/resource reports stored | PASS (automated) | registry test |
| A05 stale workers excluded | PASS (automated) | scheduler freshness test |
| A06 valid bounded job accepted | PASS (automated) | jobs submit-validation test |
| A07 eligibility-only claims | PASS (automated) | scheduler×3 tests |
| A08 both Pis execute targeted job | **NOT TESTED** | no hardware attached |
| A09 results persisted/retrievable | PASS (automated) | lifecycle + integration tests |
| A10 no duplicate active leases | PASS (automated) | concurrent-claim test (threads) |
| A11 retry policy failed/expired | PASS (automated) | expiry + exhaustion tests, injected clock |
| A12 reconnect after failure | **NOT TESTED** (hardware); component retries in worker loop | needs simulated/hardware run |
| A13 invalid creds/workloads rejected | PASS (automated) | auth + validation tests |
| A14 no arbitrary code execution | PASS | allowlist + shell=False, re-validating child; grepped |
| A15 tests pass, deploy reproducible | PASS (automated); deployment NOT run on Pis | 48 passed; setup scripts written |

## 11. Recommended next step
Laptop-only simulated two-worker end-to-end run (coordinator +
two worker agents as processes on tmp DBs — Savant-trivial), then
the real Pi hardware acceptance (§18) with measured numbers.
