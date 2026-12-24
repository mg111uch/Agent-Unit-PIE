# pattern_timeline.json — usage

`data/pattern_timeline.json` (117 MB at last generation) is a plain-text
JSON file, **not** a database: one JSON array of pattern events
(288,151 at last count over all 3,512 DB symbols, date span
2020-01-02 → 2026-12-18). Each event object carries:

`symbol · pattern (P1–P5) · state (forming/triggered) · date ·
from_date/to_date (visibility window) · close · invalidation · target ·
level (breakout reference, null for P4/P5) · target_pct · rs_pct20 ·
weekly_pass · quality_score`, and for triggered events since Filter
v2: `filter_verdict (PASS/REJECT) · filter_reasons (N1–N6/A1–A5 codes) ·
filter_metrics`.

The file is a single line with no pretty-printing — never open it raw
in a text editor. It is a derived artefact of `data/bhav_copy.db`
(526 MB SQLite): regenerate anytime with

```
conda run -n myenv python -c "import sys; sys.path.insert(0,'codebase/modules/stock_analyser'); from research.pattern_timeline import main; raise SystemExit(main(['--symbols-file','ALL']))"
```

(~5½ min. The frontend server loads it by date slice; see
`paper_routes.py` timeline endpoint.)

## Inspecting it

```bash
# Pretty-print a few events (jq is installed):
jq '.[0:5]' data/pattern_timeline.json
jq '.[] | select(.symbol=="AMBUJACEM" and .filter_verdict=="PASS")' data/pattern_timeline.json

# Export everything to CSV (Excel/Sheets):
conda run -n myenv python -c "
import json, pandas as pd
pd.DataFrame(json.load(open('data/pattern_timeline.json'))).to_csv('/tmp/opencode/timeline.csv', index=False)"

# PASS-only markdown table (305 rows at last census — readable):
conda run -n myenv python -c "
import json
rows=[e for e in json.load(open('data/pattern_timeline.json')) if e.get('filter_verdict')=='PASS']
hdr='| date | symbol | pattern | state | target% | quality | reasons |\n|---|---|---|---|---|---|---|\n'
open('data/pass_timeline.md','w').write(hdr+''.join(f\"| {r['date']} | {r['symbol']} | {r['pattern']} | {r['state']} | {r.get('target_pct')} | {r.get('quality_score')} | {r.get('filter_reasons')} |\n\" for r in rows))
print(len(rows), 'PASS rows')"
```

Counts at last generation: 288,151 events total; 93,360 triggered →
305 PASS / 93,055 REJECT (Filter v1+v2, trigger-close basis).
