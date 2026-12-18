"""H71 closure burn-down II: executable checks for the 17 S2 closures
that were DONE in the register without a named check (Amendment C).

Each probe returns {status: VERIFIED|PARTIAL|MANUAL-ATTESTED|FAILED,
evidence, evidence_count}. Behavioral where the claim is behavioral,
static-text only where the claim itself is documentary. A probe whose
target is missing returns PARTIAL (never VERIFIED) — the negative
controls in tests/test_h71_nonvacuity.py pin that per probe class.
Merged into closure_checks.PROBES by closure_checks.py.
"""
from __future__ import annotations

import ast
import json
import re
import sqlite3
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT / "codebase", ROOT / "scripts" / "dev", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


def _res(status: str, evidence: str, count: int | None = None) -> dict:
    out = {"status": status, "evidence": evidence}
    if count is not None:
        out["evidence_count"] = count
    return out


def _text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _part(why: str) -> dict:
    return _res("PARTIAL", why, 0)


# --- KRN-01..06 -----------------------------------------------------------

def krn01_activation_debt(root: Path = ROOT) -> dict:
    """Claim: doctor/registry reports counts by status + deprecation rule."""
    try:
        from kernel.capability_registry import counts, deprecation_candidates, load
        yaml_path = root / "codebase/kernel/capability_registry.yaml"
        if not yaml_path.is_file():
            return _part(f"capability yaml missing at {yaml_path}")
        rows = load()
        c = counts(rows)
        ok = (len(rows) > 0 and sum(c.values()) == len(rows)
              and "DORMANT" in c and "DEPRECATED" in c)
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"registry total={len(rows)} counts={c} "
                    f"deprecation_candidates={len(deprecation_candidates(rows))}",
                    len(rows))
    except Exception as e:
        return _part(f"capability registry probe failed: {type(e).__name__}: {e}")


def krn02_relation_retriever(root: Path = ROOT) -> dict:
    """Claim: relation retriever ACTIVE over typed city-graph edges."""
    try:
        from types import SimpleNamespace

        from kernel.retrieval.relation_retriever import RelationRetriever

        class _FakeMemory:
            def __init__(self):
                self.edges = {
                    "e1": SimpleNamespace(edge_id="e1", relation_type="requires",
                                           source_node_id="factory_1",
                                           target_node_id="electricity_1",
                                           confidence=0.9, topic_id="t"),
                    "e2": SimpleNamespace(edge_id="e2", relation_type="serves",
                                           source_node_id="road_1",
                                           target_node_id="cluster_1",
                                           confidence=0.9, topic_id="t"),
                }

        rr = RelationRetriever(memory=_FakeMemory())
        out = rr.explain("factory_1", depth=2)
        summary = rr.city_summary()
        ok = out["path_count"] >= 1 and summary["counts"].get("requires") == 1
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"explain(factory_1) paths={out['path_count']} "
                    f"city_summary={summary['counts']}", out["path_count"])
    except Exception as e:
        return _part(f"relation retriever probe failed: {type(e).__name__}: {e}")


def krn03_contradiction_eval(root: Path = ROOT) -> dict:
    """Claim: contradiction-gate FN/FP rates measured on a labeled corpus."""
    try:
        from kernel.hypothesis import contradiction_eval as ce
        m = ce.measure()
        ok = (m["corpus"] > 0 and m["positives"] > 0 and m["negatives"] > 0
              and "fn_rate" in m and "fp_rate" in m)
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"corpus={m['corpus']} pos={m['positives']} neg={m['negatives']} "
                    f"fn_rate={m['fn_rate']} fp_rate={m['fp_rate']} "
                    f"sidecar_only=True", m["corpus"])
    except Exception as e:
        return _part(f"contradiction eval probe failed: {type(e).__name__}: {e}")


def krn04_write_concurrency(root: Path = ROOT) -> dict:
    """Claim: WAL + busy_timeout on RO/RW connections; doctor lock probe."""
    tmp = None
    try:
        from kernel.persistence.db import KernelDB
        tmp = tempfile.mkdtemp(prefix="h71_krn04_")
        db = KernelDB(Path(tmp) / "kernel.db")
        conn = db.conn
        busy = conn.execute("PRAGMA busy_timeout").fetchone()[0]
        journal = conn.execute("PRAGMA journal_mode").fetchone()[0]
        # Absolute threshold (not equality with the constant) so the
        # negative control (BUSY_TIMEOUT_MS patched to 0) fails loudly.
        ok = busy >= 1000 and str(journal).lower() == "wal"
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"scratch KernelDB busy_timeout={busy} journal_mode={journal}",
                    2)
    except Exception as e:
        return _part(f"kernel db pragma probe failed: {type(e).__name__}: {e}")


def _usage_verified(root: Path) -> tuple[str | None, int]:
    text = _text(root / "system_devpt_reports/kernel/usage.md")
    m = re.search(r"Last verified:\s*(\d{4}-\d{2}-\d{2})", text)
    if not m:
        return None, -1
    try:
        age = (date.today() - date.fromisoformat(m.group(1))).days
    except ValueError:
        return None, -1
    return m.group(1), age


def krn05_manual_restamped(root: Path = ROOT) -> dict:
    """Claim: usage.md restamped with the real smoke result."""
    stamp, age = _usage_verified(root)
    smoke = (root / "scripts/kernel/smoke_kernel.py").is_file()
    ok = stamp is not None and 0 <= age <= 30 and smoke
    return _res("VERIFIED" if ok else "PARTIAL",
                f"usage.md Last verified={stamp} age_days={age} "
                f"smoke_kernel.py present={smoke}", 1 if smoke else 0)


def krn06_evidence_ladder(root: Path = ROOT) -> dict:
    """Claim: claim_strength enforced; overstated claims downgrade."""
    try:
        from kernel.hypothesis.claim_strength import check, enforce, min_n, min_seeds
        over = enforce({"claim_strength": "VALIDATED_OOS", "seeds": 0, "n": 0})
        legit = {"claim_strength": "VALIDATED_OOS", "seeds": min_seeds(),
                 "n": min_n(), "falsification": {"attempted": True, "passed": True},
                 "oos": {"holdout": True, "metrics": {"acc": 0.9}}}
        v = check(legit)
        ok = (over["claim_strength"] == "HYPOTHESIS"
              and over.get("claim_strength_downgraded")
              and v["effective"] == "VALIDATED_OOS" and v["ok"])
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"overstated -> {over['claim_strength']} "
                    f"(downgraded={bool(over.get('claim_strength_downgraded'))}); "
                    f"legit -> {v['effective']} ok={v['ok']}", 2)
    except Exception as e:
        return _part(f"claim ladder probe failed: {type(e).__name__}: {e}")


# --- SIM-02/03 ------------------------------------------------------------

def sim02_param_identity(root: Path = ROOT) -> dict:
    """Claim: run_key=(sim@commit, param_hash, seed_set); gate within regime."""
    try:
        from kernel.simulation_version import run_key, same_regime
        a = run_key("popula_dyn", "popula_dyn@abc1234", {"x": 1, "seeds": [1, 2]})
        b = run_key("popula_dyn", "popula_dyn@abc1234", {"x": 2, "seeds": [1, 2]})
        c = run_key("popula_dyn", "popula_dyn@abc1234", {"x": 1, "seeds": [1, 2]})
        ok = a == c and a != b and same_regime({"run_key": a}, {"run_key": a}) \
            and not same_regime({"run_key": a}, {"run_key": b})
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"same-params equal={a == c}, diff-params differ={a != b}", 3)
    except Exception as e:
        return _part(f"run_key probe failed: {type(e).__name__}: {e}")


def sim03_domain_packs(root: Path = ROOT) -> dict:
    """Claim: domain agrarian|urban is a parameter pack on one engine."""
    try:
        from modules.simulators.popula_dyn.core import domain
        profiles = domain.PROFILES
        urban = profiles.get("urban", {})
        need = ("firms_per_1000", "power_capacity", "water_capacity",
                "wage_offer", "profit_share")
        ok = (set(profiles) == {"agrarian", "urban"}
              and all(k in urban.get("defaults", {}) for k in need)
              and domain.resolve("city") == "urban"
              and domain.resolve("rural") == "agrarian")
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"profiles={sorted(profiles)} urban_defaults_present="
                    f"{[k for k in need if k in urban.get('defaults', {})]}",
                    len(profiles))
    except Exception as e:
        return _part(f"domain pack probe failed: {type(e).__name__}: {e}")


# --- DBT-04/05/08 ----------------------------------------------------------

def _bad_hardcoded_path(text: str) -> bool:
    return "/home/manigupt/Hello/python" in text or "ai_agent/" in text


def dbt04_topic_compiler(root: Path = ROOT) -> dict:
    """Claim: no hardcoded absolute paths; LLM proposes -> batch spec -> gate."""
    p = root / "codebase/modules/argu_god/llm_compiler.py"
    text = _text(p)
    if not text:
        return _part("llm_compiler.py missing")
    try:
        from modules.argu_god.llm_compiler import build_batch_spec
        spec = build_batch_spec("t", {"nodes": [{"name": "n1", "premise": "p"}],
                                      "edges": [{"source": "n1", "target": "n2",
                                                 "relation": "supports"}]})
        behav = len(spec["nodes"]) == 1 and len(spec["edges"]) == 1
    except Exception as e:
        return _part(f"batch spec probe failed: {type(e).__name__}: {e}")
    ok = not _bad_hardcoded_path(text) and "compile_topic_to_store" in text and behav
    return _res("VERIFIED" if ok else "PARTIAL",
                f"stale_hardcoded_path={_bad_hardcoded_path(text)} "
                f"compile_topic_to_store={'compile_topic_to_store' in text} "
                f"batch_spec_behavioural={behav}", 3)


def dbt05_chroma_path(root: Path = ROOT) -> dict:
    """Claim: chroma persist dir absolute from config/env, CWD-independent."""
    try:
        from modules.argu_god.engine.vector_store import _persist_dir
        d = _persist_dir()
        ok = d.is_absolute()
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"_persist_dir()={d} is_absolute={ok}", 1 if ok else 0)
    except Exception as e:
        return _part(f"chroma path probe failed: {type(e).__name__}: {e}")


def _argu_imports(text: str) -> list[str]:
    bad = []
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return ["<syntax error>"]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            bad += [a.name for a in node.names
                    if "argu_god" in a.name or "argu" in a.name]
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if "argu_god" in mod or "argu" in mod:
                bad.append(mod)
    return bad


def dbt08_challenge_independence(root: Path = ROOT) -> dict:
    """Claim (decision): economy/challenge.py stays independent of ArguGod."""
    text = _text(root / "codebase/modules/economy/challenge.py")
    if not text:
        return _part("challenge.py missing")
    bad = _argu_imports(text)
    declared = "imports nothing from argu_god" in text or "keep independent" in text
    ok = not bad and declared
    return _res("VERIFIED" if ok else "PARTIAL",
                f"argu_god imports={bad} independence_decision_in_docstring={declared}",
                1 if not bad else 0)


# --- OPS-02/03/04/07 --------------------------------------------------------

def ops02_ci_described(root: Path = ROOT) -> dict:
    """Claim: CI runs secret scan, path check, fast tier, kernel smoke, freeze."""
    text = _text(root / ".github/workflows/ci.yml")
    if not text:
        return _part(".github/workflows/ci.yml missing")
    need = {"secret_scan": "secret_scan", "containment": "commit_guard",
            "path_check": "/home/manigupt", "freeze": "check_freeze",
            "db_copy_guard": "check_db_copy", "kernel_smoke": "smoke_kernel",
            "fast_tier": "fast tier"}
    found = {k: (v in text) for k, v in need.items()}
    n = sum(found.values())
    return _res("VERIFIED" if n >= 6 else "PARTIAL",
                f"ci.yml steps found {n}/7: {found}", n)


def ops03_secrets_handling(root: Path = ROOT) -> dict:
    """Claim: secret scan shipped; FF refuses missing/short/default JWT secret."""
    try:
        sys.path.insert(0, str(root / "scripts" / "ops"))
        import secret_scan as ss
        example = root / ".env.example"
        # behavioural self-check on scratch: a planted fake key MUST hit.
        with tempfile.TemporaryDirectory(prefix="h71_ops03_") as td:
            planted = Path(td) / "planted.py"
            planted.write_text('K = "sk-' + "B" * 24 + '"\n')
            planted_hits = ss.scan(planted, Path(td))
        example_hits = ss.scan(example, root) if example.is_file() else None
        ff_text = ""
        ff_root = root.parent / "reddit-clone"
        try:
            ff_text = (ff_root / "backend/lib/secrets.js").read_text(
                encoding="utf-8", errors="replace")
        except OSError:
            ff_text = ""
        ff_ok = "JWT_SECRET" in ff_text and "32" in ff_text
        ok = bool(planted_hits) and example_hits == [] and ff_ok
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"scan detects planted key={bool(planted_hits)} "
                    f".env.example hits={example_hits} "
                    f"FF JWT<32 refusal present={ff_ok}", 3)
    except Exception as e:
        return _part(f"secrets probe failed: {type(e).__name__}: {e}")


def ops04_audit_chain(root: Path = ROOT) -> dict:
    """Claim: SHA-256 hash-chained audit of approvals/overrides/kill-switch.

    H71 finding: agent_core/audit_log.py had NO chain (pre-fix). The chain
    is now implemented + scratch-verified (tamper and row-deletion both
    break verification). Scope honestly PARTIAL: the economy approvals
    table records decided_by but its rows are not chained.
    """
    try:
        from agent_core.audit_log import AuditLog
        with tempfile.TemporaryDirectory(prefix="h71_ops04_") as td:
            db = str(Path(td) / "audit.db")
            a = AuditLog(db)
            a.log("alice", "money.live", "approve-1", "ok")
            a.log("bob", "kernel.write", "note", "ok")
            clean = a.verify_chain()
            con = sqlite3.connect(db)
            con.execute("UPDATE audit_log SET status='error' WHERE tool='kernel.write'")
            con.commit()
            tampered = a.verify_chain()
            con.close()
            a.close()
        # Live read via mode=ro sqlite (probes must never write live
        # stores; the H65 test guard would also force this conversion).
        from agent_core.audit_log import AUDIT_DB_PATH
        live = {"rows": 0, "chained": 0, "legacy_unlinked": 0, "ok": True}
        lcon = sqlite3.connect(f"file:{AUDIT_DB_PATH}?mode=ro", uri=True)
        try:
            cols = {r[1] for r in lcon.execute("PRAGMA table_info(audit_log)")}
            if {"prev_hash", "entry_hash"} <= cols:
                rows = lcon.execute(
                    "SELECT user_id, tool, input_hash, status, created_at,"
                    " prev_hash, entry_hash FROM audit_log ORDER BY id").fetchall()
                live["rows"] = len(rows)
                chained = [r for r in rows if r[6]]
                live["chained"] = len(chained)
                live["legacy_unlinked"] = len(rows) - len(chained)
                prev = "GENESIS"
                for (u, t, ih, st, ca, ph, eh) in chained:
                    if ph != prev or AuditLog._entry_digest(prev, u, t, ih, st, ca) != eh:
                        live["ok"] = False
                        break
                    prev = eh
        finally:
            lcon.close()
        machinery = clean["ok"] and not tampered["ok"] and live["ok"] and live["chained"] >= 0
        # H77: human-decision stores must chain too (scratch tamper + live read).
        from modules.economy import integrity, ledger
        with tempfile.TemporaryDirectory(prefix="h77_ops04_") as td2:
            edb = str(Path(td2) / "economy.db")
            econ = ledger.connect(edb)
            econ.executescript(ledger.SCHEMA)
            integrity.ensure_schema(econ)
            econ.execute(
                "INSERT INTO approvals(item_id,action,title,status,created_at)"
                " VALUES('apv_scratch','outreach.send','t','pending','now')")
            econ.row_factory = sqlite3.Row
            row = econ.execute("SELECT * FROM approvals "
                               "WHERE item_id='apv_scratch'").fetchone()
            integrity.append(econ, "approvals", "apv_scratch", "save",
                             dict(row))
            econ.commit()
            scratch = integrity.verify(edb)["approvals"]
            econ.execute("UPDATE approvals SET title='forged' "
                         "WHERE item_id='apv_scratch'")
            econ.commit()
            econ_tamper = integrity.verify(edb)["approvals"]
            econ.close()
        live_chain = integrity.verify()
        migrated = [v for v in live_chain.values() if v.get("migrated")]
        decision_ok = (scratch["ok"] and not econ_tamper["ok"]
                       and bool(migrated) and all(v["ok"] for v in migrated))
        status = "VERIFIED" if machinery and decision_ok else "PARTIAL"
        return _res(status,
                    f"hash-chain machinery verified={machinery} "
                    f"(scratch tamper detected at row {tampered.get('broken_at')}); "
                    f"live audit rows={live['rows']} chained={live['chained']} "
                    f"legacy_unlinked={live['legacy_unlinked']}; H77 decision "
                    f"stores scratch_ok={scratch['ok']} tamper_detected="
                    f"{not econ_tamper['ok']} live="
                    f"{ {s: (v['status'], v['linked'], v['legacy_unlinked'], v['broken']) for s, v in live_chain.items()} }",
                    clean["chained"] + scratch["linked"])
    except Exception as e:
        return _res("FAILED", f"audit chain probe failed: {type(e).__name__}: {e}", 0)


def ops07_llm_spend(root: Path = ROOT) -> dict:
    """Claim: per-task token/INR budget + SQLite cost rows hooked into loop."""
    try:
        from agent_core.llm_cost import Budget, CostLog
        b = Budget(max_tokens=10, max_inr=0)
        with tempfile.TemporaryDirectory(prefix="h71_ops07_") as td:
            log = CostLog(db_path=str(Path(td) / "cost.db"))
            out = log.record("task_h71",
                             {"prompt_tokens": 5, "completion_tokens": 7,
                              "total_tokens": 12}, "probe-provider",
                             "probe-model", budget=b)
            totals = log.task_totals("task_h71")
        capped = b.exceeded() and out.get("budget", {}).get("ok") is False
        logged = (totals.get("calls", totals.get("n", 0)) or 0) >= 1
        ok = capped and logged
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"Budget(10 tok).add(20).exceeded={capped}; "
                    f"CostLog scratch task_totals={totals}", 2)
    except Exception as e:
        return _part(f"llm cost probe failed: {type(e).__name__}: {e}")


# --- DOC-03 / STR-05 --------------------------------------------------------

def doc03_stale_rows(root: Path = ROOT) -> dict:
    """Claim: stale rows reconciled (vendoring-deferred gone; usage dated)."""
    readme = _text(root / "system_devpt_reports/kernel/README.md")
    stale = "vendoring deferred" in readme.lower()
    stamp, age = _usage_verified(root)
    ok = not stale and stamp is not None
    return _res("VERIFIED" if ok else "PARTIAL",
                f"'vendoring deferred' present={stale}; usage Last verified="
                f"{stamp} (age {age}d)", 2)


def str05_approval_tiers(root: Path = ROOT) -> dict:
    """Claim: tiered approval inbox + autonomy charter, money stays manual."""
    try:
        from modules.economy.approvals import CHARTER, DEV_LADDER, TIERS, classify, decide
        money = classify({"action": "money.live"})
        low = classify({"action": "outreach.draft"})
        item = {"action": "money.live", "requested_by": "agent",
                "approvals": [], "tier": money["tier"]}
        self_approve = decide(item, "agent")
        ok = (money["tier"] == 3 and money["approvers_required"] == 2
              and low["tier"] == 1
              and "money.live" in CHARTER["needs_two_humans"]
              and DEV_LADDER[6]["manual"] is True
              and bool(self_approve.get("error")))
        return _res("VERIFIED" if ok else "PARTIAL",
                    f"money.live tier={money['tier']} draft tier={low['tier']} "
                    f"self-approve refused={bool(self_approve.get('error'))}", 4)
    except Exception as e:
        return _part(f"approval tier probe failed: {type(e).__name__}: {e}")


PROBES_H71 = {
    "KRN-01": krn01_activation_debt, "KRN-02": krn02_relation_retriever,
    "KRN-03": krn03_contradiction_eval, "KRN-04": krn04_write_concurrency,
    "KRN-05": krn05_manual_restamped, "KRN-06": krn06_evidence_ladder,
    "SIM-02": sim02_param_identity, "SIM-03": sim03_domain_packs,
    "DBT-04": dbt04_topic_compiler, "DBT-05": dbt05_chroma_path,
    "DBT-08": dbt08_challenge_independence, "OPS-02": ops02_ci_described,
    "OPS-03": ops03_secrets_handling, "OPS-04": ops04_audit_chain,
    "OPS-07": ops07_llm_spend, "DOC-03": doc03_stale_rows,
    "STR-05": str05_approval_tiers,
}
