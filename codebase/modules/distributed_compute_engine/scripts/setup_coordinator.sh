#!/usr/bin/env bash
# DCE Alpha 0.1 coordinator setup. Does not create or commit secrets.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-coordinator.txt

cat <<'EOF'
Coordinator dependencies installed in .venv.

Next steps:
  1. Create a protected environment file, e.g. /etc/pie-dce/coordinator.env:
       DCE_ADMIN_TOKEN=REPLACE_WITH_RANDOM_SECRET
       DCE_BIND_HOST=TAILSCALE_COORDINATOR_IP
       DCE_PORT=8787
       DCE_DATABASE_PATH=/var/lib/pie-dce/dce.db
     chmod 600 /etc/pie-dce/coordinator.env
  2. Initialize the database:
       .venv/bin/python -m coordinator.cli init-db
  3. Provision each node once (writes a 0600 token file):
       .venv/bin/python -m coordinator.cli provision-node \
         --node-id pie-dce-pi01 --token-output /etc/pie-dce/pi01-node-token
  4. Launch with the env file loaded:
       .venv/bin/uvicorn coordinator.main:app --host "$DCE_BIND_HOST" --port "$DCE_PORT"

Never commit the environment file or token files. Bind only to Tailscale/private addresses.
EOF
