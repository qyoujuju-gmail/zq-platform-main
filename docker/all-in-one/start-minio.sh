#!/bin/bash
set -euo pipefail

DATA_DIR="${MINIO_DATA_DIR:-/data/minio}"
mkdir -p "${DATA_DIR}"

export MINIO_ROOT_USER="${MINIO_ACCESS_KEY:-zqplatform}"
export MINIO_ROOT_PASSWORD="${MINIO_SECRET_KEY:-zqplatform}"
export MINIO_BROWSER="${MINIO_BROWSER:-off}"

exec /usr/local/bin/minio server "${DATA_DIR}" \
  --address 127.0.0.1:9000 \
  --console-address 127.0.0.1:9001
