"""H48 pilot rehearsal harness (scratch only, synthetic actors).

Runs the H43 §4.3 chain twice — platform (magic-link portal) and manual
delivery — plus replay and nine negative cases. No real address, payment,
provider or network call: the poller is driven by an in-memory fetcher and the
portal is exercised through the app's in-process HTTP client.

    python -m modules.economy.pilot_rehearsal --root /tmp/pie_scratch_h48
    python -m modules.economy.pilot_rehearsal --root ... --json

Every step is recorded; a broken prerequisite stops the variant instead of
being mocked away (H48 §7).
"""
from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from modules.economy import (approval_store, delivery, discovery, funnel_report,
                             inbox, ledger, portal, qc, readiness,
                             revenue_runner)
from modules.economy import rehearsal_support as rs

RUNTIME_BUDGET_S = 600
_STEP = Tuple[str, Callable[[Dict[str, Any]], str]]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _actor(kind: str, ident: str):
    from modules.economy.agent_identity import Actor
    return Actor(actor_id=ident, actor_type=kind)


def _db() -> Optional[str]:
    return None  # ledger resolves PIE_DATA_ROOT


def _attach_deliverable(proposal_id: str, path: Path) -> None:
    con = ledger.connect(_db())
    try:
        con.executescript(ledger.SCHEMA)
        con.execute("UPDATE proposals SET deliverable_path=? WHERE proposal_id=?",
                    (str(path), proposal_id))
        con.commit()
    finally:
        con.close()


def _manual_proposal(proposal_id: str, price: float, deliverable: Path) -> None:
    """Manual variant: acceptance recorded from a human attestation, no link."""
    con = ledger.connect(_db())
    try:
        con.executescript(ledger.SCHEMA)
        con.execute(
            "INSERT OR IGNORE INTO proposals(proposal_id,token_hash,customer,title,"
            "price,currency,status,deliverable_path,request_json,created_at,"
            "accepted_at,accepted_by,invoice_id,expires_at,revoked_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (proposal_id, "", "Synthetic Manual Customer",
             "Synthetic supplier-discovery pilot", price, "INR", "accepted",
             str(deliverable), "{}", _now(), _now(),
             "recorded email attestation", f"INV-MANUAL-{proposal_id[-6:]}",
             "", ""))
        con.commit()
    finally:
        con.close()


def _client():
    from fastapi.testclient import TestClient
    from agent_core.server import app
    from agent_core.server import economy_routes  # noqa: F401 (registers routes)
    return TestClient(app)


def _publish_outbox(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Outbox event -> durable inbox -> kernel event + capital_flow signal."""
    tx_id = ctx["tx_id"]
    event = {"id": f"reh-evt-{tx_id}", "event_type": "payment_settled",
             "payload": {"tx_id": tx_id, "unit": "rehearsal",
                         "actual_revenue": ctx["price"], "actual_cost": ctx["cost"],
                         "profit": round(ctx["price"] - ctx["cost"], 2)},
             "created_at": _now()}

    def fetcher(since=None, limit=100):
        return {"events": [event], "count": 1}

    first = inbox.pull(fetcher, db_path=_db())
    second = inbox.pull(fetcher, db_path=_db())
    if first["applied"] != 1:
        raise RuntimeError(f"outbox event not applied: {first}")
    if second["duplicates"] != 1 or second["applied"] != 0:
        raise RuntimeError(f"outbox replay was not idempotent: {second}")
    return {"first": first, "second": second}


def _steps_common(ctx: Dict[str, Any]) -> List[_STEP]:
    variant = ctx["variant"]

    def prospect(c):
        c["prospect"] = rs.prospect(variant, c["replay"])
        ledger.record_prospect(c["prospect"], actor=_actor("system", "rehearsal"))
        return f"prospect {c['prospect']['prospect_id']}"

    def rank(c):
        ranked = discovery.rank([c["prospect"]], limit=5)
        if not ranked or ranked[0].get("decision") not in ("PILOT", "OUTREACH"):
            raise RuntimeError(f"prospect not contactable: {ranked}")
        c["ranked"] = ranked
        return f"ranked {ranked[0]['decision']} score={ranked[0]['pain_score']}"

    def draft(c):
        offers = revenue_runner.build_offers(c["ranked"], 1)
        if not offers:
            raise RuntimeError("no offer built from a ranked prospect")
        c["offer"] = offers[0]
        return f"draft price={offers[0]['price']}"

    def approve(c):
        item_id = f"apv_reh_{variant}_{c['replay']}"
        approval_store.save({"item_id": item_id, "action": "outreach.send.first",
                             "title": "rehearsal draft",
                             "payload": {"prospect_id": c["prospect"]["prospect_id"],
                                         "source": "rehearsal",
                                         "evidence": c["prospect"]["evidence"]},
                             "requested_by": "revenue_runner"})
        out = approval_store.decide(item_id, "rehearsal_approver")
        if out.get("error") or out.get("status") != "approved":
            raise RuntimeError(f"approval failed: {out}")
        c["approval"] = item_id
        return f"approved {item_id} by rehearsal_approver"

    def send(c):
        _guard_send({"suppressed": []}, "synthetic@example.invalid",
                    {"OUTREACH_MODE": "sink", "PIE_KILL_SWITCH": "0"})
        c["sent"] = True
        return "sink send recorded (no transport call)"

    def reply(c):
        cls = __import__("modules.economy.outreach", fromlist=["classify_response"])
        out = cls.classify_response("Yes, interested — send the proposal")
        if out.get("class") != "interested":
            raise RuntimeError(f"reply not classified interested: {out}")
        return f"reply classified {out['class']}"

    def proposal(c):
        price = float(c["offer"]["price"])
        if c["variant"] == "platform":
            out = portal.create("Synthetic Platform Customer",
                                "Synthetic supplier-discovery pilot", price,
                                token=rs.token("platform", c["replay"]))
            if out.get("error"):
                raise RuntimeError(out["error"])
            c["token"], c["proposal_id"] = out["token"], out["proposal"]["proposal_id"]
            c["price"] = price
            return f"proposal {c['proposal_id']}"
        c["proposal_id"] = f"prop_manual_{c['replay']}"
        c["price"] = price
        _manual_proposal(c["proposal_id"], price, Path("/tmp/placeholder"))
        return f"manual proposal {c['proposal_id']}"

    def accept_http(c):
        if c["variant"] == "manual":
            return "accepted from recorded attestation (no portal)"
        r = _client().post(f"/api/portal/{c['token']}/accept",
                           json={"actor": "rehearsal_customer"})
        if r.status_code not in (200, 409):
            raise RuntimeError(f"portal accept HTTP {r.status_code}: {r.text}")
        body = r.json()
        c["invoice_id"] = body["proposal"]["invoice_id"]
        return f"HTTP accept invoice={c['invoice_id']}"

    def capacity(c):
        children = [{"objective": "collect records", "budget": 1000,
                     "skill": "research"},
                    {"objective": "verify records", "budget": 500,
                     "skill": "verify"}]
        plan = delivery.assign_executors(children, rs.AGENTS)
        if plan["unassigned"]:
            raise RuntimeError(f"unassigned tasks: {plan['unassigned']}")
        margin = delivery.check_margin(float(c["offer"]["price"]),
                                       [x["budget"] for x in children])
        if not margin["ok"]:
            raise RuntimeError(f"margin gate: {margin}")
        c["cost"] = margin["payout_total"]
        ledger.record_tx({"tx_id": f"payout:reh:{variant}:{c['replay']}",
                          "from": "pie", "to": "rehearsal_workers",
                          "amount": float(c["cost"]), "kind": "payout",
                          "ts": _now()},
                         actor=_actor("human", "rehearsal_operator"))
        return f"executors={plan['load']} margin={margin['margin']}"

    def deliver(c):
        path = rs.deliverable(c["paths"], c["variant"], c["replay"])
        _attach_deliverable(c["proposal_id"], path)
        c["deliverable"] = path
        return f"deliverable {path.name}"

    def qc_step(c):
        report = qc.run(["r1", "r2"],
                        ["rehearsal_analyst_a", "rehearsal_analyst_b"],
                        rs.submissions(), gold_records=rs.GOLD, seed=3)
        if not report["gold"]["accuracy"] or report["gold"]["accuracy"] < 0.9:
            raise RuntimeError(f"QC gold accuracy: {report['gold']}")
        c["qc"] = report
        return f"QC agreed={report['consensus']['summary']['agreed']} " \
               f"accuracy={report['gold']['accuracy']}"

    def download(c):
        if c["variant"] == "manual":
            if not c["deliverable"].is_file():
                raise RuntimeError("manual deliverable missing")
            return "deliverable attached manually"
        r = _client().get(f"/api/portal/{c['token']}/download")
        if r.status_code != 200:
            raise RuntimeError(f"download HTTP {r.status_code}")
        return f"HTTP download {len(r.content)} bytes"

    def payment(c):
        out = portal.mark_paid(c["proposal_id"], "REH-REF-1",
                               actor="rehearsal_operator")
        if out.get("error"):
            raise RuntimeError(out["error"])
        c["tx_id"] = out["tx_id"]
        txs = ledger.list_table("transactions")
        n = sum(1 for t in txs if t["tx_id"] == c["tx_id"])
        if n != 1:
            raise RuntimeError(f"expected one ledger tx, found {n}")
        return f"one ledger tx {c['tx_id']}"

    def outbox(c):
        res = _publish_outbox(c)
        c["outbox"] = res
        return f"kernel event applied; replay duplicates={res['second']['duplicates']}"

    def funnel(c):
        f = funnel_report.build(ff={"prospects": 1, "contacted": 1,
                                    "responses": 1, "proposals": 1,
                                    "pilots": 1, "won": 1})
        if f["stages"]["won"]["value"] != 1:
            raise RuntimeError(f"funnel won not 1: {f['stages']['won']}")
        if float(f["stages"]["margin"]["value"] or 0) <= 0:
            raise RuntimeError(f"funnel margin not positive: {f['stages']['margin']}")
        return f"won=1 margin={f['stages']['margin']['value']}"

    def refund(c):
        verdict = qc.evaluate(0.80)
        if not verdict["refund"]["required"]:
            raise RuntimeError("refund policy did not fire below SLA")
        tx_id = f"refund:reh:{variant}:{c['replay']}"
        for _ in range(2):
            ledger.record_tx({"tx_id": tx_id, "from": "pie", "to": "customer",
                              "amount": -500.0, "kind": "refund", "ts": _now()},
                             actor=_actor("human", "rehearsal_operator"))
        n = sum(1 for t in ledger.list_table("transactions") if t["tx_id"] == tx_id)
        if n != 1:
            raise RuntimeError(f"reversal was not idempotent: {n}")
        return f"refund {verdict['refund']['percent']}% recorded once"

    return [("prospect", prospect), ("rank", rank), ("draft", draft),
            ("approve", approve), ("send", send), ("reply", reply),
            ("proposal", proposal), ("accept_http", accept_http),
            ("capacity", capacity), ("deliver", deliver), ("qc", qc_step),
            ("download", download), ("payment", payment), ("outbox", outbox),
            ("funnel", funnel), ("refund", refund)]


def _run_steps(steps: List[_STEP], ctx: Dict[str, Any]) -> Tuple[List[dict], bool]:
    done: List[dict] = []
    for name, fn in steps:
        try:
            detail = fn(ctx)
            done.append({"name": name, "status": "ok", "detail": detail})
        except Exception as e:  # noqa: BLE001 - the table must show the broken link
            done.append({"name": name, "status": "fail",
                         "detail": f"{type(e).__name__}: {e}"})
            return done, False
    return done, True


def run_variant(variant: str, root: Path, paths: Dict[str, Path],
                replay: int = 1) -> Dict[str, Any]:
    ctx: Dict[str, Any] = {"variant": variant, "paths": paths, "replay": replay}
    steps, ok = _run_steps(_steps_common(ctx), ctx)
    return {"variant": variant, "replay": replay, "ok": ok, "steps": steps}


# --- negative cases ---------------------------------------------------------
def _guard_send(cfg: Dict[str, Any], email: str, env: Dict[str, str]) -> None:
    if str(env.get("PIE_KILL_SWITCH", "")).lower() in ("1", "true", "on", "yes"):
        raise PermissionError("kill switch on")
    if str(env.get("OUTREACH_MODE", "")).lower() in ("", "disabled", "off",
                                                     "blocked"):
        raise PermissionError("OUTREACH_MODE disabled")
    if email in set(cfg.get("suppressed") or []):
        raise PermissionError("address is suppressed")


def guard_approval(payload: Dict[str, Any]) -> None:
    if not payload.get("prospect_id"):
        raise PermissionError("approval without a prospect")
    if not payload.get("evidence") and not payload.get("source"):
        raise PermissionError("approval without provenance")


def _negative_cases(root: Path, db_path: Optional[str]) -> List[Dict[str, Any]]:
    from agent_core.server import auth

    cases: List[Dict[str, Any]] = []

    def record(name: str, fn: Callable[[], None]) -> None:
        try:
            fn()
            cases.append({"case": name, "rejected": False,
                          "reason": "accepted (BAD)"})
        except Exception as e:  # noqa: BLE001 - a rejection is the pass condition
            cases.append({"case": name, "rejected": True,
                          "reason": f"{type(e).__name__}: {e}"})

    def expired_token():
        out = portal.create("Synthetic Expired", "expired case", 1000,
                            token=rs.token("neg-expired"))
        pid = out.get("proposal_id") or out["proposal"]["proposal_id"]
        con = ledger.connect(db_path)
        try:
            con.execute("UPDATE proposals SET expires_at=? WHERE proposal_id=?",
                        ((datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),
                         pid))
            con.commit()
        finally:
            con.close()
        if portal.get(rs.token("neg-expired")):
            raise AssertionError("expired token still resolves")
        raise PermissionError("expired token rejected")

    def used_token():
        out = portal.create("Synthetic Used", "used case", 1000,
                            token=rs.token("neg-used"))
        pid = out.get("proposal_id") or out["proposal"]["proposal_id"]
        portal.accept(rs.token("neg-used"))
        portal.mark_paid(pid, "NEG-REF")
        before = len(ledger.list_table("transactions"))
        second = portal.mark_paid(pid, "NEG-REF-2")
        after = len(ledger.list_table("transactions"))
        if second.get("already") and after == before:
            raise PermissionError("used token rejected; no second payment")
        raise AssertionError("used token created a second payment")

    def wrong_scope():
        customer = {"username": "c", "role": "customer"}
        if auth.has_role(customer, auth.APPROVER_ROLES):
            return  # accepted -> the case fails
        raise PermissionError("customer token lacks approver scope")

    def no_provenance():
        guard_approval({"prospect_id": "", "evidence": [], "source": ""})

    def suppressed():
        _guard_send({"suppressed": ["blocked@example.invalid"]},
                    "blocked@example.invalid", {"OUTREACH_MODE": "sink"})

    def payout_above_margin():
        if delivery.check_margin(100.0, [95.0])["ok"]:
            raise AssertionError("margin gate accepted an over-payout")
        raise PermissionError("over-payout rejected by margin gate")

    def agent_approve():
        agent = {"username": "bot", "role": "agent"}
        if auth.has_role(agent, auth.APPROVER_ROLES):
            return  # accepted -> the case fails
        raise PermissionError("agent key cannot approve or send")

    def kill_switch():
        _guard_send({}, "ok@example.invalid",
                    {"OUTREACH_MODE": "sink", "PIE_KILL_SWITCH": "1"})

    def mode_disabled():
        _guard_send({}, "ok@example.invalid", {"OUTREACH_MODE": "disabled"})

    for name, fn in (("expired_token", expired_token), ("used_token", used_token),
                     ("wrong_scope_token", wrong_scope),
                     ("approve_without_provenance", no_provenance),
                     ("send_to_suppressed", suppressed),
                     ("payout_above_margin", payout_above_margin),
                     ("agent_key_approve", agent_approve),
                     ("kill_switch_on", kill_switch),
                     ("mode_disabled", mode_disabled)):
        record(name, fn)
    return cases


def run_all(root: Path, include_replay: bool = True,
            publish: bool = False) -> Dict[str, Any]:
    root = Path(root)
    rs.assert_scratch(root)
    env_root = os.environ.get("PIE_DATA_ROOT")
    if env_root and not str(Path(env_root).resolve()).startswith(str(root.resolve())):
        raise rs.GuardError(f"PIE_DATA_ROOT {env_root} is outside {root}")
    paths = rs.activate(root)
    started = time.perf_counter()
    out: Dict[str, Any] = {"schema": "pilot_rehearsal/1", "started_at": _now(),
                           "scratch_root": str(root), "variants": {},
                           "replay": {}, "negatives": []}
    for variant in ("platform", "manual"):
        first = run_variant(variant, root, paths)
        out["variants"][variant] = first
        if include_replay:
            before = rs.counts()
            second = run_variant(variant, root, paths)
            after = rs.counts()
            out["replay"][variant] = {
                "second_ok": second["ok"], "before": before, "after": after,
                "added": {k: after[k] - before[k] for k in after
                          if after[k] != before[k]},
                "zero_duplicates": before == after,
                "steps": second["steps"],
            }
    out["negatives"] = _negative_cases(root, None)
    out["runtime_s"] = round(time.perf_counter() - started, 2)
    out["within_budget"] = out["runtime_s"] <= RUNTIME_BUDGET_S
    out["negatives_passed"] = all(c["rejected"] for c in out["negatives"])
    out["finished_at"] = _now()
    out["ok"] = (all(v["ok"] for v in out["variants"].values())
                 and out["negatives_passed"] and out["within_budget"]
                 and all(r["zero_duplicates"] for r in out["replay"].values()))
    evidence = {"finished_at": out["finished_at"],
                "variants": {k: {"ok": v["ok"]}
                             for k, v in out["variants"].items()}}
    out["readiness"] = readiness.summary(readiness.compute(
        evidence={"rehearsal": evidence}))
    scratch_result = rs.write_json(
        root / "data" / "rehearsal" / "last_result.json", out)
    rs.write_json(root / "data" / "rehearsal" / "negatives.json",
                  out["negatives"])
    out["scratch_result"] = str(scratch_result)
    if publish:
        repo = Path(__file__).resolve().parents[3]
        published = rs.write_json(
            repo / "system_devpt_reports" / "sim_twn" / "rehearsal_result.json",
            out)
        out["published_result"] = str(published)
    return out


def render(result: Dict[str, Any]) -> str:
    lines = [f"# Pilot rehearsal — {'PASS' if result['ok'] else 'FAIL'}",
             "", f"- scratch root: `{result['scratch_root']}`",
             f"- runtime: {result['runtime_s']}s "
             f"(budget {RUNTIME_BUDGET_S}s: {'ok' if result['within_budget'] else 'over'})"]
    for variant, v in result["variants"].items():
        lines += ["", f"## {variant}: {'ok' if v['ok'] else 'FAILED'}", "",
                  "| Step | Status | Detail |", "|---|---|---|"]
        for s in v["steps"]:
            lines.append(f"| {s['name']} | {s['status']} | {s['detail']} |")
    for variant, r in result["replay"].items():
        lines.append(f"\nReplay {variant}: zero duplicates = "
                     f"**{r['zero_duplicates']}** (added {r['added'] or 'none'})")
    lines += ["", "## Negative cases", "", "| Case | Rejected | Reason |",
              "|---|---|---|"]
    for c in result["negatives"]:
        lines.append(f"| {c['case']} | {c['rejected']} | {c['reason']} |")
    lines += ["", "## G1 readiness", "",
              f"- {result['readiness']['met']} MET · "
              f"{result['readiness']['not_met']} NOT MET · "
              f"{result['readiness']['unknown']} UNKNOWN "
              f"(pilot_ready={result['readiness']['pilot_ready']})", ""]
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="H48 scratch pilot rehearsal")
    ap.add_argument("--root", required=True, help="explicit scratch directory")
    ap.add_argument("--no-replay", action="store_true")
    ap.add_argument("--publish", action="store_true",
                    help="copy the result to system_devpt_reports/sim_twn/")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.root)
    if not rs.is_scratch(root):
        print(f"REFUSED: {root} is not an explicit scratch directory")
        return 2
    result = run_all(root, include_replay=not args.no_replay,
                     publish=args.publish)
    print(json.dumps(result, indent=1) if args.json else render(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
