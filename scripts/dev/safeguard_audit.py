"""H71 safeguard inventory + non-vacuity audit (SD-043).

Every safeguard row declares what it examines (evidence_metric in the
verdict detail) and a minimum count; 0-examined or missing-target is
RED, exercised-but-unavailable is AMBER with a reason. This is the
table behind the State Brief `safeguards` section: before H71 these
guards could each pass while examining nothing (empty tree, stale CI
record, drill leg red hidden by an aggregate ok).

    conda run -n myenv python scripts/dev/safeguard_audit.py [--json]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
sys.path.insert(0, str(ROOT / "codebase"))

import nonvacuity as nv  # noqa: E402


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _row(name, examined, minimum, fn):
    try:
        return fn(name, examined, minimum)
    except Exception as e:  # audit itself must never crash the brief
        return nv.verdict(name, 0, minimum, target_ok=False,
                          detail=f"probe error {type(e).__name__}: {e}")


def _secret_scan(name, _e, minimum):
    ss = _load("h71_secret_scan", "scripts/ops/secret_scan.py")
    n = len(list(ss._files(ROOT)))
    return nv.verdict(name, n, minimum, detail="files scanned (skips applied)")


def _db_copy_guard(name, _e, minimum):
    dc = _load("h71_dbcopy", "scripts/ops/check_db_copy.py")
    n = dc.scanned_count()
    bad = len(dc.findings())
    return nv.verdict(name, n, minimum, target_ok=bad == 0,
                      detail=f"findings={bad}")


def _freeze_guard(name, _e, minimum):
    fm = _load("h71_freeze", "scripts/ops/freeze_manifest.py")
    diff = fm.check()
    n = len(list(fm.iter_frozen_files()))
    ok = not diff["changed"] and not diff["missing"]
    # IMP-D15: `extra` = new allowed-extension files (freeze_manifest --check
    # prints them as notes, rc0) — render them as such, never as violations;
    # only changed/missing fail. (The D_002 false alarm came from a bare
    # "extra: [digital_twins/module.json]" listing read as a freeze breach.)
    return nv.verdict(name, n, minimum, target_ok=ok,
                      detail=f"changed={diff['changed']} missing={diff['missing']} "
                             f"allowed_extensions={diff['extra']} "
                             f"(new files, not violations; "
                             f"0 frozen is a legitimate registered state)")


def _doc_parity(name, _e, minimum):
    dp = _load("h71_docparity", "scripts/dev/doc_parity_gate.py")
    data = dp.collect()
    return nv.verdict(name, data["cards"], minimum,
                      target_ok=data["fail"] == 0,
                      detail=f"pass={data['pass']} verify={data['verify']} "
                             f"fail={data['fail']} anchors={data['anchors']}")


def _store_coverage(name, _e, minimum):
    sc = _load("h71_storecov", "scripts/ops/store_coverage.py")
    mname, paths = sc.latest_manifest(ROOT / "data/backups")
    cov = sc.check_coverage(sc.load_registry(), None, paths, mname)
    return nv.verdict(name, len(paths or []), minimum,
                      target_ok=bool(cov.get("ok")),
                      detail=f"manifest={mname} failures={cov.get('failures')} "
                             f"gaps={cov.get('gaps')}")


def _containment(name, _e, minimum):
    proc = subprocess.run(
        [sys.executable, "scripts/ops/commit_guard.py", "--tracked",
         "--baseline", "scripts/ops/commit_guard_baseline.json"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=120)
    m = re.search(r"(\d+) checked", (proc.stdout or "") + (proc.stderr or ""))
    n = int(m.group(1)) if m else 0
    return nv.verdict(name, n, minimum, target_ok=proc.returncode == 0,
                      detail=f"rc={proc.returncode}")


def _import_contracts(name, _e, minimum):
    import rules_registry as rr
    text = (ROOT / ".importlinter").read_text(encoding="utf-8", errors="ignore")
    sections = len(re.findall(r"^\[importlinter(?::contract|\])", text, re.M))
    rc, _tail = rr.run_import_contracts(ROOT)
    return nv.verdict(name, sections, minimum, target_ok=rc == 0,
                      detail=f"contract sections={sections} rc={rc}")


def _closure_runner(name, _e, minimum):
    import closure_checks as cc
    out = cc.run_all()
    failed = [k for k, v in out.items() if v.get("status") == "FAILED"]
    return nv.verdict(name, len(out), minimum, target_ok=not failed,
                      detail=f"failed={failed}")


def _rules_meta_guard(name, _e, minimum):
    import rules_registry as rr
    data = rr.load_registry()
    problems = rr.meta_guard(data, run_collect=False)
    return nv.verdict(name, len(data.get("rules") or []), minimum,
                      target_ok=not problems,
                      detail=f"meta-guard problems={problems[:3]}")


def _capability_graph(name, _e, minimum):
    proc = subprocess.run([sys.executable, "scripts/kernel/capability_graph.py",
                           "--check"], cwd=str(ROOT), capture_output=True,
                          text=True, timeout=120)
    n = 0
    try:
        n = int(json.loads(proc.stdout).get("capabilities", 0))
    except (ValueError, AttributeError):
        pass
    return nv.verdict(name, n, minimum, target_ok=proc.returncode == 0,
                      detail=f"rc={proc.returncode}")


def _backup_verification(name, _e, minimum):
    sc = _load("h71_storecov2", "scripts/ops/store_coverage.py")
    mname, paths = sc.latest_manifest(ROOT / "data/backups")
    return nv.verdict(name, len(paths or []), minimum,
                      target_ok=bool(mname),
                      detail=f"latest manifest={mname}")


def _drill_ledger_leg(name, _e, minimum):
    drills = sorted((ROOT / "data/backups").glob("*-drill.json"))
    if not drills:
        return nv.verdict(name, 0, minimum,
                          skip_reason="no restore-drill result recorded")
    latest = json.loads(drills[-1].read_text())
    status = (latest.get("ledger_audit") or {}).get("status")
    return nv.verdict(name, 1, minimum, target_ok=status == "ok",
                      detail=f"latest drill {drills[-1].name} "
                             f"ledger_audit.status={status} ok={latest.get('ok')}")


def _per_set_freshness(name, _e, minimum):
    from kernel.durability import backup_status
    st = backup_status()
    sets = st.get("sets") or {}
    stale = [k for k, v in sets.items() if (v or {}).get("stale")]
    ages = {k: (v or {}).get("age_hours") for k, v in sets.items()}
    return nv.verdict(name, len(sets), minimum, target_ok=not stale,
                      detail=f"stale={stale} ages_h={ages}")


def _kernel_doctor(name, _e, minimum):
    proc = subprocess.run([sys.executable, "scripts/kernel/topic_ops.py",
                           "doctor"], cwd=str(ROOT), capture_output=True,
                          text=True, timeout=120)
    out = (proc.stdout or "") + (proc.stderr or "")
    ok = "db integrity : ok" in out
    return nv.verdict(name, 1 if ok else 0, minimum, target_ok=ok,
                      detail="topic_ops doctor integrity line")


def _ci_record(name, _e, minimum, filename="ci_local_run.json"):
    rec = json.loads((ROOT / "system_devpt_reports/sim_twn" / filename).read_text())
    steps = rec.get("steps") or []
    return nv.verdict(name, len(steps), minimum,
                      target_ok=rec.get("overall") == "pass",
                      detail=f"tier={rec.get('tier')} at={rec.get('generated_at')} "
                             f"failed={rec.get('failed')}")


def _tool_usage_row(name, _e, minimum):
    # H74 #6: Brief-visible dormancy one-liner + freshness of the generated
    # tool_usage_stats.md (fingerprint vs live stats). RED only when the
    # report is stale at brief time; counts always shown in detail.
    td = _load("h74_dormancy", "scripts/dev/tool_dormancy.py")
    out_md = ROOT / "system_devpt_reports/agent_core/tool_usage_stats.md"
    text = out_md.read_text() if out_md.is_file() else ""
    con = sqlite3.connect(f"file:{ROOT}/data/kernel.db?mode=ro", uri=True)
    stats = {}
    for tname, cnt, errs, out_c in con.execute(
            "SELECT tool_name, call_count, error_count, output_chars FROM tool_stats"):
        stats[tname] = dict(calls=cnt, out=out_c, errs=errs)
    con.close()
    live_fp = td._fingerprint(stats)
    file_fp = td.re_fp(text)
    m = re.search(r"Registered tools: (\d+).*?Never called: (\d+) · called: (\d+)",
                  text, re.S)
    registered = int(m.group(1)) if m else 0
    never_n = int(m.group(2)) if m else -1
    called_n = int(m.group(3)) if m else -1
    return nv.verdict(
        name, registered, minimum, target_ok=(file_fp == live_fp),
        detail=f"called={called_n} never={never_n} fp_match={file_fp == live_fp} "
               f"(regen: scripts/dev/tool_dormancy.py)")


def _preflight_rows():
    rows = []
    report = ROOT / "generated_reports/scratch_preflight.json"
    if report.is_file():
        data = json.loads(report.read_text())
        rows.append(nv.verdict(
            "scratch_preflight_report", len(data.get("checks") or {}), 1,
            target_ok=bool(data.get("live_unchanged")),
            detail=f"ok={data.get('ok')} failures={data.get('failures')} "
                   f"(scratch-labelled; never flips the live item)"))
    else:
        rows.append(nv.verdict("scratch_preflight_report", 0, 1,
                               skip_reason="no scratch_preflight.json recorded"))
    live_ok, reason = False, "no live snapshot"
    try:
        from paths import fireflow_db
        db = fireflow_db()
        if db is not None:
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            row = con.execute(
                "SELECT last_preflight_at FROM outreach_policy WHERE id=1").fetchone()
            con.close()
            if row and row[0]:
                live_ok, reason = True, f"live snapshot at {row[0]}"
    except Exception as e:
        reason = f"live preflight probe error {type(e).__name__}"
    if live_ok:
        rows.append(nv.verdict("live_preflight_probe", 1, 1, detail=reason))
    else:
        rows.append(nv.verdict("live_preflight_probe", 0, 1, skip_reason=reason))
    return rows


INVENTORY = [
    ("secret_scan_files", 100, _secret_scan),
    ("db_copy_guard_files", 100, _db_copy_guard),
    ("freeze_guard_entries", 0, _freeze_guard),
    ("doc_parity_cards", 1, _doc_parity),
    ("store_coverage_stores", 1, _store_coverage),
    ("containment_guard_files", 100, _containment),
    ("import_contracts", 1, _import_contracts),
    ("closure_runner_probes", 1, _closure_runner),
    ("rules_meta_guard_rules", 1, _rules_meta_guard),
    ("capability_graph_parity", 1, _capability_graph),
    ("backup_verification_stores", 1, _backup_verification),
    ("restore_drill_ledger_leg", 1, _drill_ledger_leg),
    ("per_set_freshness_sets", 1, _per_set_freshness),
    ("kernel_doctor_integrity", 1, _kernel_doctor),
    ("tool_usage_stats_freshness", 1, _tool_usage_row),
]


def run_all() -> dict:
    rows = [_row(name, 0, minimum, fn) for name, minimum, fn in INVENTORY]
    rows.append(_row("ci_last_delta_record", 0, 1,
                     lambda n, _e, mn: _ci_record(n, _e, mn, "ci_local_run.delta.json")))
    rows.append(_row("ci_last_full_record", 0, 1,
                     lambda n, _e, mn: _ci_record(n, _e, mn)))
    try:
        rows.extend(_preflight_rows())
    except Exception as e:  # never crash the audit on one probe
        rows.append(nv.verdict("preflight_probes", 0, 1, target_ok=False,
                               detail=f"probe error {type(e).__name__}: {e}"))
    return {"rows": rows, "summary": nv.summarize(rows)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    out = run_all()
    if a.json:
        print(json.dumps(out, indent=1))
    else:
        for r in out["rows"]:
            print(f"{r['status']:5} {r['safeguard']:28} evidence={r['evidence']:>5} "
                  f"min={r['minimum']} {r['detail'] or r.get('skip_reason') or ''}")
        print(json.dumps(out["summary"], indent=1))
    return 1 if out["summary"]["RED"] else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
