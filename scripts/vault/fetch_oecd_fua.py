"""Fetch the OECD FUA economy table into the vault (H27).

    conda run -n myenv python scripts/vault/fetch_oecd_fua.py
    conda run -n myenv python scripts/vault/fetch_oecd_fua.py --offline

Registers `oecd_fua_economy` in the vault manifest, then writes
`data/reports/oecd_fua.json` with the fetch result and a coverage summary
(FUAs, years, measures, PPP-GDP rows). The H24 city layer is not rebuilt here:
H27 does not touch it, so its `oecd_metro_areas` row stays stale until a later
handout decides whether to use this table.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.fetchers import oecd_fua  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402

STAGING = Path("/tmp/opencode/vault_fetch")
REPORT = ROOT / "data" / "reports" / "oecd_fua.json"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    store = VaultStore()
    result = oecd_fua.fetch(store, STAGING, offline=args.offline)
    print("fetch:", {k: result.get(k) for k in
                     ("status", "sha256", "bytes", "error")})
    if result.get("status") not in ("ok", "checksum_mismatch"):
        return 1

    doc = oecd_fua.parse(result["path"])
    report = {
        "version": "h27-v1", "source_id": oecd_fua.SPEC.source_id,
        "url": oecd_fua.SPEC.url, "license": oecd_fua.SPEC.license,
        "fetch": {k: result.get(k) for k in
                  ("status", "sha256", "bytes", "retrieved_at", "http_status")},
        "coverage": {"n": doc["n"], "n_areas": doc["n_areas"],
                     "years": doc["years"], "measures": doc["measures"],
                     "gdp_ppp_rows": doc["gdp_ppp_rows"],
                     "gdp_ppp_areas": doc["gdp_ppp_areas"]},
        "unit": doc["unit"], "note": doc["note"],
        "supersedes": ("the H24 `oecd_metro_areas` blocked row for city output; "
                       "city_layer.json is unchanged by this script"),
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=1) + "\n")
    print("coverage:", report["coverage"])
    print("written:", REPORT.relative_to(ROOT))
    if args.json:
        print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
