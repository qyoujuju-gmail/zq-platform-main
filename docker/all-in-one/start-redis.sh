#!/bin/bash
set -euo pipefail

DATA_DIR="${REDIS_DATA_DIR:-/data/redis}"
REDIS_PASSWORD="${REDIS_PASSWORD:-zqplatform}"

exec redis-server \
  --bind 127.0.0.1 \
  --port 6379 \
  --dir "${DATA_DIR}" \
  --appendonly yes \
  --requirepass "${REDIS_PASSWORD}" \
  --protected-mode yes \
  --daemonize no \
  --save 60 1000
