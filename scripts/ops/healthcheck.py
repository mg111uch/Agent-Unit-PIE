"""One healthcheck for supervisors and cron (OPS-01).

Exit codes are the contract:
  0 ok · 1 degraded (a flag is set) · 2 unreachable

    python scripts/ops/healthcheck.py --pie http://localhost:8000 --ff http://localhost:5000
    python scripts/ops/healthcheck.py --json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "codebase"))

from paths import DATA_ROOT, describe  # noqa: E402


def _get(url: str, timeout: float = 5.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read().decode() or "{}"), None
    except (urllib.error.URLError, ValueError, OSError) as e:
        return None, f"{type(e).__name__}: {e}"


def _stale_db(path: Path, max_age_hours: float = 26.0) -> dict:
    if not path.exists():
        return {"path": str(path), "exists": False}
    age_h = (time.time() - path.stat().st_mtime) / 3600.0
    return {"path": str(path), "exists": True,
            "age_hours": round(age_h, 1), "stale": age_h > max_age_hours}


def _durability() -> dict:
    """H40: integrity/backup/drill/off-machine/embedding as first-class alerts."""
    if os.environ.get("PIE_HEALTH_SKIP_DURABILITY") == "1":
        return {"skipped": True}
    try:
        from kernel.durability import report as durability_report
        dur = durability_report()
    except Exception as e:  # a broken probe is degraded, not healthy
        return {"error": f"{type(e).__name__}: {e}"}
    try:  # H60: unclassified/uncovered stores are degraded, never silent
        import store_coverage as _sc
        _name, _paths = _sc.latest_manifest(_sc.ROOT / "data" / "backups")
        cov = _sc.check_coverage(_sc.load_registry(), None, _paths, _name)
        dur["store_coverage"] = {k: cov[k] for k in
                                 ("ok", "failures", "gaps", "coverage_pct_authoritative_in_latest_backup")}
    except Exception as e:
        dur["store_coverage"] = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    return dur


def _audit_chain(db_path: str | None = None) -> dict:
    """H77: broken/missing chain links for human-decision stores are red."""
    try:
        from modules.economy import integrity
        rep = integrity.verify(db_path)
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}
    broken = sorted(s for s, v in rep.items()
                    if v.get("migrated") and not v.get("ok"))
    return {"stores": rep, "broken": broken, "ok": not broken}


def check(pie: str, ff: str) -> dict:
    out = {"paths": describe(), "alerts": []}
    pie_body, pie_err = _get(pie.rstrip("/") + "/health")
    out["pie"] = pie_body or {"error": pie_err}
    if pie_err:
        out["alerts"].append("pie_unreachable")

    ff_body, ff_err = _get(ff.rstrip("/") + "/api/health")
    out["fireflow"] = ff_body or {"error": ff_err}
    if ff_err:
        out["alerts"].append("fireflow_unreachable")
    elif not ff_body.get("ok", False):
        out["alerts"].append("fireflow_degraded")
        for name, on in (ff_body.get("alerts") or {}).items():
            if on:
                out["alerts"].append(f"fireflow:{name}")
        outbox = ff_body.get("outbox") or {}
        if outbox.get("dead"):
            out["alerts"].append("fireflow_outbox_dead")

    kernel_db = DATA_ROOT / "kernel.db"
    market_db = DATA_ROOT / "market.db"
    out["kernel_db"] = _stale_db(kernel_db)
    out["market_db"] = _stale_db(market_db)
    for key in ("kernel_db", "market_db"):
        if out[key].get("stale"):
            out["alerts"].append(f"{key}_stale")

    dur = _durability()
    out["durability"] = dur
    if dur.get("error"):
        out["alerts"].append("durability_probe_error")
    for issue in dur.get("issues") or []:
        out["alerts"].append("durability:" + issue.split(" — ")[0][:80])
    cov = dur.get("store_coverage") or {}
    if cov.get("ok") is False:
        out["alerts"].append("store_coverage_failed:" +
                             str((cov.get("failures") or [cov.get("error")])[0])[:80])
    chain = _audit_chain()
    out["audit_chain"] = chain
    if chain.get("error"):
        out["alerts"].append("audit_chain_probe_error")
    for store in chain.get("broken") or []:
        out["alerts"].append(f"audit_chain_broken:{store}")
    out["ok"] = not out["alerts"]
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pie", default="http://localhost:8000")
    ap.add_argument("--ff", default="http://localhost:5000")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    out = check(a.pie, a.ff)
    if a.json:
        print(json.dumps(out, indent=1))
    else:
        print(f"ok={out['ok']} alerts={out['alerts'] or 'none'}")
        print(json.dumps(out["paths"], indent=1))
    if out["alerts"] and all(x.endswith("unreachable") for x in out["alerts"]):
        return 2
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
