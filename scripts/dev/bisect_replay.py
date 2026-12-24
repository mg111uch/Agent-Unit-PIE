#!/usr/bin/env python3
"""Commit bisection replay with joint 2x2 resource-mode ablation (NOV-D05).

    python scripts/dev/bisect_replay.py --commits c1,c2,... \
        --config ARCHIVED.json --worktree /tmp/wt --out RESULTS.json \
        [--ablate-at-first-bad] [--keep-wt]

For each commit: detached checkout in the scratch worktree, then replay the
archived inner config at n=512 / sobol / seed=7 using that worktree's own
`scenarios.run_sweep` in a child process (runner script lives outside the
worktree in /tmp, never shell=True). Classify GOOD (dual1000 >= 1), BAD
(dual1000 == 0), or ERROR (replay/checkout failure). The first BAD commit
runs the 2x2 energy x materials mode matrix via monkeypatch subclass
wrappers in child processes. Results JSON:
    {table:[{commit,class,dual1000,dual100,masks}], matrix:{...}|null,
     denominators_explained:{...}}
The worktree is removed at the end unless --keep-wt.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPLAY_N = 512
REPLAY_METHOD = "sobol"
REPLAY_SEED = 7
MODE_GRID = ("legacy", "demand")

CHILD_RUNNER = r'''#!/usr/bin/env python3
"""Scratch replay child (written to /tmp, runs against a given worktree)."""
import hashlib
import json
import sys
from pathlib import Path

wt = Path(sys.argv[1])
cfg_path = Path(sys.argv[2])
force = json.loads(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] else None
sys.path.insert(0, str(wt / "codebase"))
sys.path.insert(0, str(wt / "codebase" / "modules"))
try:
    raw = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg = dict(raw.get("config", raw) if isinstance(raw, dict) else raw)
    from modules.simulators.popula_dyn.ext import scenarios
    if force:
        e_mode = force.get("energy")
        m_mode = force.get("materials")
        if e_mode or m_mode:
            block = dict(cfg.get("resources") or {})
            if e_mode:
                block["energy_mode"] = e_mode
            if m_mode:
                block["materials_mode"] = m_mode
            cfg["resources"] = block
            from modules.simulators.popula_dyn.ext import resources
            orig_e = resources.EnergySystem
            orig_m = resources.MaterialSystem

            class _Energy(orig_e):
                def __init__(self, *a, **kw):
                    super().__init__(*a, **kw)
                    if e_mode:
                        self.mode = e_mode

            class _Materials(orig_m):
                def __init__(self, *a, **kw):
                    super().__init__(*a, **kw)
                    if m_mode:
                        self.mode = m_mode

            resources.EnergySystem = _Energy
            resources.MaterialSystem = _Materials
    res = scenarios.run_sweep(dict(cfg), n=512, method="sobol", seed=7)
    masks = {}
    counts = {}
    for key in ("dual_pass_1000x", "dual_pass_100x",
                "reach_1000x", "reach_100x"):
        if key in res:
            vals = res[key]
            mask = bytes(1 if bool(v) else 0 for v in vals)
            counts[key] = int(sum(bool(v) for v in vals))
            masks[key] = hashlib.sha256(mask).hexdigest()[:16]
    if "final_multiple" in res:
        fm = [round(float(v), 10) for v in res["final_multiple"]]
        masks["final_multiple"] = hashlib.sha256(
            json.dumps(fm, sort_keys=True).encode()).hexdigest()[:16]
    print(json.dumps({
        "ok": True,
        "dual1000": counts.get("dual_pass_1000x"),
        "dual100": counts.get("dual_pass_100x"),
        "masks": masks,
        "counts": counts,
    }))
except Exception as exc:
    print(json.dumps({"ok": False,
                      "error": f"{type(exc).__name__}: {exc}"}))
'''


def classify(dual1000, error: str | None = None) -> str:
    if error is not None or dual1000 is None:
        return "ERROR"
    return "GOOD" if int(dual1000) >= 1 else "BAD"


def load_archived_config(path: Path) -> dict:
    """Return the inner run config (unwraps archived {config: {...}})."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return raw.get("config", raw) if isinstance(raw, dict) else raw


def matrix_cells() -> list[tuple[str, str]]:
    return [(e, m) for e in MODE_GRID for m in MODE_GRID]


def parse_child_result(commit: str, rc: int, stdout: str,
                       stderr: str = "") -> dict:
    try:
        data = json.loads((stdout or "").strip().splitlines()[-1])
    except Exception:
        data = None
    if rc != 0 or not isinstance(data, dict) or not data.get("ok"):
        err = None
        if isinstance(data, dict) and data.get("error"):
            err = str(data["error"])
        elif rc != 0:
            err = (stderr or stdout or f"child rc={rc}").strip()[:300]
        else:
            err = "child produced no JSON result"
        return {"commit": commit, "class": "ERROR",
                "dual1000": None, "dual100": None, "masks": {},
                "error": err}
    dual1000 = data.get("dual1000")
    dual100 = data.get("dual100")
    return {"commit": commit, "class": classify(dual1000),
            "dual1000": dual1000, "dual100": dual100,
            "masks": data.get("masks") or {}}


def _git(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(cwd or ROOT),
                          capture_output=True, text=True, shell=False)


def _ensure_worktree(wt: Path, first_commit: str) -> dict:
    if wt.exists() and any(wt.iterdir()):
        return {"ok": True, "reused": True}
    if wt.exists():
        try:
            wt.rmdir()
        except OSError:
            pass
    wt.parent.mkdir(parents=True, exist_ok=True)
    cp = _git(["worktree", "add", "--detach", str(wt), first_commit])
    if cp.returncode != 0:
        return {"ok": False, "reused": False,
                "error": (cp.stderr or cp.stdout).strip()[:400]}
    return {"ok": True, "reused": False}


def _write_child(tmpdir: Path) -> Path:
    script = tmpdir / "replay_child.py"
    script.write_text(CHILD_RUNNER, encoding="utf-8")
    return script


def _run_child(script: Path, wt: Path, config: Path,
               force: dict | None = None) -> tuple[int, str, str]:
    argv = [sys.executable, str(script), str(wt), str(config),
            json.dumps(force, sort_keys=True) if force else ""]
    cp = subprocess.run(argv, cwd=str(wt), capture_output=True, text=True,
                        shell=False)
    return cp.returncode, cp.stdout, cp.stderr


def _replay_commit(commit: str, wt: Path, cfg_path: Path,
                   script: Path) -> dict:
    co = _git(["-C", str(wt), "checkout", "--detach", "-q", commit])
    if co.returncode != 0:
        return parse_child_result(
            commit, 1, "", (co.stderr or co.stdout).strip()[:300])
    rc, out, err = _run_child(script, wt, cfg_path)
    return parse_child_result(commit, rc, out, err)


def run_bisection(commits: list[str], config: Path, worktree: Path,
                  out: Path, ablate_at_first_bad: bool = False,
                  keep_wt: bool = False) -> dict:
    config = Path(config)
    if not config.is_absolute() and not config.exists():
        config = ROOT / config
    if not config.is_file():
        raise FileNotFoundError(f"config missing: {config}")
    worktree = Path(worktree)
    wt_state = _ensure_worktree(worktree, commits[0])
    if not wt_state.get("ok"):
        raise RuntimeError(wt_state.get("error") or "worktree create failed")
    tmpbase = Path("/tmp/opencode") if Path("/tmp/opencode").is_dir() else Path("/tmp")
    tmpdir = Path(tempfile.mkdtemp(prefix="bisect_replay_", dir=str(tmpbase)))
    table: list[dict] = []
    matrix = None
    try:
        script = _write_child(tmpdir)
        for commit in commits:
            table.append(_replay_commit(commit, worktree, config, script))
        if ablate_at_first_bad:
            first_bad = next((e for e in table if e["class"] == "BAD"), None)
            if first_bad is not None:
                cells = []
                for e_mode, m_mode in matrix_cells():
                    rc, stdout, stderr = _run_child(
                        script, worktree, config,
                        {"energy": e_mode, "materials": m_mode})
                    entry = parse_child_result(
                        f"{first_bad['commit']}:{e_mode}:{m_mode}",
                        rc, stdout, stderr)
                    cells.append({
                        "energy": e_mode, "materials": m_mode,
                        "class": entry["class"],
                        "dual1000": entry["dual1000"],
                        "dual100": entry["dual100"],
                        "masks": entry["masks"],
                        **({"error": entry["error"]} if "error" in entry else {}),
                    })
                matrix = {"commit": first_bad["commit"], "cells": cells}
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
        if not keep_wt:
            _git(["worktree", "remove", "--force", str(worktree)])
    result = {
        "table": table,
        "matrix": matrix,
        "denominators_explained": {
            "n": REPLAY_N, "sampling": REPLAY_METHOD, "seed": REPLAY_SEED,
            "dual1000": "count of scenarios with final_multiple >= 1000 "
                        "out of n=512 (threshold, not denominator)",
            "dual100": "count of scenarios with final_multiple >= 100 "
                       "out of n=512 (threshold, not denominator)",
            "note": "dual1000 and dual100 counts share one n=512 denominator",
        },
    }
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--commits", required=True,
                    help="comma-separated commit refs in replay order")
    ap.add_argument("--config", required=True, help="archived config JSON")
    ap.add_argument("--worktree", required=True, help="scratch worktree dir")
    ap.add_argument("--out", required=True, help="RESULTS.json path")
    ap.add_argument("--ablate-at-first-bad", action="store_true",
                    help="run the 2x2 energy x materials mode matrix at first BAD")
    ap.add_argument("--keep-wt", action="store_true",
                    help="do not remove the scratch worktree at the end")
    a = ap.parse_args(argv)
    commits = [c.strip() for c in a.commits.split(",") if c.strip()]
    if not commits:
        print(json.dumps({"ok": False, "error": "no commits given"}))
        return 1
    try:
        result = run_bisection(
            commits, Path(a.config), Path(a.worktree), Path(a.out),
            ablate_at_first_bad=a.ablate_at_first_bad, keep_wt=a.keep_wt)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
