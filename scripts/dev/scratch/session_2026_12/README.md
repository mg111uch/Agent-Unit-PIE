# Session 2026-12-21/22 scratch scripts

Promoted from `/tmp/opencode/` (2026-12-22) per the AGENTS.md
"Script placement" rule — reusable analysis/smoke scripts from the
Filter v1/v2 + lazy-timeline sessions. Run from workspace root with
`conda run -n myenv`.

| File | Purpose |
|---|---|
| `annotate_run.py` | One-shot: load bhav, `annotate_actual` the full timeline JSON, rewrite JSON + rebuild SQLite index (schema v2). Backup the JSON first. |
| `lazy_verify.py` | Visible-count check: lazy chunks vs full JSON at sampled dates. |
| `lazy_status_smoke.py` | TestClient smoke: timeline status + lazy/full queries. |
| `smoke_lazy.py`, `smoke_oracle.py`, `smoke_diff.py`, `smoke_status.py` | Lazy-chunk oracle/diff/status smoke variants from the lazy-timeline build. |
| `debug_p3.py` | P3 detector debug probe. |

Throwaway logs/JSONL specs from the same session were intentionally
left in `/tmp` (one-time use only).
