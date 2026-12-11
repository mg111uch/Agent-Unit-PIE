"""H56 shared support: Hypothesis profiles + scratch-mutant loader.

Profiles (env H56_PROFILE, default fast):
- fast: derandomized, small examples/steps — deterministic CI profile.
- deep: randomized, many examples/steps — on-demand only (one job at a time).
Example databases live under data/hypothesis_examples/ (data/ is untracked).

Why stateful machines (not unit tests): the defects these target are
sequence-shaped — ack starvation only appears when ignored events are pulled
repeatedly; opt-out only bites after contact; caps only break under timestamp
sequences. Each machine file documents this per target.
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

from hypothesis import HealthCheck, settings
from hypothesis.database import DirectoryBasedExampleDatabase

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))
sys.path.insert(0, str(ROOT / "scripts/dev"))

PROFILE = os.environ.get("H56_PROFILE", "fast")
_EXAMPLES = ROOT / "data" / "hypothesis_examples"

settings.register_profile(
    "fast", derandomize=True, max_examples=20, stateful_step_count=25,
    deadline=None, suppress_health_check=[HealthCheck.too_slow])
# Hypothesis rule: derandomize=True implies database=None. The deep profile
# below stores its example database under data/hypothesis_examples/deep/.
settings.register_profile(
    "deep", derandomize=False, max_examples=120, stateful_step_count=60,
    deadline=None, suppress_health_check=[HealthCheck.too_slow],
    database=DirectoryBasedExampleDatabase(str(_EXAMPLES / "deep")))
settings.load_profile(PROFILE if PROFILE in ("fast", "deep") else "fast")

DEEP_RESULT = ROOT / "data/reports/h56_deep_result.json"


def load_scratch_module(source: Path, replacements: list, dest_dir: Path, name: str):
    """Copy a module to scratch with exact-text mutations; fail loudly on drift."""
    text = Path(source).read_text(encoding="utf-8")
    for old, new in replacements:
        assert old in text, f"mutation anchor not found in {source}: {old[:60]!r}"
        text = text.replace(old, new, 1)
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / f"{name}.py"
    target.write_text(text, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(name, target)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def install_fake_dispatch(mod):
    """Replace inbox _dispatch with an in-memory kernel stand-in (save/restore)."""
    orig = mod._dispatch

    def fake_dispatch(event_type, payload):
        if event_type != "payment_settled":
            return "ignored"
        if (payload or {}).get("poison"):
            raise RuntimeError("poison payload")
        return {"echo_amt": (payload or {}).get("amt")}

    mod._dispatch = fake_dispatch
    return lambda: setattr(mod, "_dispatch", orig)
