"""Write or check the frozen-file manifest (H01).

Frozen code: `codebase/modules/digital_twins/` and
`codebase/modules/simulators/popula_dyn/`, except `popula_dyn/ext/` (new SIM
code lives there). New files may be added; existing files may never change.

    conda run -n myenv python scripts/ops/freeze_manifest.py           # rewrite
    conda run -n myenv python scripts/ops/freeze_manifest.py --check   # verify

Updating `system_devpt_reports/sim_twn/frozen_manifest.json` is an explicit,
manual act. Run this script only after the user has approved a real change to
frozen code.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, Optional

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = (ROOT / "system_devpt_reports" / "sim_twn"
                    / "frozen_manifest.json")
AUDIT_LOG = ROOT / "system_devpt_reports" / "sim_twn" / "freeze_audit.json"
ROOTS = (
    "codebase/modules/digital_twins",
    "codebase/modules/simulators/popula_dyn",
)
EXCLUDE_DIRS = {"__pycache__", "ext"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo"}
ALGORITHM = "sha256"


def _excluded(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    if any(part in EXCLUDE_DIRS for part in rel.parts[:-1]):
        return True
    return path.suffix in EXCLUDE_SUFFIXES


def iter_frozen_files() -> Iterable[Path]:
    for rel_root in ROOTS:
        base = ROOT / rel_root
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_file() and not _excluded(path):
                yield path


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest() -> dict:
    files: Dict[str, str] = {}
    for path in iter_frozen_files():
        files[path.relative_to(ROOT).as_posix()] = file_hash(path)
    return {
        "note": "Frozen TWN/SIM code. Updating this file is manual; see H01.",
        "algorithm": ALGORITHM,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "roots": list(ROOTS),
        "exclude": sorted(EXCLUDE_DIRS) + sorted(EXCLUDE_SUFFIXES),
        "files": files,
    }


def check(manifest: Optional[dict] = None) -> Dict[str, list]:
    """Return `{changed, missing, extra}` relative to a manifest."""
    current = (manifest or json.loads(DEFAULT_MANIFEST.read_text()))["files"]
    on_disk = build_manifest()["files"]
    changed = sorted(k for k in current.keys() & on_disk.keys()
                     if current[k] != on_disk[k])
    missing = sorted(current.keys() - on_disk.keys())
    extra = sorted(on_disk.keys() - current.keys())
    return {"changed": changed, "missing": missing, "extra": extra}


def main(argv: Optional[list] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="verify hashes instead of rewriting the manifest")
    ap.add_argument("--out", default=str(DEFAULT_MANIFEST))
    ap.add_argument("--approver", default="",
                    help="human who approved this baseline change (required on rewrite)")
    ap.add_argument("--reason", default="", help="why the baseline changed")
    ap.add_argument("--audit", default=str(AUDIT_LOG))
    args = ap.parse_args(argv)

    if args.check:
        if not DEFAULT_MANIFEST.is_file():
            print(f"missing manifest: {DEFAULT_MANIFEST}", file=sys.stderr)
            return 2
        diff = check()
        if diff["changed"] or diff["missing"]:
            for key in ("changed", "missing"):
                for path in diff[key]:
                    print(f"{key}: {path}", file=sys.stderr)
            return 1
        for path in diff["extra"]:
            print(f"note: new (allowed extension): {path}", file=sys.stderr)
        print(f"frozen manifest OK ({len(build_manifest()['files'])} files)")
        return 0

    if not args.approver:
        print("refusing to rewrite without --approver (freeze edits need human approval)",
              file=sys.stderr)
        return 2
    out = Path(args.out)
    prev = json.loads(out.read_text())["files"] if out.is_file() else {}
    payload = build_manifest()
    changed = sorted(k for k in prev.keys() & payload["files"].keys()
                     if prev[k] != payload["files"][k])
    added = sorted(payload["files"].keys() - prev.keys())
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    _append_audit(Path(args.audit), payload["generated_at"], args.approver,
                  args.reason, changed, added)
    print(f"wrote {out} ({len(payload['files'])} files; "
          f"{len(changed)} re-baselined, {len(added)} new)")
    return 0


def _append_audit(path: Path, at: str, approver: str, reason: str,
                  changed: list, added: list) -> None:
    data = {"schema": "freeze_audit/1", "entries": []}
    if path.is_file():
        try:
            data = json.loads(path.read_text())
        except ValueError:
            pass
    data.setdefault("entries", []).append({
        "at": at, "action": "rebaseline", "approver": approver,
        "reason": reason or "UNSPECIFIED", "changed": changed, "added": added})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
