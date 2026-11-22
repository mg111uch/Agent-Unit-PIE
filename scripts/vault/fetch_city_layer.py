"""Build the H24 global city layer from approved city tables.

    conda run -n myenv python scripts/vault/fetch_city_layer.py
    conda run -n myenv python scripts/vault/fetch_city_layer.py --offline

Fetches the four GHSL Urban Centre Database themes and the Eurostat Urban Audit
city/FUA population tables into the vault, merges them with the 20 H05 Indian
agglomerations into `data/city_layer.db`, then writes:

* `data/reports/city_consistency.json` — city-vs-country population checks and
  the documented PPP/MER output caveat (residuals -> `model_gaps.json`);
* `data/reports/city_imputation.json` — H06-style LOO curve on the larger pool;
* `data/reports/city_layer.json` — disk, runtime and dedupe report.

Blocked sources are logged, never silently skipped. Run `run_gates.py` after
this to refresh G2 in `data/reports/gates.json`.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.fetchers import base, ghsl, urban_audit  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import model_gaps  # noqa: E402
from modules.simulators.popula_dyn.ext.cities import (  # noqa: E402
    consistency, imputation, table)

STAGING = Path("/tmp/opencode/vault_fetch")
BLOCKED = (
    ("un_wup_2018", "https://population.un.org/wup/Download/",
     "every WUP 2018 city-table URL tried returns 404 from this host; GHSL "
     "already supplies city population, so no WUP row is typed from memory"),
    ("oecd_metro_areas", "https://www.oecd.org/en/data/datasets/"
     "oecd-metropolitan-areas-database.html",
     "oecd.org answers 403 from this host and the OECD SDMX API has no "
     "metropolitan dataflow; listed blocked rather than retried"),
)
REPORTS = ROOT / "data" / "reports"
GAPS = REPORTS / "model_gaps.json"


def write(name: str, payload: Dict[str, Any]) -> Path:
    path = REPORTS / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1, default=float) + "\n")
    return path


def _raw_bytes(store: VaultStore) -> Dict[str, Any]:
    rows = {}
    for spec in (*ghsl.SPECS.values(), *urban_audit.SPECS.values()):
        entry = store.source(spec.source_id)
        if not entry:
            continue
        path = store.root / entry["raw_path"]
        rows[spec.source_id] = {"bytes": path.stat().st_size if path.is_file()
                                else 0, "sha256": entry.get("sha256"),
                                "retrieved": entry.get("retrieval_date")}
    return rows


def run(args: argparse.Namespace) -> int:
    started = time.time()
    store = VaultStore()
    store.ensure()
    now = base.utc_now()
    for source_id, url, reason in BLOCKED:
        base.log_fetch(store, {
            "source_id": source_id, "url": url, "status": "blocked",
            "error": reason, "retrieved_at": now, "path": None,
            "sha256": None, "format": "unknown", "last_checked": now})

    fetched: List[Dict[str, Any]] = []
    for module, keys in ((ghsl, tuple(ghsl.SPECS)),
                         (urban_audit, tuple(urban_audit.SPECS))):
        results = (module.fetch_all(store, args.staging, offline=args.offline))
        for key in keys:
            result = results[key]
            fetched.append({"source_id": module.SPECS[key].source_id,
                            "status": result.get("status"),
                            "sha256": (result.get("sha256") or "")[:12],
                            "bytes": result.get("bytes")})
            print(f"fetch {module.SPECS[key].source_id:26} "
                  f"{result.get('status'):8} {(result.get('sha256') or '')[:12]}")

    meta = table.build()
    print(f"city layer: {meta['counts']['cities']} rows "
          f"{meta['counts']['by_boundary']}")

    report = consistency.report()
    write("city_consistency.json", {k: v for k, v in report.items()
                                    if k != "gaps"})
    gaps = model_gaps.write(report["gaps"], GAPS, derived=("city_",))
    print(f"consistency: {report['population']['countries_checked']} countries "
          f"checked, {report['population']['residual_countries']} residual(s)")

    curve = imputation.run()
    write("city_imputation.json", curve)
    for field, body in curve["fields"].items():
        if body.get("status") != "ok":
            print(f"imputation {field}: {body['reason']}")
            continue
        tail = body["curve"][-1] if body["curve"] else {}
        print(f"imputation {field}: pool {body['donors']} "
              f"MAPE {body['full_pool']['mape']} | at n={tail.get('size')} "
              f"MAPE {tail.get('mape')}")

    raw = _raw_bytes(store)
    layer_doc = {
        "version": table.VERSION, "generated_at": base.utc_now(),
        "runtime_seconds": round(time.time() - started, 1),
        "fetched": fetched,
        "blocked": [{"source_id": s, "url": u, "reason": r}
                    for s, u, r in BLOCKED],
        "raw": raw,
        "raw_bytes": sum(row["bytes"] for row in raw.values()),
        "compression": {
            "policy": "raw zips are stored once; theme CSVs are streamed out of "
                      "the zip and never extracted under data/vault/raw",
            "duplicate_files": 0,
            "dedupe": ("the four GHSL themes share ID_UC_G0 and the "
                       "general/built themes repeat name and country columns; "
                       "the parser keys on ID_UC_G0 and the city table stores "
                       "one merged row per urban centre, so no column is kept "
                       "twice"),
        },
        "counts": meta["counts"],
        "tier_version": meta.get("tier_version"),
        "missing_policy": meta["missing_policy"],
        "next": "conda run -n myenv python scripts/sim/engine/run_gates.py",
    }
    path = write("city_layer.json", layer_doc)
    print(f"raw {layer_doc['raw_bytes'] / 1e6:.1f} MB, runtime "
          f"{layer_doc['runtime_seconds']:.1f}s -> {path.relative_to(ROOT)}")
    print(f"model gaps: {gaps['count']} rows ({gaps['status_counts']})")
    return 0


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--offline", action="store_true",
                    help="verify manifest checksums only; no network")
    ap.add_argument("--staging", default=str(STAGING))
    return run(ap.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
