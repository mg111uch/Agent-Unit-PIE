"""Report vault disk use, duplicates and oversized raw files (H11).

    conda run -n myenv python scripts/vault/vault_disk_report.py

Raw snapshots are immutable and checksum-verified, so they are not compressed
in place: gzip would change the bytes the manifest hashes. PDFs are already
compressed containers. The report proves there are no duplicate snapshots and
names the files worth reviewing if disk becomes tight.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.store import VaultStore  # noqa: E402

LARGE_BYTES = 2_000_000


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(store: VaultStore) -> Dict[str, Any]:
    manifest = store.manifest()
    sources, by_hash = [], {}
    raw_total = 0
    for entry in manifest.get("sources") or []:
        path = store.root / entry["raw_path"]
        size = path.stat().st_size if path.is_file() else 0
        raw_total += size
        source = {"source_id": entry["source_id"], "bytes": size,
                  "sha256": entry.get("sha256"), "path": entry["raw_path"]}
        sources.append(source)
        by_hash.setdefault(entry.get("sha256"), []).append(entry["source_id"])

    duplicates = {digest: ids for digest, ids in by_hash.items()
                  if digest and len(ids) > 1}
    files = [p for p in store.root.rglob("*") if p.is_file()]
    total = sum(p.stat().st_size for p in files)
    largest = sorted(
        ({"path": str(p.relative_to(store.root)), "bytes": p.stat().st_size}
         for p in files), key=lambda row: row["bytes"], reverse=True)[:10]
    return {
        "version": "vault-disk-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "vault_bytes": total,
        "raw_bytes": raw_total,
        "observation_bytes": total - raw_total,
        "file_count": len(files),
        "source_count": len(sources),
        "sources": sorted(sources, key=lambda s: s["bytes"], reverse=True),
        "duplicate_sha256": duplicates,
        "large_files": [f for f in largest if f["bytes"] >= LARGE_BYTES],
        "largest": largest,
        "compression_note": ("raw bytes are hash-bound; gzip would break "
                             "verify_source, and the PDFs are already "
                             "compressed, so no in-place compression"),
    }


def render(payload: Dict[str, Any]) -> str:
    mb = 1024 * 1024
    lines = ["VAULT DISK REPORT", ""]
    lines.append(f"total {payload['vault_bytes'] / mb:.1f} MB in "
                 f"{payload['file_count']} files | raw "
                 f"{payload['raw_bytes'] / mb:.1f} MB | "
                 f"other {payload['observation_bytes'] / mb:.2f} MB")
    lines.append(f"duplicate snapshots: {len(payload['duplicate_sha256'])}")
    lines += ["", f"{'source':30} {'MB':>8}"]
    for source in payload["sources"]:
        lines.append(f"{source['source_id']:30} "
                     f"{source['bytes'] / mb:>8.2f}")
    if payload["large_files"]:
        lines += ["", f"{'file >2 MB':48} {'MB':>8}"]
        for item in payload["large_files"]:
            lines.append(f"{item['path']:48} {item['bytes'] / mb:>8.2f}")
    lines += ["", payload["compression_note"]]
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default="")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    store = VaultStore(args.root or None)
    payload = run(store)
    path = store.root / "disk_report.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    tmp.replace(path)
    print(json.dumps(payload, indent=1) if args.json else render(payload))
    print(f"\nwritten: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
