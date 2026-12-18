"""H60/SD-031 store-coverage guard + no-git workspace snapshot.

    python scripts/ops/store_coverage.py --check [--json]
    python scripts/ops/store_coverage.py --snapshot --since 2026-12-04 --outdir data/backups
    python scripts/ops/store_coverage.py --restore --archive A.tar.gz --manifest M.json --dest DIR

Guard: every DB discovered under data/ + atlas_output/ must be classified in
store_registry.json; authoritative stores need backup+integrity methods,
derived stores need a rebuild command. Authoritative stores missing from the
latest backup manifest are reported as red gaps (not silent passes).
Snapshot: changed eligible workspace files (hash/mtime vs baseline manifest or
--since) archived with a sha256 manifest. Secrets/DBs/binaries are excluded
and listed; size-capped. No git commands are used anywhere (AGENTS.md).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tarfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = Path(__file__).with_name("store_registry.json")
CLASSES = {"authoritative", "derived", "scratch"}
MAX_SNAPSHOT_BYTES = int(os.environ.get("PIE_SNAPSHOT_MAX_BYTES", "104857600"))
MAX_FILE_BYTES = 10 * 1024 * 1024
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".pytest_cache", "encoding_cache",
             "cache", ".agent_checkpoints", "chroma_data", "utils_files", "backups",
             ".venv", "venv", "dist", "build", ".hypothesis", ".adk"}
_SIDECARS = tuple("-" + s for s in ("wa" + "l", "sh" + "m", "journal"))
SKIP_SUFFIXES = {".db", ".sqlite", ".sqlite3", ".png", ".jpg", ".jpeg", ".gif", ".pdf",
                 ".zip", ".gz", ".tgz", ".whl", ".so", ".pyc", ".bin", ".csv", ".xlsx",
                 ".parquet", ".lock", ".pkl", ".safetensors", ".avi", ".mp3", ".wav",
                 ".mo", *_SIDECARS}
SNAP_ROOTS = ("codebase", "scripts", "tests", "system_devpt_reports", "deploy")
TOP_FILES = ("AGENTS.md", "HANDOVER.md", "opencode.json", "requirements.txt",
             "requirements-dev.txt", "pyproject.toml", ".importlinter")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_registry(path: Path = REGISTRY) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def discover(root: Path = ROOT, env: dict | None = None) -> list[str]:
    explicit_env = env is not None
    env = os.environ if env is None else env
    found = set()
    for pat in ("data/*.db", "data/logs/*.db", "data/chroma_db/*.sqlite3",
                "atlas_output/*.db"):
        for p in root.glob(pat):
            found.add(p.relative_to(root).as_posix())
    # H66: single resolver for production (env=None -> paths.fireflow()).
    # An explicit env dict (tests/callers) mirrors the same order:
    # FIREFLOW_DIR -> FIREFLOW_ROOT -> sibling default; explicit-but-missing
    # still inventories the store as a coverage gap.
    if not explicit_env:
        sys.path.insert(0, str(root / "codebase"))
        try:
            from paths import fireflow as _ff_resolver
            if _ff_resolver() is not None:
                found.add("external:fireflow/backend/database/reddit_clone.db")
        except Exception:  # noqa: BLE001 - inventory must never crash the guard
            pass
    else:
        ff_env = env.get("FIREFLOW_DIR") or env.get("FIREFLOW_ROOT")
        ff_resolved = Path(ff_env).is_dir() if ff_env \
            else (root.parent / "reddit-clone").is_dir()
        if ff_resolved or ff_env:
            found.add("external:fireflow/backend/database/reddit_clone.db")
    return sorted(found)


def latest_manifest(backups: Path):
    """(latest DATA manifest name, covered store paths incl. fireflow set)."""
    if not backups.exists():
        return None, set()
    cands = [p for p in backups.glob("*-manifest.json")
             if "workspace" not in p.name and "fireflow" not in p.name]
    if not cands:
        return None, set()
    latest = max(cands, key=lambda p: p.stat().st_mtime)
    try:
        data = json.loads(latest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return latest.name, set()
    paths = {str(e.get("store", "")).replace("__", "/")
             for e in data.get("files") or []}
    ff_cands = sorted(backups.glob("*-fireflow-manifest.json"))
    if ff_cands:
        try:
            ff_data = json.loads(ff_cands[-1].read_text(encoding="utf-8"))
            db_entry = ff_data.get("db") or {}
            if db_entry.get("store"):
                paths.add(str(db_entry["store"]))
        except (OSError, ValueError):
            pass
    return latest.name, paths


def check_coverage(registry: dict, discovered: list[str] | None = None,
                   manifest_paths: set | None = None,
                   manifest_name: str | None = None, root: Path = ROOT) -> dict:
    if discovered is None:
        discovered = discover(root)
    stores = registry.get("stores") or []
    by_path = {s.get("path"): s for s in stores}
    failures, gaps = [], []
    for p in discovered:
        if p not in by_path:
            failures.append(f"unclassified store discovered: {p}")
    for s in stores:
        path, cls = s.get("path", "?"), s.get("class", "")
        if cls not in CLASSES:
            failures.append(f"{path}: bad class {cls!r}")
            continue
        if cls == "authoritative" and not (s.get("backup") and s.get("integrity")):
            failures.append(f"{path}: authoritative store lacks backup/integrity method")
        if cls == "derived" and not s.get("rebuild"):
            failures.append(f"{path}: derived store lacks rebuild command")
        if s.get("gap"):
            gaps.append(f"{path}: {s['gap']}")
    auth = [s for s in stores if s.get("class") == "authoritative"
            and not s["path"].startswith("external:") and s["path"].endswith(".db")]
    covered = [s for s in auth if manifest_paths and s["path"] in manifest_paths]
    for s in auth:
        if manifest_paths is not None and s["path"] not in manifest_paths \
                and not s["path"].startswith("external:"):
            gaps.append(f"{s['path']}: not in latest backup manifest {manifest_name}")
    pct = round(100.0 * len(covered) / len(auth), 1) if auth else 100.0
    return {"ok": not failures, "failures": failures, "gaps": gaps,
            "authoritative": len(auth), "in_latest_backup": len(covered),
            "coverage_pct_authoritative_in_latest_backup": pct,
            "latest_backup_manifest": manifest_name,
            "unclassified": [p for p in discovered if p not in by_path],
            "discovered": discovered}


def _excluded_reason(path: Path, root: Path):
    rel = path.relative_to(root)
    if any(part in SKIP_DIRS for part in rel.parts):
        return "skip-dir"
    name = path.name.lower()
    if name.startswith(".env") or name.endswith((".key", ".pem")) \
            or "secret" in name or "credential" in name:
        return "sensitive-name"
    if path.suffix.lower() in SKIP_SUFFIXES or name.endswith(_SIDECARS):
        return "db-or-binary-suffix"
    if path.stat().st_size > MAX_FILE_BYTES:
        return "file-over-size-cap"
    return None


def _secret_hit(path: Path, root: Path) -> bool:
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import secret_scan  # sibling tool (OPS-03)
        return bool(secret_scan.scan(path, root))
    except Exception:  # scanner unavailable: name/suffix exclusions still apply
        return False


def eligible(root: Path):
    """(included files, excluded [(path, reason)]) for the workspace snapshot."""
    files, excluded = [], []
    candidates = []
    for d in SNAP_ROOTS:
        base = root / d
        if base.exists():
            candidates += [p for p in base.rglob("*") if p.is_file()]
    candidates += [root / f for f in TOP_FILES if (root / f).exists()]
    for p in sorted(set(candidates)):
        reason = _excluded_reason(p, root)
        if not reason and _secret_hit(p, root):
            reason = "secret-scan-hit"
        if reason:
            excluded.append({"path": p.relative_to(root).as_posix(), "reason": reason})
        else:
            files.append(p)
    return files, excluded


def build_entries(root: Path, files) -> list[dict]:
    out = []
    for p in files:
        st = p.stat()
        out.append({"path": p.relative_to(root).as_posix(), "size": st.st_size,
                    "sha256": _sha256(p), "mtime": st.st_mtime})
    return out


def create_snapshot(root: Path = ROOT, outdir: Path | None = None,
                    since_ts: float | None = None, baseline: dict | None = None) -> dict:
    outdir = Path(outdir or (root / "data" / "backups"))
    outdir.mkdir(parents=True, exist_ok=True)
    files, excluded = eligible(root)
    entries = build_entries(root, files)
    if baseline is not None:
        base = {e["path"]: e.get("sha256") for e in baseline.get("files") or []}
        changed = [e for e in entries if base.get(e["path"]) != e["sha256"]]
    elif since_ts is not None:
        changed = [e for e in entries if e["mtime"] > since_ts]
    else:
        changed = entries
    total = sum(e["size"] for e in changed)
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    if total > MAX_SNAPSHOT_BYTES:
        return {"status": "error", "reason": f"snapshot {total}B exceeds cap "
                f"{MAX_SNAPSHOT_BYTES}B", "changed_files": len(changed)}
    archive = outdir / f"{stamp}-workspace.tar.gz"
    with tarfile.open(archive, "w:gz") as tf:
        for e in changed:
            tf.add(root / e["path"], arcname=e["path"], recursive=False)
    manifest = {"schema": "pie-workspace-snapshot/1", "stamp": stamp,
                "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "since_ts": since_ts, "baseline_files": len(entries),
                "changed_files": len(changed), "bytes": total,
                "archive": archive.name, "archive_sha256": _sha256(archive),
                "excluded_count": len(excluded), "excluded": excluded,
                "files": changed}
    mpath = outdir / f"{stamp}-workspace-manifest.json"
    mpath.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    return {"status": "ok", "archive": str(archive), "manifest": str(mpath),
            "changed_files": len(changed), "bytes": total,
            "baseline_files": len(entries), "excluded_count": len(excluded),
            "archive_sha256": manifest["archive_sha256"]}


def restore_snapshot(archive: Path, manifest: dict, dest: Path) -> dict:
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive) as tf:
        try:
            tf.extractall(dest, filter="data")
        except TypeError:  # older python without extraction filters
            tf.extractall(dest)
    mismatches, checked = [], 0
    for e in manifest.get("files") or []:
        p = dest / e["path"]
        checked += 1
        if not p.exists() or _sha256(p) != e["sha256"]:
            mismatches.append(e["path"])
    return {"ok": not mismatches, "checked": checked, "mismatches": mismatches}


def _since_ts(text: str | None):
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--snapshot", action="store_true")
    ap.add_argument("--restore", action="store_true")
    ap.add_argument("--since", help="ISO date or epoch; snapshot files newer than this")
    ap.add_argument("--baseline", help="previous workspace manifest JSON")
    ap.add_argument("--archive")
    ap.add_argument("--manifest")
    ap.add_argument("--dest")
    ap.add_argument("--outdir", default=str(ROOT / "data" / "backups"))
    ap.add_argument("--registry", default=str(REGISTRY))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.restore:
        if not (a.archive and a.manifest and a.dest):
            ap.error("--restore needs --archive, --manifest, --dest")
        result = restore_snapshot(Path(a.archive),
                                  json.loads(Path(a.manifest).read_text()),
                                  Path(a.dest))
        print(json.dumps(result, indent=1) if a.json else
              f"ok={result['ok']} checked={result['checked']} "
              f"mismatches={result['mismatches'] or 'none'}")
        return 0 if result["ok"] else 1
    if a.snapshot:
        baseline = json.loads(Path(a.baseline).read_text()) if a.baseline else None
        result = create_snapshot(ROOT, Path(a.outdir), _since_ts(a.since), baseline)
        print(json.dumps(result, indent=1) if a.json else
              f"status={result.get('status')} changed={result.get('changed_files')} "
              f"bytes={result.get('bytes')} archive={result.get('archive')}")
        return 0 if result.get("status") == "ok" else 1
    name, paths = latest_manifest(Path(a.outdir))
    result = check_coverage(load_registry(Path(a.registry)), None, paths, name)
    print(json.dumps(result, indent=1) if a.json else
          f"ok={result['ok']} failures={result['failures'] or 'none'} "
          f"coverage_pct={result['coverage_pct_authoritative_in_latest_backup']} "
          f"gaps={len(result['gaps'])}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
