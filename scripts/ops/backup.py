"""PIE backups + restore drill (OPS-01, H40).

    python scripts/ops/backup.py                      # snapshot every known SQLite store
    python scripts/ops/backup.py --restore-drill      # verify newest snapshots open
    BACKUP_REMOTE=/mnt/offsite python scripts/ops/backup.py   # verified off-machine copy

Uses sqlite3's online backup API, so a running server is safe — raw file copies of
a live WAL database are forbidden (that is how kernel.db was corrupted). Each
snapshot gets a `.sha256` sidecar and one `manifest.json` per run. Off-machine is
only reported as satisfied when the remote copy exists and its hash was verified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "codebase"))

from kernel.durability import data_root, manifest_kind, pie_root, store_paths  # noqa: E402
from paths import fireflow, fireflow_db, fireflow_status  # noqa: E402

KEEP_DAYS = float(os.environ.get("PIE_BACKUP_KEEP_DAYS", "14"))
KEEP_WEEKS = float(os.environ.get("PIE_BACKUP_KEEP_WEEKS", "8"))


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _encrypt(src: Path) -> dict:
    """Encrypt only with a configured, non-interactive key; never prompt.

    age: PIE_AGE_RECIPIENT (public key). gpg: PIE_BACKUP_PASSPHRASE_FILE.
    Without one, report honestly and keep the plaintext snapshot.
    """
    recipient = os.environ.get("PIE_AGE_RECIPIENT")
    pass_file = os.environ.get("PIE_BACKUP_PASSPHRASE_FILE")
    candidates = []
    if recipient and shutil.which("age"):
        candidates.append(("age", ["age", "-r", recipient, "-o", str(src) + ".age", str(src)]))
    if pass_file and shutil.which("gpg"):
        candidates.append(("gpg", ["gpg", "--batch", "--yes", "--quiet", "--pinentry-mode",
                                   "loopback", "--passphrase-file", pass_file,
                                   "--symmetric", "--output", str(src) + ".gpg", str(src)]))
    if not candidates:
        return {"tool": None, "error": "no encryption key configured "
                                       "(set PIE_AGE_RECIPIENT or PIE_BACKUP_PASSPHRASE_FILE)"}
    tool, cmd = candidates[0]
    try:
        subprocess.run(cmd, check=True, capture_output=True, input=b"", timeout=900)
        return {"tool": tool, "file": f"{src}.{tool}"}
    except (subprocess.SubprocessError, OSError) as e:
        return {"tool": tool, "error": f"{type(e).__name__}: {e}"}


def _copy_db(src: Path, dest: Path) -> None:
    """Online backup API — the only safe way to snapshot a live WAL database."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(dest) + ".tmp"
    with sqlite3.connect(f"file:{src}?mode=ro", uri=True) as s, \
            sqlite3.connect(tmp) as d:
        s.backup(d)
    Path(tmp).replace(dest)


def _tables(path: Path) -> int:
    with sqlite3.connect(path) as con:
        return con.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]


def _dest_name(src: Path) -> str:
    """Stable name: repo-relative when possible, basename otherwise."""
    try:
        return src.resolve().relative_to(pie_root()).as_posix().replace("/", "__")
    except (ValueError, OSError):
        return src.name


def _off_machine(files: list[Path], remote: str | None) -> dict:
    """Copy, then re-hash. A set env var alone is never proof of a remote copy."""
    if not remote:
        return {"satisfied": False, "verified": False,
                "reason": "D1 deferred — no BACKUP_REMOTE configured; git copies are not backups"}
    target = Path(remote)
    try:
        target.mkdir(parents=True, exist_ok=True)
        for f in files:
            dest = target / f.name
            shutil.copyfile(f, dest)
            if _sha256(dest) != _sha256(f):
                return {"satisfied": False, "verified": False, "target": str(target),
                        "reason": f"checksum mismatch for {f.name}"}
    except OSError as e:
        return {"satisfied": False, "verified": False, "target": str(target),
                "reason": f"{type(e).__name__}: {e}"}
    return {"satisfied": True, "verified": True, "target": str(target),
            "files": len(files)}


def _fireflow_archive(outdir: Path, stamp: str, encrypt: bool) -> dict:
    """H50: code/config archive for the external FireFlow repo.

    Databases, identities, env files, dependencies and build output are never
    included. Path comes from the single H66 resolver (`paths.fireflow`):
    unresolved is reported RED with the resolver's reason, never skipped
    silently and never guessed from a hardcoded personal path.
    """
    src = fireflow()
    if src is None:
        return {"status": "red",
                "reason": fireflow_status()["reason"]}
    outdir.mkdir(parents=True, exist_ok=True)
    dest = outdir / f"{stamp}-fireflow_src.tar.gz"
    skip_parts = {".git", "node_modules", ".next", "dist", "build", "coverage",
                  "backend/backups"}
    skip_names = {".env", ".env.local", ".env.production", ".env.development",
                  ".pie_operator", ".sender_identity"}
    skip_suffix = {".db", ".db-wal", ".db-shm", ".sqlite", ".sqlite3",
                   ".log", ".tar", ".gz", ".tgz", ".zip"}
    count = 0
    try:
        with tarfile.open(dest, "w:gz") as tar:
            for p in sorted(src.rglob("*")):
                rel = p.relative_to(src)
                if any(part in skip_parts for part in rel.parts):
                    continue
                if p.name in skip_names or p.suffix.lower() in skip_suffix:
                    continue
                if p.is_symlink() or not p.is_file():
                    continue
                tar.add(p, arcname=str(Path("fireflow") / rel), recursive=False)
                count += 1
        if not count:
            dest.unlink(missing_ok=True)
            return {"status": "red",
                    "reason": "FireFlow archive contained no files"}
        digest = _sha256(dest)
        Path(f"{dest}.sha256").write_text(f"{digest}  {dest.name}\n")
        entry = {"kind": "fireflow_source", "file": str(dest), "sha256": digest,
                 "bytes": dest.stat().st_size, "files": count,
                 "excluded": sorted(skip_names | skip_suffix)}
        if encrypt:
            entry["encryption"] = _encrypt(dest)
        return {"status": "ok", **entry}
    except (OSError, tarfile.TarError) as e:
        dest.unlink(missing_ok=True)
        return {"status": "error", "reason": f"{type(e).__name__}: {e}"}


def _fireflow_db_backup(outdir: Path, stamp: str) -> dict:
    """H66: FireFlow DB snapshot via the online backup API (read-only open
    of the live DB) into the fireflow backup set. Unresolved path or
    missing DB file is RED with the resolver's specific reason."""
    db = fireflow_db()
    if db is None:
        return {"status": "red", "reason": fireflow_status()["reason"]}
    dest = outdir / f"{stamp}-fireflow_reddit_clone.db"
    try:
        _copy_db(db, dest)
        digest = _sha256(dest)
        Path(f"{dest}.sha256").write_text(f"{digest}  {dest.name}\n")
        return {"status": "ok", "kind": "fireflow_db", "file": str(dest),
                "sha256": digest, "bytes": dest.stat().st_size,
                "tables": _tables(dest), "source_name": db.name,
                "store": "external:fireflow/backend/database/reddit_clone.db"}
    except (sqlite3.Error, OSError) as e:
        dest.unlink(missing_ok=True)
        return {"status": "error", "reason": f"{type(e).__name__}: {e}"}


def _restore_fireflow_db(outdir: Path, scratch: Path) -> dict:
    """H66: verify the latest fireflow-set DB snapshot on scratch only."""
    cands = [p for p in outdir.glob("*-fireflow-manifest.json")] \
        if outdir.exists() else []
    if not cands:
        return {"status": "red", "reason": "no fireflow backup manifest"}
    meta = json.loads(max(cands, key=lambda p: p.stat().st_mtime).read_text())
    entry = meta.get("db") or {}
    if entry.get("status") != "ok" or not entry.get("file"):
        return {"status": entry.get("status") or "red",
                "reason": entry.get("reason") or "FireFlow DB snapshot not present"}
    src = Path(entry["file"])
    out = scratch / "fireflow_db" / src.name
    try:
        sidecar = Path(f"{src}.sha256")
        expected = sidecar.read_text().split(" ")[0] if sidecar.exists() else ""
        checksum_ok = src.exists() and bool(expected) and expected == _sha256(src)
        if not checksum_ok:
            return {"status": "fail", "checksum_ok": False,
                    "reason": "DB snapshot missing or checksum mismatch"}
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, out)
        with sqlite3.connect(f"file:{out}?mode=ro", uri=True) as con:
            verdict = con.execute("PRAGMA quick_check").fetchone()[0]
        tables = _tables(out)
        ok = verdict == "ok" and tables == int(entry.get("tables", -1))
        return {"status": "ok" if ok else "fail", "checksum_ok": True,
                "tables": tables, "quick_check": verdict}
    except (OSError, sqlite3.Error, ValueError) as e:
        return {"status": "error", "reason": f"{type(e).__name__}: {e}"}


def _restore_fireflow(entry: dict | None, scratch: Path) -> dict:
    """H50: verify the source archive and extract it on scratch only."""
    if isinstance(entry, dict) and "source" in entry:
        entry = entry.get("source")
    if not entry:
        return {"status": "red", "reason": "no FireFlow source archive in manifest"}
    if entry.get("status") != "ok" or not entry.get("file"):
        return {"status": entry.get("status") or "red",
                "reason": entry.get("reason") or "FireFlow archive not present"}
    src = Path(entry.get("file", ""))
    out = scratch / "fireflow_src"
    try:
        sidecar = Path(f"{src}.sha256")
        expected = sidecar.read_text().split(" ")[0] if sidecar.exists() else ""
        checksum_ok = src.exists() and bool(expected) and expected == _sha256(src)
        if not checksum_ok:
            return {"status": "fail", "checksum_ok": False,
                    "reason": "archive missing or checksum mismatch"}
        with tarfile.open(src, "r:gz") as tar:
            for member in tar.getmembers():
                parts = Path(member.name).parts
                if member.name.startswith("/") or ".." in parts or member.issym():
                    return {"status": "fail", "checksum_ok": True,
                            "reason": f"unsafe archive member: {member.name}"}
            tar.extractall(out)
        files = [p for p in out.rglob("*") if p.is_file()]
        leaked = [p for p in files
                  if p.name in (".pie_operator", ".sender_identity")
                  or p.suffix.lower() in (".db", ".sqlite", ".sqlite3")]
        ok = len(files) == int(entry.get("files", 0)) and not leaked
        return {"status": "ok" if ok else "fail", "checksum_ok": True,
                "files": len(files), "leaked": [p.name for p in leaked]}
    except (OSError, tarfile.TarError, ValueError) as e:
        return {"status": "error", "reason": f"{type(e).__name__}: {e}"}

def _prune(outdir: Path, keep_stamp: str = "") -> list[str]:
    """Keep every snapshot inside KEEP_DAYS, plus one per ISO week up to KEEP_WEEKS."""
    now, keep, seen_weeks, removed = time.time(), [keep_stamp], set(), []
    for f in sorted(outdir.glob("*-manifest.json")):
        age_d = (now - f.stat().st_mtime) / 86400.0
        stamp = f.name.split("-")[0]
        if age_d <= KEEP_DAYS:
            keep.append(stamp)
            continue
        try:
            week = time.strftime("%G-W%V", time.strptime(stamp, "%Y%m%dT%H%M%SZ"))
        except ValueError:
            continue
        if week not in seen_weeks and age_d <= KEEP_WEEKS * 7:
            seen_weeks.add(week)
            keep.append(stamp)
    for f in outdir.iterdir():
        stamp = f.name.split("-")[0]
        if f.is_file() and stamp not in keep and not f.name.startswith(f"{stamp}-manifest"):
            if f.suffix in (".json", ".sha256", ".age", ".gpg", ".db", ".gz"):
                f.unlink(missing_ok=True)
                removed.append(f.name)
    return removed


def backup(outdir: Path, encrypt: bool = False, remote: str | None = None) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    entries, skipped, written, failed = [], [], [], []
    for src in store_paths():
        if not src.exists():
            skipped.append(str(src.name))
            continue
        dest = outdir / f"{stamp}-{_dest_name(src)}"
        try:
            _copy_db(src, dest)
            digest = _sha256(dest)
            Path(f"{dest}.sha256").write_text(f"{digest}  {dest.name}\n")
            entry = {"store": _dest_name(src), "file": str(dest), "sha256": digest,
                     "bytes": dest.stat().st_size, "tables": _tables(dest)}
            if encrypt:
                entry["encryption"] = _encrypt(dest)
            entries.append(entry)
            written.append(dest)
        except (sqlite3.Error, OSError) as e:
            failed.append(f"{src.name}: {type(e).__name__}: {e}")
    fireflow = _fireflow_archive(outdir, stamp, encrypt)
    if fireflow.get("status") == "ok" and Path(fireflow["file"]).exists():
        written.append(Path(fireflow["file"]))
    fireflow_db_result = _fireflow_db_backup(outdir, stamp)
    if fireflow_db_result.get("status") == "ok" \
            and Path(fireflow_db_result["file"]).exists():
        written.append(Path(fireflow_db_result["file"]))
    ff_section = {"status": "ok" if fireflow.get("status") == "ok"
                  and fireflow_db_result.get("status") == "ok" else "red",
                  "source": fireflow, "db": fireflow_db_result}
    ff_manifest = {"stamp": stamp, "ok": ff_section["status"] == "ok",
                   "status": ff_section["status"], "source": fireflow,
                   "db": fireflow_db_result}
    (outdir / f"{stamp}-fireflow-manifest.json").write_text(
        json.dumps(ff_manifest, indent=1))
    workspace = {"status": "error", "reason": "workspace snapshot not attempted"}
    try:  # H60: no-git delta vs previous workspace manifest, in the backup set
        import store_coverage as _sc
        prev = sorted(outdir.glob("*-workspace-manifest.json"))
        baseline = json.loads(prev[-1].read_text()) if prev else None
        workspace = _sc.create_snapshot(pie_root(), outdir, baseline=baseline)
        if workspace.get("status") == "ok":
            written.append(Path(workspace["archive"]))
    except Exception as e:
        workspace = {"status": "error", "reason": f"{type(e).__name__}: {e}"}
    manifest = {"ok": bool(entries) and not failed
                      and fireflow.get("status") != "error"
                      and workspace.get("status") != "error",
                "stamp": stamp, "data_root": str(data_root()),
                "skipped": skipped, "failed": failed, "files": entries,
                "fireflow": fireflow, "fireflow_db": fireflow_db_result,
                "workspace_snapshot": workspace,
                "off_machine": _off_machine(written, remote)}
    manifest["pruned"] = _prune(outdir, stamp)
    (outdir / f"{stamp}-manifest.json").write_text(json.dumps(manifest, indent=1))
    return manifest


def _restore_rel(entry: dict) -> str:
    """Backup store names use '__' as the path separator (see `_dest_name`)."""
    return str(entry.get("store", "")).replace("__", "/")


def _scratch_doctor(scratch: Path) -> dict:
    """H46 A4: run the kernel doctor against the restored scratch copy.

    Skipped (with a reason) when the snapshot does not contain a kernel store:
    a fixture/limited backup must not be reported as a passing kernel restore.
    """
    data = scratch / "data"
    kernel_db = data / "kernel.db"
    if not kernel_db.exists():
        return {"status": "skipped", "reason": "snapshot has no data/kernel.db"}
    try:
        with sqlite3.connect(f"file:{kernel_db}?mode=ro", uri=True) as con:
            names = {r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
    except sqlite3.Error as e:
        return {"status": "error", "reason": f"{type(e).__name__}: {e}"}
    if "semantic_nodes" not in names:
        return {"status": "skipped",
                "reason": "restored kernel.db has no kernel schema (limited snapshot)"}
    base = Path(__file__).resolve().parents[2] / "codebase"
    code = (
        "import json,sys;sys.path.insert(0,'%s');sys.path.insert(0,'%s');"
        "from argu_god.engine import topic_store;"
        "from kernel import doctor;"
        "print(json.dumps(doctor.build_report(topic_store)))"
        % (base, base / "modules")
    )
    env = dict(os.environ, PIE_DATA_ROOT=str(data))
    try:
        out = subprocess.run([sys.executable, "-c", code], capture_output=True,
                             text=True, env=env, timeout=120)
    except (subprocess.SubprocessError, OSError) as e:
        return {"status": "error", "reason": f"{type(e).__name__}: {e}"}
    if out.returncode != 0:
        return {"status": "error",
                "reason": (out.stderr or out.stdout or "doctor failed").strip()[-400:]}
    try:
        report = json.loads(out.stdout)
    except ValueError as e:
        return {"status": "error", "reason": f"unreadable doctor JSON: {e}"}
    issues = list(report.get("issues") or [])
    return {"status": "degraded" if issues else "ok",
            "db_integrity": report.get("db_integrity"),
            "warnings": issues[:20], "warning_count": len(issues)}


def _scratch_ledger_audit(scratch: Path) -> dict:
    """H46 A4: FireFlow ledger audit when a FireFlow checkout resolves.

    Unresolved FireFlow (H66 resolver) is RED with the resolver's reason —
    never a green (or silent-skip) claim about a ledger not read.
    """
    ff = fireflow()
    if ff is None:
        return {"status": "red", "reason": fireflow_status()["reason"]}
    # H66: script lives at backend/scripts/ (the pre-H66 path scripts/ never
    # existed, so this audit silently skipped since H46 — path masked).
    script = ff / "backend" / "scripts" / "ledger_audit.js"
    if not script.exists():
        return {"status": "red",
                "reason": f"no ledger_audit.js under resolved FireFlow {ff}"}
    runner = shutil.which("bun") or shutil.which("node")
    if not runner:
        return {"status": "red", "reason": "no bun/node runtime"}
    try:
        out = subprocess.run([runner, str(script)], capture_output=True, text=True,
                             cwd=str(ff / "backend"), timeout=300)
    except (subprocess.SubprocessError, OSError) as e:
        return {"status": "error", "reason": f"{type(e).__name__}: {e}"}
    return {"status": "ok" if out.returncode == 0 else "fail",
            "rc": out.returncode,
            "detail": (out.stdout or out.stderr).strip()[-400:]}


def restore_drill(outdir: Path) -> dict:
    """Restore into scratch, verify hashes/tables, never touch live data."""
    t0 = time.time()
    manifests = sorted(p for p in outdir.glob("*-manifest.json")
                       if manifest_kind(p.name) == "data")
    if not manifests:
        return {"ok": False, "error": "no data backups found; run without --restore-drill"}
    latest = manifests[-1]
    manifest = json.loads(latest.read_text())
    scratch = Path(tempfile.mkdtemp(prefix="pie_restore_"))
    checks = []
    fireflow = {"status": "skipped", "reason": "not reached"}
    try:
        for entry in manifest["files"]:
            src = Path(entry["file"])
            out = scratch / _restore_rel(entry)
            out.parent.mkdir(parents=True, exist_ok=True)
            ok = {"store": entry["store"], "checksum_ok": False,
                  "restored": False, "tables": None, "error": None}
            try:  # a missing/broken snapshot is a reported failure, never a crash
                expected = Path(f"{src}.sha256").read_text().split(" ")[0]
                ok["checksum_ok"] = src.exists() and expected == _sha256(src)
                if src.exists():
                    shutil.copyfile(src, out)
                    ok["tables"] = _tables(out)
                    ok["restored"] = ok["tables"] == entry.get("tables")
                else:
                    ok["error"] = "snapshot file missing"
            except (OSError, sqlite3.Error, IndexError) as e:
                ok["error"] = f"{type(e).__name__}: {e}"
            checks.append(ok)
        # H46 A4: prove the restored copy is usable, not just byte-identical.
        doctor = _scratch_doctor(scratch)
        ledger = _scratch_ledger_audit(scratch)
        fireflow = _restore_fireflow(manifest.get("fireflow"), scratch)
        fireflow_db_check = _restore_fireflow_db(outdir, scratch)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    checks_ok = all(c["checksum_ok"] and c["restored"] for c in checks)
    # A doctor warning is reported, not fatal to the restore itself; a doctor
    # *error* or a failed ledger audit means the restored copy could not be
    # exercised, so the drill is not green.
    result = {"ok": checks_ok and doctor["status"] != "error"
                    and ledger["status"] != "fail"
                    and fireflow.get("status") not in ("fail", "error")
                    and fireflow_db_check.get("status") not in ("fail", "error"),
              "manifest": latest.name, "at": time.time(),
              "duration_s": round(time.time() - t0, 2),
              "encrypted": any((e.get("encryption") or {}).get("tool")
                               for e in manifest["files"]),
              "checks": checks, "doctor": doctor, "ledger_audit": ledger,
              "fireflow": fireflow, "fireflow_db": fireflow_db_check}
    (outdir / f"{manifest['stamp']}-drill.json").write_text(json.dumps(result, indent=1))
    return result


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir",
                    default=os.environ.get("BACKUP_DIR", str(data_root() / "backups")))
    ap.add_argument("--remote", default=os.environ.get("BACKUP_REMOTE"))
    ap.add_argument("--encrypt", action="store_true")
    ap.add_argument("--restore-drill", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    out = restore_drill(Path(a.outdir)) if a.restore_drill else \
        backup(Path(a.outdir), a.encrypt, a.remote)
    if a.json:
        print(json.dumps(out, indent=1))
    elif a.restore_drill:
        print(f"ok={out.get('ok')} duration={out.get('duration_s')}s "
              f"stores={len(out.get('checks', []))} "
              f"doctor={(out.get('doctor') or {}).get('status')} "
              f"ledger={(out.get('ledger_audit') or {}).get('status')} "
              f"fireflow={(out.get('fireflow') or {}).get('status')}")
    else:
        print(f"ok={out.get('ok')} files={len(out.get('files', []))} "
              f"skipped={out.get('skipped') or 'none'} "
              f"fireflow={(out.get('fireflow') or {}).get('status')} "
              f"off_machine={out.get('off_machine', {}).get('satisfied')}")
    if a.restore_drill and not out.get("ok"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
