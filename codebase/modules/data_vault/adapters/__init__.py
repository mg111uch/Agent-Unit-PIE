"""FireFlow -> vault adapters (H16).

Read-only exports in, sample-scope vault rows out. No HTTP client, no SQL
against FireFlow tables, no secret files. Both adapters accept either a path to
an exported JSON document or an already-parsed mapping.

Tier rules come from `system_devpt_reports/sim_twn/integration/CONTRACT.md`
(approved 2026-11-14, §3/§4).
"""
from modules.data_vault.adapters.ff_industrial_ingest import (  # noqa: F401
    aggregate_businesses,
    ingest_business_export,
)
from modules.data_vault.adapters.ff_sensor_ingest import (  # noqa: F401
    ingest_sensor_export,
    observation_tier,
)

__all__ = ["aggregate_businesses", "ingest_business_export",
           "ingest_sensor_export", "observation_tier"]
