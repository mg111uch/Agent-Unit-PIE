"""H68 — fetch the gate data-gap series through the vault framework.

    conda run -n myenv python scripts/sim/earth/h68_data_fetch.py [--offline]

1. PA.NUS.PPP (WDI, already-approved source) -> `ppp_conversion_factor`
   rows in country_accounts.db for country-table codes.
2. WPP2024 population by 5-year age/sex (UN, CC BY 3.0 IGO; same release
   family as the held compact drop) -> vault raw + derived cohort band
   shares for 1990/2019 at data/vault/raw/wpp_2024/age_shares_1990_2019.json.
3. OWID fossil fuel price index -> vault raw + manifest only (REVIEW-held
   candidate energy price; no declared conversion, no gate use in H68).

Every fetch goes through base.fetch (manifest id + sha256 + retrieval
date). Nothing is imputed; a blocked source is reported, never guessed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.fetchers import base, owid, world_bank, wpp  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402
from modules.simulators.popula_dyn.ext.earth import accounts  # noqa: E402

DEFAULT_STAGING = "/tmp/opencode/vault_fetch"
PPP_UNIT = "LCU per international $ (PPP conversion factor, GDP)"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--staging", default=DEFAULT_STAGING)
    args = ap.parse_args()

    store = VaultStore(ROOT / "data" / "vault")
    db = accounts.db_path()
    conn = accounts.connect(db)
    codes = {r[0] for r in conn.execute("SELECT code FROM country")}
    report: dict = {}

    # 1) PPP conversion factor (WDI approved source).
    result = world_bank.fetch(store, args.staging, "PA.NUS.PPP",
                              offline=args.offline)
    if result.get("status") == "ok" and result.get("path"):
        data = world_bank.parse(result["path"])
        series = {c: v["years"] for c, v in data["rows"].items() if c in codes}
        n = accounts.write_series(
            conn, "ppp_conversion_factor", series,
            source_id=result["source_id"], sha256=result.get("sha256"),
            unit=PPP_UNIT,
            definition="WDI PA.NUS.PPP: PPP conversion factor, GDP "
                       "(LCU per international $), as published")
        report["ppp_conversion_factor"] = {"rows": n, "countries": len(series),
                                           "source_id": result["source_id"]}
    else:
        report["ppp_conversion_factor"] = {
            "blocked": result.get("error") or result.get("status")}

    # 2) WPP age/sex distribution -> derived cohort band shares.
    result = base.fetch(wpp.WPP_AGE5, store, args.staging, offline=args.offline)
    if result.get("status") == "ok" and result.get("path"):
        shares = wpp.age_band_shares(result["path"], years=(1990, 2019))
        derived = {"source_id": result["source_id"],
                   "sha256": result.get("sha256"),
                   "retrieved_at": result.get("retrieved_at"),
                   "bands": ["0-14", "15-64", "65+"],
                   "shares": {c: {str(y): v for y, v in by.items()}
                              for c, by in sorted(shares.items())}}
        out = ROOT / "data" / "vault" / "raw" / "wpp_2024" \
            / "age_shares_1990_2019.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(derived, indent=1, sort_keys=True) + "\n")
        report["wpp_age5"] = {"countries": len(shares),
                              "source_id": result["source_id"],
                              "derived": str(out.relative_to(ROOT))}
    else:
        report["wpp_age5"] = {
            "blocked": result.get("error") or result.get("status")}

    # 3) Fossil fuel price index candidate (vault-held, REVIEW; no gate use).
    result = base.fetch(owid.FOSSIL_FUEL_PRICE_INDEX, store, args.staging,
                        offline=args.offline)
    report["fossil_fuel_price_index"] = (
        {"source_id": result.get("source_id"), "status": result.get("status")}
        if result.get("status") == "ok"
        else {"blocked": result.get("error") or result.get("status")})

    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
