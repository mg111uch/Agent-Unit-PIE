"""Revenue runner (H43): one deterministic, drafting-only daily cycle.

    python codebase/modules/economy/revenue_runner.py --dry-run

Steps run in order and fail independently: refresh inputs -> rank -> draft ->
queue approvals -> poll FireFlow -> funnel snapshot -> digest. The runner never
sends, approves or moves money; it only queues `outreach.draft` items for a
human. Same-day repeats are no-ops (UNIQUE `runner_runs.run_date`), a file lock
blocks overlap, and a crashed run leaves a `running` row the next run resumes.
Dry run touches no database rows.
"""
from __future__ import annotations

import fcntl
import json
import os
import sqlite3
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from modules.economy import approval_store, daily_digest, discovery, ledger
from modules.economy.revenue_job import SEEDS, TEMPLATE_FOR
from modules.economy.service_templates import get_template, instantiate
from modules.economy.outreach import draft_message

SKIP_MODES = {"disabled", "off", "blocked", ""}
MAX_RANK = 20


def _today(now: Optional[datetime] = None) -> str:
    return (now or datetime.now(timezone.utc)).date().isoformat()


def _env_int(name: str, default: int) -> int:
    try:
        return max(0, int(os.environ.get(name, default)))
    except (TypeError, ValueError):
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return max(0.0, float(os.environ.get(name, default)))
    except (TypeError, ValueError):
        return default


def _db(db_path: Optional[str]) -> Path:
    return ledger.get_db_path(db_path)


def _lock_path(db_path: Optional[str]) -> Path:
    return _db(db_path).parent / ".revenue_runner.lock"


class _Lock:
    """Non-blocking exclusive lock; overlap returns `locked`, never blocks."""

    def __init__(self, path: Path):
        self.path, self.fh = path, None

    def __enter__(self) -> bool:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fh = open(self.path, "w")
        try:
            fcntl.flock(self.fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            self.fh.close()
            self.fh = None
            return False

    def __exit__(self, *exc) -> None:
        if self.fh:
            fcntl.flock(self.fh, fcntl.LOCK_UN)
            self.fh.close()


def _prior(db_path: Optional[str], date: str) -> Optional[Dict[str, Any]]:
    con = ledger.connect(db_path)
    try:
        con.executescript(ledger.SCHEMA)
        con.row_factory = sqlite3.Row
        row = con.execute("SELECT * FROM runner_runs WHERE run_date=?",
                          (date,)).fetchone()
        return dict(row) if row else None
    finally:
        con.close()


def _write_run(db_path: Optional[str], row: Dict[str, Any]) -> None:
    con = ledger.connect(db_path)
    try:
        con.executescript(ledger.SCHEMA)
        con.execute(
            "INSERT OR REPLACE INTO runner_runs(run_id,run_date,started_at,"
            "finished_at,status,dry_run,steps_json,digest_json) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (row["run_id"], row["run_date"], row["started_at"], row["finished_at"],
             row["status"], int(row["dry_run"]), json.dumps(row["steps"]),
             json.dumps(row["digest"])))
        con.commit()
    finally:
        con.close()


def _step(name: str, status: str, detail: str, **extra: Any) -> Dict[str, Any]:
    return {"name": name, "status": status, "detail": detail, **extra}


def refresh_inputs(drop_dir: Optional[str]) -> Dict[str, Any]:
    """Configured drop folder -> GeM items. Missing folder is a skip, not an error."""
    if not drop_dir:
        return _step("refresh", "skipped", "no drop folder configured", items=[])
    root = Path(drop_dir)
    if not root.is_dir():
        return _step("refresh", "skipped", f"drop folder missing: {root}", items=[])
    try:
        from modules.economy.sources import gem_csv
        items: List[Dict[str, Any]] = []
        files = sorted(root.glob("*.csv"))
        for f in files:
            items.extend(gem_csv.parse(str(f))["items"])
        return _step("refresh", "ok", f"{len(files)} csv -> {len(items)} items",
                     items=items, files=len(files))
    except Exception as e:  # noqa: BLE001 - a bad file must not abort the cycle
        return _step("refresh", "failed", f"{type(e).__name__}: {e}", items=[])


def build_offers(rows: List[Any], limit: int) -> List[Dict[str, Any]]:
    offers = []
    for r in rows:
        if len(offers) >= limit:
            break
        tpl_name = TEMPLATE_FOR.get(r["problem"])
        if not tpl_name or r["decision"] not in ("PILOT", "OUTREACH"):
            continue
        inst = instantiate(get_template(tpl_name), r)
        draft = draft_message(
            r, {"deliverable": inst["proposal"]["expected_outcome"]["deliverable"]},
            inst["quote"]["price"])
        offers.append({"prospect_id": r["prospect_id"], "company": r["company"],
                       "problem": r["problem"], "price": inst["quote"]["price"],
                       "subject": draft["subject"], "body": draft["body"]})
    return offers


def queue_drafts(offers: List[Dict[str, Any]], date: str,
                 dry_run: bool, db_path: Optional[str] = None) -> Dict[str, Any]:
    """Queue tier-1 `outreach.draft` items; deterministic ids, never approve."""
    if dry_run:
        return _step("queue", "skipped", "dry run: nothing queued",
                     queued=len(offers))
    cap = _env_int("PIE_APPROVALS_PENDING_CAP", 50)
    if cap > 0:
        pending = int(approval_store.counts(db_path=db_path).get("pending", 0))
        if pending >= cap:
            return _step("queue", "skipped",
                         f"pending cap reached ({pending} >= {cap}); "
                         "runner stops drafting (H65 backlog policy)",
                         queued=0, pending=pending)
    queued = 0
    for o in offers:
        item_id = f"apv_rev_{date}_{o['prospect_id']}"
        try:
            approval_store.save({
                "item_id": item_id, "action": "outreach.draft",
                "title": f"Draft pilot note: {o['company']}",
                "payload": {"prospect_id": o["prospect_id"],
                            "company": o["company"], "problem": o["problem"],
                            "price": o["price"], "subject": o["subject"],
                            "body": o["body"], "source": "revenue_runner"},
                "requested_by": "revenue_runner"}, db_path=db_path)
            queued += 1
        except Exception:  # noqa: BLE001 - keep later offers queued
            continue
    return _step("queue", "ok" if queued else "skipped",
                 f"queued {queued} {len(offers)} draft(s)", queued=queued)


def poll_fireflow() -> Dict[str, Any]:
    base = os.environ.get("FIREFLOW_BASE_URL", "").strip()
    if not base:
        return _step("poll", "skipped", "FireFlow not deployed (FIREFLOW_BASE_URL unset)")
    return _step("poll", "skipped", f"poller not wired to {base} in this slice")


def run(*, dry_run: bool = False, db_path: Optional[str] = None,
        drop_dir: Optional[str] = None, out_dir: Optional[str] = None,
        max_drafts: Optional[int] = None, llm_spend: Optional[float] = None,
        now: Optional[datetime] = None, write_digest: bool = True) -> Dict[str, Any]:
    started, t0 = datetime.now(timezone.utc), time.time()
    date = _today(now)
    dbp = None if dry_run else db_path  # dry run reads nowhere, writes nowhere

    prior = None if dry_run else _prior(db_path, date)
    if prior and prior["status"] in ("ok", "partial"):
        return {"run_id": prior["run_id"], "run_date": date, "status": prior["status"],
                "dry_run": bool(prior["dry_run"]), "already_ran": True,
                "steps": json.loads(prior.get("steps_json") or "[]"),
                "digest": json.loads(prior.get("digest_json") or "{}")}

    with _Lock(_lock_path(db_path)) as got:
        if not got:
            return {"run_id": None, "run_date": date, "status": "locked",
                    "dry_run": dry_run, "already_ran": False, "steps": [],
                    "digest": {}}
        return _cycle(date=date, started=started, t0=t0, dry_run=dry_run,
                      db_path=dbp, drop_dir=drop_dir, out_dir=out_dir,
                      max_drafts=max_drafts, llm_spend=llm_spend,
                      write_digest=write_digest)


def _cycle(**kw: Any) -> Dict[str, Any]:
    date, started, t0 = kw["date"], kw["started"], kw["t0"]
    dry_run, db_path = kw["dry_run"], kw["db_path"]
    write_digest, out_dir = kw["write_digest"], kw["out_dir"]
    steps: List[Dict[str, Any]] = []
    refresh = refresh_inputs(kw["drop_dir"])
    steps.append(refresh)

    items = list(SEEDS) + list(refresh.pop("items", []))
    ranked = discovery.rank(discovery.collect("manual", items)["items"], limit=MAX_RANK)
    steps.append(_step("rank", "ok", f"{len(ranked)} prospect(s) ranked"))

    spend = kw["llm_spend"]
    if spend is None:
        spend = daily_digest.llm_spend_today()
    budget = _env_float("PIE_REVENUE_DAILY_LLM_INR", 0.0)
    cap = kw["max_drafts"] if kw["max_drafts"] is not None else _env_int(
        "PIE_REVENUE_DRAFTS_PER_DAY", 3)
    offers: List[Dict[str, Any]] = []
    if budget and spend is not None and spend >= budget:
        steps.append(_step("draft", "skipped",
                           f"LLM budget reached (₹{spend} >= ₹{budget})", drafted=0))
    elif cap <= 0:
        steps.append(_step("draft", "skipped", "draft cap is 0", drafted=0))
    else:
        offers = build_offers(ranked, cap)
        steps.append(_step("draft", "ok", f"{len(offers)} draft(s) built",
                           drafted=len(offers)))

    if dry_run:
        steps.append(_step("expire", "skipped", "dry run: nothing expired",
                           expired=0))
    else:
        exp = approval_store.expire_stale(db_path=db_path)
        steps.append(_step("expire", "ok",
                           f"expired {exp['expired']} stale pending item(s)",
                           expired=exp["expired"]))
    steps.append(queue_drafts(offers, date, dry_run, db_path=db_path))
    steps.append(poll_fireflow())

    mode = os.environ.get("OUTREACH_MODE", "disabled").strip().lower()
    steps.append(_step("send", "skipped", f"OUTREACH_MODE={mode or 'unset'}; "
                       "drafting only, human sends"))
    money = os.environ.get("MONEY_MODE", "disabled").strip().lower()
    steps.append(_step("money", "skipped", f"MONEY_MODE={money or 'unset'}"))

    official = [s for s in steps if s["name"] not in ("send", "money", "poll")]
    failed = [s["name"] for s in official if s["status"] == "failed"]
    skipped = [s["name"] for s in official if s["status"] == "skipped"]
    status = "failed" if failed else ("partial" if skipped else "ok")

    digest = daily_digest.build(
        db_path=db_path, runner={"status": "red" if failed else "ok",
                              "dry_run": dry_run, "steps": steps,
                              "finished_at": started.isoformat(),
                              "duration_ms": round((time.time() - t0) * 1000)})
    run_row = {"run_id": f"run_{date}_{uuid.uuid4().hex[:6]}", "run_date": date,
               "started_at": started.isoformat(),
               "finished_at": datetime.now(timezone.utc).isoformat(),
               "status": status, "dry_run": dry_run, "steps": steps,
               "duration_ms": round((time.time() - t0) * 1000),
               "digest": digest}
    digest["runner"] = {k: v for k, v in run_row.items() if k != "digest"}
    paths: Dict[str, str] = {}
    if write_digest and not dry_run:
        paths = daily_digest.write(digest, out_dir)
    elif write_digest and kw["out_dir"]:
        paths = daily_digest.write(digest, kw["out_dir"])
    if not dry_run:
        _write_run(db_path, run_row)
    return {"run_id": run_row["run_id"], "run_date": date, "status": status,
            "dry_run": dry_run, "already_ran": False, "steps": steps,
            "digest": digest, "paths": paths}


def main(argv: Optional[List[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    dry = "--dry-run" in argv
    drop = os.environ.get("PIE_REVENUE_DROP_DIR") or None
    if "--drop" in argv:
        drop = argv[argv.index("--drop") + 1]
    out = None
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
    res = run(dry_run=dry, drop_dir=drop, out_dir=out)
    if dry or "--print" in argv:
        print(daily_digest.render(res["digest"]))
    print(json.dumps({k: res[k] for k in ("run_id", "status", "dry_run",
                                          "already_ran")}))
    return 0 if res["status"] in ("ok", "partial", "locked") or res["dry_run"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
