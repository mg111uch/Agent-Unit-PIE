"""Read-only viewer API: economy + digital twin + simulation artifacts.

The frontend never recomputes welfare or claims; it renders what the runners
already wrote. Every loader is defensive: a missing file is reported as
`{"ok": false, "error": "unavailable"}` and never replaced with a guess.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from agent_core.server import app

try:  # server adds `codebase/` to sys.path; keep the route importable either way
    from modules.common import run_store
except Exception:  # pragma: no cover - only when the server runs outside PIE
    run_store = None

WS = Path(__file__).resolve().parents[3]
CALIB = WS / "data" / "twins" / "calibration" / "urban_fit.json"
TOPIC = "popu_sim"
KERNEL_DB = WS / "data" / "kernel.db"

SIM_MODELS = ("aggregate_bottleneck", "futuristic_adoption_sweep",
              "transformation")
MAX_SAMPLE = 500
_RUN_CACHE: dict = {}


def _load_json(path: Path):
    if not path.exists():
        return {"ok": False, "error": f"missing {path.name}"}
    try:
        return {"ok": True, "data": json.loads(path.read_text())}
    except (OSError, ValueError) as e:
        return {"ok": False, "error": str(e)[:120]}


def _run_dir(run_id: str) -> Path:
    return run_store.runs_home() / run_id


def _scenario_sample(rows: list) -> tuple[list, list]:
    """Downsample scenario records and keep only chart-friendly fields."""
    if not rows:
        return [], []
    step = max(1, len(rows) // MAX_SAMPLE)
    sample = []
    keys: set = set()
    for row in rows[::step][:MAX_SAMPLE]:
        params = {k: v for k, v in (row.get("params") or {}).items()
                  if isinstance(v, (int, float))}
        keys.update(params)
        sample.append({
            "final_multiple": row.get("final_multiple"),
            "final_population": row.get("final_population"),
            "sustainable": bool(row.get("sustainable")),
            "dual_pass_100x": bool(row.get("dual_pass_100x")),
            "params": params,
        })
    return sample, sorted(keys)


def _load_run(run_id: str):
    """Cached run payload: config, metadata, summary and a small sample."""
    if run_store is None or run_id not in run_store.list_runs():
        return None
    folder = _run_dir(run_id)
    outputs_path = folder / "outputs.json"
    if not outputs_path.is_file():
        return None
    mtime = outputs_path.stat().st_mtime_ns
    cached = _RUN_CACHE.get(run_id)
    if cached and cached["mtime"] == mtime:
        return cached
    try:
        run = run_store.load_run(run_id)
        outputs = run_store.load_outputs(run_id) or {}
    except (OSError, ValueError, FileNotFoundError):
        return None
    summary = outputs.get("summary") or {}
    scenarios = outputs.get("scenarios")
    sample, sample_fields = ([], [])
    if isinstance(scenarios, list):
        sample, sample_fields = _scenario_sample(scenarios)
    payload = {
        "mtime": mtime,
        "id": run_id,
        "config": run.config,
        "meta": run.metadata,
        "summary": summary,
        "sample": sample,
        "sample_fields": sample_fields,
        "runtime_seconds": outputs.get("runtime_seconds"),
    }
    _RUN_CACHE[run_id] = payload
    return payload


def _claim(model: str) -> str:
    return ("MECHANISTIC_SCENARIO" if model in
            ("futuristic_adoption_sweep", "transformation") else "HYPOTHESIS")


def _title(run: dict) -> tuple[str, str]:
    cfg, summary = run["config"], run["summary"]
    model = cfg.get("model")
    if model == "transformation":
        city = summary.get("city") or cfg.get("city") or "model"
        policy = summary.get("policy")
        name = policy.get("name") if isinstance(policy, dict) else policy
        return (f"{str(city).title()} transformation",
                f"{name or 'balanced'} policy · "
                f"{len(summary.get('rows') or [])} checkpoints")
    if model == "futuristic_adoption_sweep":
        points = summary.get("points") or cfg.get("points") or 0
        return "Adoption sweep", f"{points} points · futuristic pack"
    n = summary.get("n") or cfg.get("scenarios") or 0
    return "Bottleneck sweep", f"{n} scenarios · {cfg.get('method', 'sobol')}"


def _stats(run: dict) -> dict:
    model, s = run["config"].get("model"), run["summary"]
    if model == "transformation":
        return {"multiple": s.get("final_multiple"),
                "adoption": s.get("final_adoption"),
                "sustainable": s.get("sustainable"),
                "population": s.get("final_population")}
    if model == "futuristic_adoption_sweep":
        multiples = [v for v in (s.get("final_multiple") or [])
                     if isinstance(v, (int, float))]
        sust = s.get("sustainable") or []
        return {"multiple": max(multiples) if multiples else None,
                "adoption": len(s.get("adoption") or []),
                "transitions": len(s.get("transitions") or []),
                "sustainable": (sum(bool(v) for v in sust) / len(sust)
                                if sust else None)}
    return {"scenarios": s.get("n"),
            "sustainable": s.get("share_sustainable"),
            "dual_100x": s.get("share_dual_pass_100x"),
            "reach_1000x": s.get("share_reach_1000x")}


@app.get("/api/twin/calibration")
def twin_calibration():
    """Latest urban fit report (anchors, gaps, per-scale stability rows)."""
    out = _load_json(CALIB)
    if not out["ok"]:
        return out
    payload = out["data"]
    return {"ok": True, "reports": payload.get("reports") or {},
            "stability": payload.get("stability") or {}}


def _findings() -> list:
    """Latest active finding per (city, lever), superseded rows excluded.

    Older runs of the same lever stay in the topic graph; showing them all
    would present withdrawn claims next to current ones, so the viewer keeps
    the newest `updated_at` row per city/lever only.
    """
    if not KERNEL_DB.exists():
        return []
    latest: dict = {}
    with sqlite3.connect(f"file:{KERNEL_DB}?mode=ro", uri=True) as conn:
        cur = conn.execute(
            "select title, metadata_json, updated_at from semantic_nodes "
            "where topic_id = ? and title like 'urban %'", (TOPIC,))
        for title, meta, updated in cur.fetchall():
            md = json.loads(meta or "{}")
            if md.get("status") == "superseded":
                continue
            if (md.get("validity") or {}).get("status") not in (None, "ACTIVE"):
                continue
            obs = md.get("observation") or {}
            city = (obs.get("scenario") or {}).get("city")
            mech = (obs.get("scenario") or {}).get("mechanism")
            if not city or not mech:
                continue
            key = (city, mech)
            if key in latest and latest[key]["updated_at"] >= updated:
                continue
            latest[key] = {
                "name": title,
                "claim_strength": md.get("claim_strength", "HYPOTHESIS"),
                "metric": obs.get("metric"),
                "outcome": obs.get("outcome"),
                "direction": obs.get("direction"),
                "delta": obs.get("delta"),
                "population": obs.get("population"),
                "city": city,
                "mechanism": mech,
                "by_scale": obs.get("by_scale") or [],
                "falsification": (obs.get("falsification") or {}).get("passed"),
                "updated_at": updated,
            }
    rows = sorted(latest.values(), key=lambda r: (r["city"], r["mechanism"]))
    for row in rows:
        row.pop("updated_at", None)
    return rows


@app.get("/api/twin/findings")
def twin_findings():
    """Urban simulation findings, newest claim strength per name."""
    return {"ok": True, "items": _findings()}


@app.get("/api/twin/runs")
def twin_runs(limit: int = 40):
    """Simulation runs written through `modules.common.run_store`."""
    if run_store is None:
        return {"ok": False, "error": "run_store unavailable", "items": []}
    items = []
    for run_id in run_store.list_runs(limit=max(1, int(limit))):
        payload = _load_run(run_id)
        if not payload:
            continue
        model = payload["config"].get("model")
        if model not in SIM_MODELS:
            continue
        title, subtitle = _title(payload)
        meta = payload.get("meta") or {}
        items.append({
            "id": run_id,
            "model": model,
            "handout": payload["config"].get("handout"),
            "title": title,
            "subtitle": subtitle,
            "created": meta.get("finished_at") or meta.get("started_at"),
            "claim": _claim(model),
            "runtime_seconds": payload.get("runtime_seconds"),
            "stats": _stats(payload),
        })
    return {"ok": True, "items": items}


@app.get("/api/twin/runs/{run_id}")
def twin_run(run_id: str):
    """One run: summary plus a bounded scenario sample for charts."""
    payload = _load_run(run_id)
    if not payload:
        return {"ok": False, "error": "unknown or unfinished run"}
    return {
        "ok": True,
        "run": {
            "id": payload["id"],
            "config": payload["config"],
            "meta": payload["meta"],
            "summary": payload["summary"],
            "sample": payload["sample"],
            "sample_fields": payload["sample_fields"],
            "runtime_seconds": payload["runtime_seconds"],
            "claim": _claim(payload["config"].get("model")),
        },
    }
