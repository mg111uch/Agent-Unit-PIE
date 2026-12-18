"""H67 — fetch UNOOSA objects-launched (via OWID) into the vault DB.

    conda run -n myenv python scripts/sim/earth/h67_space_fetch.py [--offline]

Slug verified live 2026-12-12 (grapher yearly-number-of-objects-launched-
into-outer-space; UNOOSA data, CC BY 4.0 via OWID; coverage 1957-2025).
Writes additive country-year rows for `space_objects_launched` filtered to
country-table ISO codes: org-attributed joint launches (ESA/EU/operators,
no ISO code) and the OWID World aggregate are excluded from country sums
by that filter — world values in the index are sums over countries.
Regenerate the CCI report afterwards with h44_capability_index.py.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.fetchers import base, owid  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402
from modules.simulators.popula_dyn.ext.earth import accounts  # noqa: E402
from modules.simulators.popula_dyn.ext.earth.capability_spec import INDICATORS  # noqa: E402

SPACE_COLUMN = "Annual number of objects launched into outer space"
DEFAULT_STAGING = "/tmp/opencode/vault_fetch"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--staging", default=DEFAULT_STAGING)
    args = ap.parse_args()

    store = VaultStore(ROOT / "data" / "vault")
    db = accounts.db_path()
    if not Path(db).is_file():
        raise SystemExit(f"country accounts missing: {db} (run H19 first)")
    conn = accounts.connect(db)
    codes = {r[0] for r in conn.execute("SELECT code FROM country")}
    result = base.fetch(owid.SPACE_OBJECTS, store, args.staging,
                        offline=args.offline)
    if result.get("status") != "ok" or not result.get("path"):
        print(f"BLOCKED space_objects_launched: "
              f"{result.get('error') or result.get('status')}")
        return 1
    series = {c: years for c, years in
              owid.parse(result["path"], SPACE_COLUMN, key="code").items()
              if c in codes}
    n = accounts.write_series(
        conn, "space_objects_launched", series,
        source_id=result["source_id"], sha256=result.get("sha256"),
        unit=INDICATORS["space_objects_launched"]["unit"],
        definition="UNOOSA annual objects launched, via OWID (CC BY 4.0); "
                   "org/joint-launch entities excluded by ISO-code filter")
    print(f"space_objects_launched: wrote {n} rows for {len(series)} countries "
          f"(source {result['source_id']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
