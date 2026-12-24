#!/usr/bin/env bash
# Regenerate the full pattern timeline (JSON + SQLite index) with the current
# detector, then atomically replace the live artifacts. Long job: run detached.
#   bash scripts/dev/scratch/regen_pattern_timeline.sh > /tmp/opencode/timeline_regen.log 2>&1
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
cd "$ROOT/codebase/modules/stock_analyser"
export PYTHONPATH="$ROOT/codebase/modules/stock_analyser"
OUT="$ROOT/data/pattern_timeline.full.json.tmp"
DB="$ROOT/data/pattern_timeline.full.db.tmp"
echo "start $(date -u +%FT%TZ)"
conda run --no-capture-output -n myenv python -m research.pattern_timeline \
  --db "$ROOT/data/bhav_copy.db" \
  --out "$OUT" --index-out "$DB" --symbols-file ALL
mv "$OUT" "$ROOT/data/pattern_timeline.json"
mv "$DB" "$ROOT/data/pattern_timeline.db"
echo "done $(date -u +%FT%TZ)"
