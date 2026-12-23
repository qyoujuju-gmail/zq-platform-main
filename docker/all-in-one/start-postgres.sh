#!/bin/bash
set -euo pipefail

PG_BIN="$(ls -d /usr/lib/postgresql/*/bin | head -1)"
export PATH="${PG_BIN}:${PATH}"
DATA_DIR="${PGDATA:-/data/postgres}"
DB_PASSWORD="${DB_PASSWORD:-zqplatform}"

if [ ! -f "${DATA_DIR}/PG_VERSION" ]; then
  echo "[postgres] initializing data directory..."
  printf '%s\n' "${DB_PASSWORD}" > /tmp/pg_pwfile
  chmod 600 /tmp/pg_pwfile
  "${PG_BIN}/initdb" -D "${DATA_DIR}" \
      --encoding=UTF8 \
      --locale=C.UTF-8 \
      --auth-local=trust \
      --auth-host=scram-sha-256 \
      --pwfile=/tmp/pg_pwfile
  rm -f /tmp/pg_pwfile

  cat >> "${DATA_DIR}/postgresql.conf" <<'EOF'
listen_addresses = '127.0.0.1'
port = 5432
max_connections = 100
shared_buffers = 128MB
logging_collector = off
log_destination = 'stderr'
EOF

  cat > "${DATA_DIR}/pg_hba.conf" <<'EOF'
local   all   all                   trust
host    all   all   127.0.0.1/32    scram-sha-256
host    all   all   ::1/128         scram-sha-256
EOF

  echo "[postgres] init complete"
fi

exec "${PG_BIN}/postgres" -D "${DATA_DIR}"
