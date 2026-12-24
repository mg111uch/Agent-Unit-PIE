# HDE — schema-first YAML-surface format

A compact, human-readable encoding of a JSON object for LLM/agent consumption,
delivered as `.yaml` (same surface as `system_devpt_reports/HDE.yaml`).
Declare each table's fields once, then write rows as bare values. Lossless for
the supported shape (`encode`/`decode` in `codebase/agent_core/server/hde.py`).

## Grammar

```text
@meta:
  <key>: <JSON scalar or inline JSON>     # scalars, dicts, lists
@schema:
  <section>: [<field>, ...]              # one entry per table
  __keys__.<group>: [<field>, ...]        # key fields of a nested group
<section>:
  <csv row>                              # every cell is a JSON scalar
<group>:
  <csv key>:
    <sub-section>:
      <csv row>
```

- Indentation is two spaces per level.
- Every cell is serialized as a JSON scalar (`"text"`, `12.5`, `true`, `null`)
  and rows use CSV quoting, so commas, quotes and unicode round-trip exactly.
- Tables are lists of flat objects with **identical keys in every row**
  (strict: ragged rows raise).
- A nested group is a list of objects where some fields are lists of flat
  objects; non-list fields form the entry key, list fields become sub-sections.
- Numbers are not typed beyond JSON: `1` stays an int, `1.0` a float.

## Example

```text
@meta:
  universe: "n500"
@schema:
  trades: ["symbol", "pnl"]
  steps.triggered: ["symbol", "target_pct"]
  __keys__.steps: ["session", "date"]
trades:
  "BHEL", -608
steps:
  121,"2020-06-29":
    triggered:
      "AAVAS", 18.6
```

Decodes to `{"universe": "n500", "trades": [{"symbol": "BHEL", "pnl": -608}],
"steps": [{"session": 121, "date": "2020-06-29",
"triggered": [{"symbol": "AAVAS", "target_pct": 18.6}]}]}`.

## When to use it

Best for token-efficient uniform tables (trades, per-session candidate rows).
For universal interchange keep JSON; for a standard tool-supported compact
format use TOON (`toon-format`).
