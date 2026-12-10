"""H51 L2: the remote workflow and the local CI runner stay in step."""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WF = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
LOCAL = (ROOT / "scripts" / "ops" / "ci_local.py").read_text(encoding="utf-8")

FAST_KEYWORDS = [
    "secret scan", "containment guard", "path check", "freeze check",
    "db copy guard", "durability self-test", "doc parity gate",
    "capability graph parity", "cci report", "fast tier", "kernel smoke",
]


def _steps(job: str) -> list[dict]:
    return [s for s in WF["jobs"][job]["steps"] if "name" in s]


def _named(name_start: str) -> dict:
    for step in _steps("fast"):
        if step["name"].lower().startswith(name_start):
            return step
    raise AssertionError(f"no fast step named {name_start!r}")


def test_every_local_step_has_a_workflow_step():
    names = [s["name"].lower() for s in _steps("fast")]
    missing = [k for k in FAST_KEYWORDS if not any(k in n for n in names)]
    assert not missing, missing
    extra = [n for n in names if not any(k in n for k in FAST_KEYWORDS)]
    assert extra == ["install (core only)"], extra  # local uses the conda env


def test_cci_skips_loudly_without_held_data():
    run = _named("cci report")["run"]
    assert "data/country_accounts.db" in run and "SKIP" in run


def test_kernel_smoke_seeds_fresh_checkout_and_never_retries():
    run = _named("kernel smoke")["run"]
    assert "if [ ! -f data/kernel.db ]" in run
    assert "backfill_topics.py" in run
    assert run.count("smoke_kernel.py") == 1


def test_fireflow_job_runs_both_local_suites():
    runs = " ".join(s.get("run", "") for s in _steps("fireflow"))
    assert "npm ci --prefix fireflow/backend" in runs
    assert "npm test --prefix fireflow/backend -- --runInBand --forceExit" in runs
    assert "npm run test:unit --prefix fireflow/backend" in runs
    checkout = next(s for s in WF["jobs"]["fireflow"]["steps"]
                    if "repository" in (s.get("with") or {}))
    assert "FIREFLOW_TOKEN" in str(checkout["with"])


def test_local_path_check_mirrors_grep_semantics():
    # grep sees `path:line:`; the local scan must filter on that same record.
    assert 'record = f"{path.relative_to(ROOT)}:{no}:{line}"' in LOCAL
    assert '"agent_tools" not in record' in LOCAL
