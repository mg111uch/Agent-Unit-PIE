#!/usr/bin/env bash
# PIE DCE worker setup (Alpha 0.1). Placeholders only: no real tokens or IPs.
# Usage: sudo ./setup_worker.sh [path/to/piNN.example.json]
set -euo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INSTALL_DIR="${INSTALL_DIR:-/opt/pie-dce}"
CONFIG_DIR="${CONFIG_DIR:-/etc/pie-dce}"
SERVICE_USER="${SERVICE_USER:-pi}"
EXAMPLE_CONFIG="${1:-${SRC_DIR}/configs/pi01.example.json}"
UNIT_NAME="pie-dce-worker.service"

if [[ "${EUID}" -ne 0 ]]; then
  echo "error: run as root (sudo)" >&2
  exit 1
fi
if [[ ! -f "${EXAMPLE_CONFIG}" ]]; then
  echo "error: example config not found: ${EXAMPLE_CONFIG}" >&2
  exit 1
fi

install -d -m 0755 "${INSTALL_DIR}"
install -d -m 0750 "${CONFIG_DIR}"
rm -rf "${INSTALL_DIR}/node_agent" "${INSTALL_DIR}/workloads"
cp -a "${SRC_DIR}/node_agent" "${SRC_DIR}/workloads" "${INSTALL_DIR}/"
chown -R "${SERVICE_USER}:${SERVICE_USER}" "${INSTALL_DIR}"

if [[ ! -f "${CONFIG_DIR}/config.json" ]]; then
  install -m 0640 "${EXAMPLE_CONFIG}" "${CONFIG_DIR}/config.json"
  chown "root:${SERVICE_USER}" "${CONFIG_DIR}/config.json"
  echo "installed ${CONFIG_DIR}/config.json from ${EXAMPLE_CONFIG} (edit node_id/coordinator_url)"
fi

if [[ ! -f "${CONFIG_DIR}/node-token" ]]; then
  echo "warning: ${CONFIG_DIR}/node-token missing." >&2
  echo "         Provision it on the coordinator and copy it here (0600, owner ${SERVICE_USER})." >&2
else
  chown "${SERVICE_USER}:${SERVICE_USER}" "${CONFIG_DIR}/node-token"
  chmod 0600 "${CONFIG_DIR}/node-token"
fi

install -m 0644 "${SRC_DIR}/deployment/systemd/${UNIT_NAME}" "/etc/systemd/system/${UNIT_NAME}"
systemctl daemon-reload

cat <<EOF
Installed. Next steps:
  1. Edit ${CONFIG_DIR}/config.json (node_id, coordinator_url).
  2. Put this node's token at ${CONFIG_DIR}/node-token (chmod 600).
  3. systemctl enable --now ${UNIT_NAME}
  4. systemctl status ${UNIT_NAME} --no-pager
     journalctl -u ${UNIT_NAME} -f
     systemctl restart ${UNIT_NAME}
     systemctl stop ${UNIT_NAME}
EOF
