# Manual data drops (H27)

Some sources cannot be fetched from this host. For those, put the export in
`data/vault/inbox/` and run the ingester; it checks the file and registers a
checksummed snapshot. Nothing in a drop is executed, and no observation is
appended: ingest stops at the raw vault.

```bash
conda run -n myenv python scripts/vault_ingest_manual.py --dry-run   # classify only
conda run -n myenv python scripts/vault_ingest_manual.py             # register
```

Report: `data/reports/manual_drop.json`.

## Expected files

| `source_id` | Source | Format | Must contain |
|---|---|---|---|
| `unep_mfa` | UNEP IRP Global Material Flows | CSV (wide) | `Country`, `Category`, `Flow name`, `Flow code`, `Flow unit`, one column per year (1970–2019). `DE` = domestic extraction, `DMC` = domestic material consumption |
| `wpp_2024` | UN World Population Prospects 2024 | XLSX or CSV | header row with `ISO3 Alpha-code`, `Variant`, `Year`, population, fertility, mortality and net migration columns |
| `oecd_fua_economy` | OECD FUA economy | CSV | `REF_AREA`, `MEASURE`, `TIME_PERIOD`, `OBS_VALUE` (normally fetched; a manual export is accepted) |
| MRIO *(optional)* | any multi-regional input–output table | CSV | not ingested yet — a country × sector flow table or a material-footprint table; list it as `mrio` and it stays `blocked` until a parser exists |

Age structure is **not** in the WPP compact indicators workbook; it is a
separate table. A drop that only carries the indicators is reported with
`age_structure = false`, not treated as the full demographic package.

## Sidecar metadata

Add `<file>.meta.json` next to the file to state its origin and licence:

```json
{
 "source_id": "wpp_2024",
 "url": "https://population.un.org/wpp/downloads",
 "license": "CC BY 3.0 IGO",
 "retrieved": "2026-11-23",
 "notes": "WPP2024 demographic indicators, compact file"
}
```

Without a sidecar the provider page is recorded as `url` and the licence stays
`null` with `manual_meta.license_status = "unconfirmed"`. The ingester never
invents a licence.

## What the validator refuses

- files under 1 KB, empty files;
- HTML/XML pages, PDFs and plain zip archives (an exporter often saves an error
  page with the expected filename);
- an export missing a required column;
- fewer rows than the drop's minimum (1,000 for all three current drops);
- anything no `Drop` matches — reported as `unclassified` and left out of the
  manifest.

Statuses are per file: `valid` (and registered), `invalid` (reason recorded),
`unclassified`. One bad file never stops the others, and the CLI exits 0 with
the counts; read `data/reports/manual_drop.json` before using a source.

## Current inbox (2026-11-24)

| File | Registered as | Result |
|---|---|---|
| `global-material-flows-database.csv` | `unep_mfa` | 17,094 rows, 231 countries, 9 flows (`DE`, `DMC`, `DMI`, `EXP`, `IMP`, `PTB`, `RMC`, `RME_EXP`, `RME_IMP`), 1970–2019, tonnes |
| `WPP2024_GEN_F01_DEMOGRAPHIC_INDICATORS_COMPACT.xlsx` | `wpp_2024` | 21,983 rows, 65 columns, header row 17, sheets `Estimates`/`Medium variant`/`NOTES`; no age structure |
| OECD FUA economy | `oecd_fua_economy` | fetched by `scripts/vault/fetch_oecd_fua.py`, not dropped |
| MRIO | — | absent, so any MRIO-dependent task stays `blocked` |

Both manual entries have `manual = true`, a sha256 and a retrieval date, and
`license_status = "unconfirmed"` until a sidecar or the user supplies the
licence note.
