"""H70-7: FireFlow outreach preflight against a SCRATCH copy (never live).

Copies the live FireFlow DB with sqlite's online-backup API (consistent,
read-only w.r.t. the source), reads outreach_policy from the copy, and
runs FireFlow's own pure runPreflight() on it in node. The live snapshot
columns (last_preflight_*) are never written: refreshPreflight's UPDATE
is deliberately not invoked. Live DB sha256 is asserted unchanged.

Output: generated_reports/scratch_preflight.json (+ stdout summary).
Exit 0 = probe ran (result.ok may be False — that is the honest answer);
exit 2 = probe could not run at all.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))

NODE_HELPER = """
const sqlite3 = require(process.argv[2]);
const { runPreflight } = require(process.argv[3]);
const db = new sqlite3.Database(process.argv[4], sqlite3.OPEN_READONLY);
db.get('SELECT * FROM outreach_policy WHERE id = 1', async (e, policy) => {
  if (e) { console.error('policy read: ' + e.message); process.exit(3); }
  if (!policy) { console.error('no outreach_policy row'); process.exit(3); }
  let suppressionReady = true;
  try { await new Promise((res, rej) => db.get(
    'SELECT COUNT(*) AS n FROM outreach_suppression',
    (e2) => e2 ? rej(e2) : res())); }
  catch { suppressionReady = false; }
  const report = await runPreflight(policy, { suppressionReady });
  console.log(JSON.stringify(report));
  db.close();
});
"""


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _logical_hash(db: Path) -> str:
    """SHA256 over the logical dump. Byte-level file hashing is wrong for
    a WAL database: merely opening it can checkpoint the -wal sidecar.
    Logical equality is the claim that matters (no rows written)."""
    src = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    mem = sqlite3.connect(":memory:")
    try:
        src.backup(mem)
        h = hashlib.sha256()
        for line in mem.iterdump():
            h.update(line.encode())
            h.update(b"\n")
        return h.hexdigest()
    finally:
        mem.close()
        src.close()


def _live_fingerprint(db: Path) -> dict:
    # Logical hash only: sidecar files are never touched (db-copy guard).
    return {"db_sha256": _sha256(db), "logical_sha256": _logical_hash(db)}


def main() -> int:
    from paths import fireflow, fireflow_db
    ff_root, live = fireflow(), fireflow_db()
    if ff_root is None or live is None:
        print("REFUSED: FireFlow unresolved (paths.fireflow/fireflow_db)")
        return 2
    backend = ff_root / "backend"
    helper_js = backend / "lib" / "outreach_preflight.js"
    sqlite3_mod = backend / "node_modules" / "sqlite3"
    if not helper_js.is_file() or not sqlite3_mod.is_dir():
        print(f"REFUSED: FireFlow preflight lib/sqlite3 missing under {backend}")
        return 2
    before = _live_fingerprint(live)
    with tempfile.TemporaryDirectory(prefix="pie_ff_scratch_") as td:
        scratch = Path(td) / "reddit_clone_scratch.db"
        src = sqlite3.connect(f"file:{live}?mode=ro", uri=True)
        dst = sqlite3.connect(str(scratch))
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        node_file = Path(td) / "run_preflight.js"
        node_file.write_text(NODE_HELPER)
        proc = subprocess.run(
            ["node", str(node_file), str(sqlite3_mod), str(helper_js),
             str(scratch)],
            capture_output=True, text=True, timeout=120)
        if proc.returncode != 0:
            print(f"REFUSED: scratch preflight node run failed: "
                  f"{proc.stderr.strip()[:300]}")
            return 2
        report = json.loads(proc.stdout)
    after = _live_fingerprint(live)
    unchanged = before["logical_sha256"] == after["logical_sha256"]
    out = {
        "label": "scratch preflight (NOT live; live item stays UNKNOWN)",
        "live_db": str(live),
        "live_unchanged": unchanged,
        "checksum_before": before,
        "checksum_after": after,
        "ok": bool(report.get("ok")),
        "failures": report.get("failures"),
        "unknowns": report.get("unknowns"),
        "hash": report.get("hash"),
        "checked_at": report.get("checked_at"),
        "checks": report.get("checks"),
    }
    dest = ROOT / "generated_reports" / "scratch_preflight.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in
                      ("label", "live_unchanged", "ok", "failures", "unknowns")},
                     indent=1))
    for name, chk in sorted((report.get("checks") or {}).items()):
        print(f"  {name}: {chk['status']} — {chk['evidence']}")
    if not unchanged:
        print("ERROR: live FireFlow DB changed during scratch probe")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
