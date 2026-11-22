"""FireFlow export -> vault ingest CLI (H16).

    conda run -n myenv python scripts/vault/ff_ingest.py --kind sensor --export FILE
    conda run -n myenv python scripts/vault/ff_ingest.py --kind business --export FILE --json

No network and no FireFlow database access: the export file is the transport.
A missing file is reported as blocked, never treated as zero rows.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.adapters import (  # noqa: E402
    ff_industrial_ingest, ff_sensor_ingest)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=("sensor", "business"), default="sensor")
    ap.add_argument("--export", default="")
    ap.add_argument("--city", default="kanpur_ua")
    ap.add_argument("--region", default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    module = ff_sensor_ingest if args.kind == "sensor" else ff_industrial_ingest
    path = Path(args.export) if args.export else module.default_export_path()
    if not path.is_file():
        out = {"blocked": True, "kind": args.kind, "export": str(path),
               "reason": "export file not found; provide --export",
               "rows_written": 0}
        print(json.dumps(out, indent=1) if args.json else
              f"BLOCKED {args.kind}: export not found at {path}")
        return 0
    if args.kind == "sensor":
        report = ff_sensor_ingest.ingest_sensor_export(
            path, city_id=args.city, region=args.region)
    else:
        report = ff_industrial_ingest.ingest_business_export(
            path, city_id=args.city, region=args.region)
    report["blocked"] = False
    if args.json:
        print(json.dumps(report, indent=1, default=str))
    else:
        print(f"{report['label']} {args.kind} ingest -> {args.city}")
        print(f"written={report['written']} duplicates={report['duplicates']} "
              f"coverage={report['coverage']}")
        print("sample rows never anchor (CONTRACT §4)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
