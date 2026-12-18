#!/usr/bin/env python3
"""H55 closure probes for the top unverified S1/S2 register closures.

Each probe returns {status: VERIFIED|PARTIAL, evidence: str}. PARTIAL is an
honest result (external FF-side evidence, or a known open gap such as D1/H57);
a probe never upgrades missing evidence to a pass. Probes are read-only:
text/symbol inspection of external FF files, result-JSON reads, and two
cheap behavioural imports (DBT-02/DBT-03). Run via tests/test_h55_closures.py.
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT / "codebase", ROOT / "codebase" / "modules"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

# H66: single resolver; sentinel keeps _ff_text honest ("") when unresolved.
from paths import fireflow as _paths_fireflow  # noqa: E402
FF_DIR = _paths_fireflow() or Path("/nonexistent-fireflow")


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore") if path.exists() else ""


def _ff_text(rel: str) -> str:
    return _text(FF_DIR / "backend" / rel)


def _res(status: str, evidence: str) -> dict:
    return {"status": status, "evidence": evidence}


def int01_cross_process() -> dict:
    p = ROOT / "system_devpt_reports/sim_twn/cross_process_result.json"
    if not p.exists():
        return _res("PARTIAL", "cross_process_result.json absent (H54 artifact missing)")
    data = json.loads(p.read_text(encoding="utf-8"))
    summ = data.get("summary") or {}
    ok = bool(data.get("ok")) and summ.get("passed") == summ.get("checks") == 26
    return _res("VERIFIED" if ok else "PARTIAL",
                f"H54 cross-process loopback {summ.get('passed')}/{summ.get('checks')} ok={data.get('ok')}")


def int02_agent_identity() -> dict:
    pie = _text(ROOT / "codebase/modules/economy/agent_identity.py")
    ff = _ff_text("pie/agent_account.js")
    pie_ok = "actor" in pie and ("scope" in pie.lower() or "least" in pie.lower())
    ff_ok = bool(ff) and "scope" in ff.lower()
    if pie_ok and ff_ok:
        return _res("VERIFIED", "PIE agent_identity actor/scopes + FF pie/agent_account.js scope guards present")
    return _res("PARTIAL", f"PIE agent_identity={'present' if pie_ok else 'weak/absent'}; FF agent_account={'present' if ff_ok else 'absent on this host'}")


def int04_store_ownership() -> dict:
    own = _text(ROOT / "codebase/modules/economy/store_ownership.py")
    led = _text(ROOT / "codebase/modules/economy/ledger.py")
    ok = "system-of-record" in own.lower() or "system of record" in own.lower()
    ok = ok and "economy.db" in led and 'market.db' in led  # ledger documents stock store exclusion
    return _res("VERIFIED" if ok else "PARTIAL",
                "store_ownership declares FireFlow system-of-record; ledger defaults to economy.db" if ok
                else "store_ownership/ledger evidence incomplete")


def int06_provenance() -> dict:
    # H57: stamp() carries all five CONTRACT §5 fields; fiscal_runs has the
    # stamp columns (additive migration); unknowns are loud, never silent.
    prov = _text(ROOT / "codebase/modules/economy/provenance.py")
    stamps = all(s in prov for s in ("fee_policy_version", "app_commit",
                                     "model_version", "data_manifest_version"))
    gap = "fiscal_runs column check skipped (no economy.db)"
    db = ROOT / "data/economy.db"
    if db.exists():
        try:
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            cols = [r[1] for r in con.execute("PRAGMA table_info(fiscal_runs)")]
            con.close()
            gap = ("fiscal_runs lacks stamp columns (pre-H57 schema)"
                   if "model_version" not in cols
                   else "fiscal_runs carries all stamp columns (H57)")
        except sqlite3.Error as e:
            gap = f"fiscal_runs read failed: {e}"
    if stamps and "lacks" not in gap:
        return _res("VERIFIED", f"provenance 5-field stamps + loud unknowns; {gap}")
    return _res("PARTIAL", f"provenance stamps={'present' if stamps else 'incomplete'}; {gap}")


def fin01_money_switch() -> dict:
    t = _ff_text("lib/money.js")
    if not t:
        return _res("PARTIAL", "FF lib/money.js absent on this host (external probe unavailable)")
    need = {"MONEY_MODE": "MONEY_MODE" in t, "kill": "kill" in t.lower(),
            "cap": "cap" in t.lower() or "daily" in t.lower()}
    return _res("VERIFIED" if all(need.values()) else "PARTIAL",
                f"FF money.js symbols {need} (static external probe, not a live run)")


def fin02_escrow_gate() -> dict:
    t = _ff_text("lib/money.js") + _ff_text("routes/contracts.js")
    if not t:
        return _res("PARTIAL", "FF escrow code absent on this host (external probe unavailable)")
    need = {"escrow_mode": "escrow_mode" in t,
            "legal_signoff": "legal_signoff" in t or "legal" in t.lower()}
    return _res("VERIFIED" if all(need.values()) else "PARTIAL",
                f"FF escrow gate symbols {need} (static external probe)")


def fin04_sqlite_durability() -> dict:
    led = _text(ROOT / "codebase/modules/economy/ledger.py")
    kern = _text(ROOT / "codebase/kernel/persistence/db.py")
    parts = {"ledger_WAL": "journal_mode=WAL" in led,
             "ledger_busy_timeout": "busy_timeout" in led.lower(),
             "kernel_busy_timeout": "busy_timeout" in kern.lower(),
             "backup_py": (ROOT / "scripts/ops/backup.py").exists(),
             "h40_tests": (ROOT / "tests/test_h40_durability.py").exists()}
    # Honest: busy_timeout is kernel-side only; economy ledger sets WAL alone.
    status = "VERIFIED" if all(parts.values()) else "PARTIAL"
    return _res(status, f"durability evidence {parts}")


def ops01_ops_story() -> dict:
    ci = ROOT / "system_devpt_reports/sim_twn/ci_local_run.json"
    overall = "absent"
    if ci.exists():
        overall = str(json.loads(ci.read_text(encoding="utf-8")).get("overall"))
    dec = json.loads((ROOT / "system_devpt_reports/sim_twn/decisions.json").read_text(encoding="utf-8"))
    d1 = dec["decisions"]["D1"]["state"]
    have = (ROOT / "scripts/ops/backup.py").exists() and (ROOT / "scripts/ops/healthcheck.py").exists()
    if overall == "pass" and have and d1 == "SATISFIED":
        return _res("VERIFIED", "CI pass + backup/healthcheck; D1 satisfied")
    return _res("PARTIAL", f"CI overall={overall}; backup/healthcheck={'present' if have else 'missing'}; D1={d1} (off-machine still open)")


def rev06_outreach_gate() -> dict:
    t = _ff_text("lib/outreach_policy.js")
    if not t:
        return _res("PARTIAL", "FF outreach_policy.js absent on this host (external probe unavailable)")
    need = {"OUTREACH_MODE": "OUTREACH_MODE" in t,
            "live_gate": ("sign-off" in t or "signoff" in t or "preflight" in t.lower())}
    return _res("PARTIAL", f"FF outreach gate {need}; PARTIAL by design while D2 (sender domain/counsel) is OPEN")


def dbt02_live_paths() -> dict:
    try:
        from modules.argu_god.engine.storage import live_paths
        paths = live_paths()
        blob = json.dumps(paths, default=str)
        ok = "topics" in blob and "mindmaps" in blob
        return _res("VERIFIED" if ok else "PARTIAL", f"live_paths()={blob[:180]}")
    except Exception as e:
        return _res("PARTIAL", f"live_paths import failed: {type(e).__name__}: {e}")


def dbt03_relation_vocab() -> dict:
    try:
        from modules.argu_god.engine.relation_vocab import normalize_relation
        got = normalize_relation("refutes")
        return _res("VERIFIED" if got == "contradicts" else "PARTIAL",
                    f"normalize_relation('refutes')={got!r}")
    except Exception as e:
        return _res("PARTIAL", f"relation_vocab import failed: {type(e).__name__}: {e}")


# --- H61 burn-down probes (15 closures) ---------------------------------------
# Each probe is read-only on the live tree; behavioural ones run on scratch
# inputs (tmp CSV, in-memory calls). Detector helpers are separately testable
# so negative controls can prove a check CAN fail (H61 §4.1).

def _load_mod(rel: str, name: str):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _gem_ok(items) -> bool:
    return bool(items) and any(str(i.get("bid_number", "")) == "B1" for i in items)


def rev02_gem_import(root: Path = ROOT) -> dict:
    import tempfile
    try:
        mod = _load_mod("codebase/modules/economy/sources/gem_csv.py", "h61_gem")
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "gem.csv"
            p.write_text("Bid Number,Title,Buyer,State,Quantity,Estimated Bid Value\n"
                         "B1,Widget,Dept,Delhi,5,1000\n", encoding="utf-8")
            items = mod.parse(str(p)).get("items") or []
        ok = _gem_ok(items)
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"gem_csv.parse on scratch CSV -> {len(items)} item(s), bid_ok={ok}")
    except Exception as e:
        return _res("PARTIAL", f"gem_csv probe failed: {type(e).__name__}: {e}")


def rev03_delivery() -> dict:
    try:
        from modules.economy import delivery
        a = delivery.assign_executors([{"skill": "x", "objective": "t"}],
                                      [{"id": "a1", "capabilities": ["x"]}])
        c = delivery.capacity_plan(100, agents=2)
        cost = delivery.cost_per_verified_record(10, payouts=[100.0])
        ok = (a["tasks"][0].get("executor") == "a1" and c["records"] == 100
              and cost.get("cost_per_verified_record") == 10.0)
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"assign_executors/capacity_plan/cost_per_verified_record behavioural ok={ok}")
    except Exception as e:
        return _res("PARTIAL", f"delivery probe failed: {type(e).__name__}: {e}")


def krn08_episodic_persisted(root: Path = ROOT) -> dict:
    t = _text(root / "codebase/kernel/retrieval/retrieval_engine.py")
    need = {"persisted_fallback": "_persisted_episodic" in t,
            "kernel_list_ro": 'list_objects_ro("episodic")' in t,
            "kernel_load_ro": "load_object_ro" in t}
    return _res("VERIFIED" if all(need.values()) else "PARTIAL",
                f"episodic retrieval reads kernel.db across restart {need}")


def sim01_scale_invariance() -> dict:
    try:
        from modules.simulators.popula_dyn.core.scale import level_drift, scale_invariance
        drift = level_drift([1.774, 1.773, 1.776])
        ok = callable(scale_invariance) and drift.get("warning") is None
        return _res("PARTIAL",
                    f"scale_invariance API + level_drift({drift.get('baselines')}) "
                    f"ratio={drift.get('ratio')} ok={ok}; stored baselines not "
                    f"re-derived (sim rerun out of probe scope)")
    except Exception as e:
        return _res("PARTIAL", f"scale probe failed: {type(e).__name__}: {e}")


def _twn_entry_ok(e: dict) -> bool:
    return all(str(e.get(k, "")).strip() for k in ("source", "url", "license"))


def twn01_twin_coverage(root: Path = ROOT) -> dict:
    counts, bad = {}, []
    for city in ("delhi", "kanpur"):
        p = root / f"data/twins/series/{city}.json"
        try:
            series = json.loads(p.read_text(encoding="utf-8")).get("series") or []
        except (OSError, ValueError):
            series = []
        counts[city] = len(series)
        bad += [city] * sum(1 for e in series if not _twn_entry_ok(e))
    ok = not bad and counts.get("delhi", 0) >= 3 and counts.get("kanpur", 0) >= 3
    return _res("VERIFIED" if ok else "PARTIAL",
                f"twin series cited rows {counts}, uncited={len(bad)}; "
                f"remaining field gaps documented in series manifest (not filled)")


def _bad_graph_instruction(text: str) -> bool:
    excl = ("never", "resolved", "~~", "old readme", "derived", "stale")
    for ln in text.splitlines():
        low = ln.lower()
        if "graph.json" in low and ("add new topics" in low or "create" in low) \
                and not any(x in low for x in excl):
            return True
    return False


def dbt01_graph_instruction(root: Path = ROOT) -> dict:
    readme = _text(root / "system_devpt_reports/debate_argu/README.md")
    usage = _text(root / "system_devpt_reports/kernel/usage.md")
    bad = _bad_graph_instruction(readme)
    warn = "never hand-edit" in readme.lower() and "derived" in usage.lower()
    return _res("VERIFIED" if (not bad and warn) else "PARTIAL",
                f"bad hand-create-graph instruction present={bad}, derived-view warning present={warn}")


def _ff_need(rel: str, need: dict) -> dict:
    t = _ff_text(rel)
    if not t:
        return {k: False for k in need}
    return {k: (v in t or v.lower() in t.lower()) for k, v in need.items()}


def fin03_tax_invoice() -> dict:
    need = _ff_need("lib/tax.js", {"gstin": "GSTIN_RE", "cgst": "cgst",
                                   "tds": "tds", "ca_export": "caExport",
                                   "invoice": "buildInvoice"})
    if not any(need.values()):
        return _res("PARTIAL", "FF lib/tax.js absent on this host")
    return _res("VERIFIED" if all(need.values()) else "PARTIAL",
                f"FF tax invoice symbols {need} (static external probe)")


def fin05_reconciliation() -> dict:
    need = _ff_need("lib/reconciliation.js", {"provider": "provider_statements",
                                              "aging": "aging", "24h": "24"})
    if not any(need.values()):
        return _res("PARTIAL", "FF lib/reconciliation.js absent on this host")
    return _res("VERIFIED" if all(need.values()) else "PARTIAL",
                f"FF reconciliation symbols {need} (static external probe)")


def fin08_state_triggers() -> dict:
    need = _ff_need("lib/ledger.js", {"triggers": "CREATE TRIGGER",
                                      "state_guard": "ledger_status",
                                      "idempotency": "idempotency_key"})
    if not any(need.values()):
        return _res("PARTIAL", "FF lib/ledger.js absent on this host")
    return _res("VERIFIED" if all(need.values()) else "PARTIAL",
                f"FF ledger DB-enforced state/idempotency symbols {need} (static external probe)")


def int03_cli_contract() -> dict:
    pie = _text(ROOT / "codebase/modules/economy/cli_contract.py")
    ff = _ff_text("pie/pipeline_contract.js")
    need = {"pie_unscored": "UNSCORED" in pie, "pie_version": "version" in pie.lower(),
            "ff_contract": bool(ff) and "score" in ff.lower()}
    return _res("VERIFIED" if all(need.values()) else "PARTIAL",
                f"PIE cli_contract + FF pipeline_contract {need}")


def _economic_tool_count(text: str) -> int:
    return sum(1 for ln in text.splitlines() if ln.startswith("def economic_"))


def int05_economic_tools(root: Path = ROOT) -> dict:
    t = _text(root / "codebase/agent_core/tools/economic_ops.py")
    n = _economic_tool_count(t)
    return _res("VERIFIED" if n >= 12 else "PARTIAL",
                f"economic_* tool defs in economic_ops.py: {n} (claim: 12)")


def rev04_qc() -> dict:
    try:
        from modules.economy import qc
        pol = qc.policy()
        ok = all(k in pol for k in ("gold_ratio", "sla_accuracy", "duplicate_ratio"))
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"qc.policy() behavioural {sorted(pol)[:6]} ok={ok}")
    except Exception as e:
        return _res("PARTIAL", f"qc probe failed: {type(e).__name__}: {e}")


def rev07_portal(root: Path = ROOT) -> dict:
    pie = _text(root / "codebase/modules/economy/portal.py")
    routes = _text(root / "codebase/agent_core/server/economy_routes.py")
    need = {"magic_link": "/portal/" in pie, "invoice_tx": "portal:" in pie,
            "accept_route": "/api/portal" in routes, "create": "def create" in pie}
    return _res("VERIFIED" if all(need.values()) else "PARTIAL",
                f"magic-link portal proposal->accept->invoice {need}")


def _bad_live_copy(text: str) -> bool:
    import re
    if re.search(r"shutil\.copy\w*\([^)\n]*\.db\b", text):
        return True
    return bool(re.search(r"""["'][^"']*-(wal|shm)["']""", text)
                and any(w in text.lower() for w in ("unlink", "remove", "delete")))


def dur01_no_live_copy(root: Path = ROOT) -> dict:
    try:
        mod = _load_mod("scripts/ops/check_db_copy.py", "h61_dbcopy")
        findings = mod.findings()
        bak = _text(root / "scripts/ops/backup.py")
        ok = not findings and ".backup(" in bak
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"check_db_copy findings={len(findings)}, online backup API used={'.backup(' in bak}")
    except Exception as e:
        return _res("PARTIAL", f"db-copy probe failed: {type(e).__name__}: {e}")


def str01_freeze_enforced(root: Path = ROOT) -> dict:
    try:
        mod = _load_mod("scripts/ops/freeze_manifest.py", "h61_freeze")
        diff = mod.check()
        ci = _text(root / "scripts/ops/ci_local.py")
        ok = not diff["changed"] and not diff["missing"] and "check_freeze" in ci
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"freeze check changed={diff['changed']} missing={diff['missing']} "
                    f"extra_allowed={len(diff['extra'])} ci_wired={'check_freeze' in ci}")
    except Exception as e:
        return _res("PARTIAL", f"freeze probe failed: {type(e).__name__}: {e}")


PROBES = {
    "INT-01": int01_cross_process, "INT-02": int02_agent_identity,
    "INT-04": int04_store_ownership, "INT-06": int06_provenance,
    "FIN-01": fin01_money_switch, "FIN-02": fin02_escrow_gate,
    "FIN-04": fin04_sqlite_durability, "OPS-01": ops01_ops_story,
    "REV-06": rev06_outreach_gate, "DBT-02": dbt02_live_paths,
    "DBT-03": dbt03_relation_vocab,
    "REV-02": rev02_gem_import, "REV-03": rev03_delivery,
    "KRN-08": krn08_episodic_persisted, "SIM-01": sim01_scale_invariance,
    "TWN-01": twn01_twin_coverage, "DBT-01": dbt01_graph_instruction,
    "FIN-03": fin03_tax_invoice, "FIN-05": fin05_reconciliation,
    "FIN-08": fin08_state_triggers, "INT-03": int03_cli_contract,
    "INT-05": int05_economic_tools, "REV-04": rev04_qc,
    "REV-07": rev07_portal, "DUR-01": dur01_no_live_copy,
    "STR-01": str01_freeze_enforced,
}

# H71: 17 S2 closures that were DONE without a named check (Amendment C
# burn-down II). Kept in a sibling module to respect the 500-line cap;
# a merge failure here must be loud, not a silent partial PROBES.
try:
    from closure_checks_h71 import PROBES_H71
    PROBES.update(PROBES_H71)
except Exception as _h71_exc:  # pragma: no cover - import guard
    raise RuntimeError(f"H71 closure probes failed to load: {_h71_exc}") from _h71_exc


def run_all() -> dict:
    return {item: fn() for item, fn in PROBES.items()}


if __name__ == "__main__":
    print(json.dumps(run_all(), indent=1))
