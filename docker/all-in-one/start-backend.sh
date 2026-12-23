#!/bin/bash
set -euo pipefail

PG_BIN="$(ls -d /usr/lib/postgresql/*/bin | head -1)"
export PATH="${PG_BIN}:${PATH}"

DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-5432}"
DB_USER="${DB_USER:-postgres}"
DB_NAME="${DB_NAME:-zq_platform}"
DB_PASSWORD="${DB_PASSWORD:-zqplatform}"
REDIS_HOST="${REDIS_HOST:-127.0.0.1}"
REDIS_PORT="${REDIS_PORT:-6379}"
QDRANT_HOST="${QDRANT_HOST:-127.0.0.1}"
QDRANT_PORT="${QDRANT_PORT:-6333}"
ES_HOST="${ES_HOST:-127.0.0.1}"
ES_PORT="${ES_PORT:-9200}"
UVICORN_WORKERS="${UVICORN_WORKERS:-2}"

echo "[backend] waiting for postgres..."
/wait-for-it.sh "${DB_HOST}" "${DB_PORT}" 90

echo "[backend] waiting for redis..."
/wait-for-it.sh "${REDIS_HOST}" "${REDIS_PORT}" 30

if [ "${FILE_STORAGE_TYPE:-minio}" = "minio" ]; then
  MINIO_WAIT_HOST="${MINIO_ENDPOINT:-127.0.0.1:9000}"
  MINIO_WAIT_HOST="${MINIO_WAIT_HOST#http://}"
  MINIO_WAIT_HOST="${MINIO_WAIT_HOST#https://}"
  echo "[backend] waiting for minio..."
  /wait-for-it.sh "${MINIO_WAIT_HOST%%:*}" "${MINIO_WAIT_HOST##*:}" 60 || echo "[backend] minio not ready, file upload may fail"
  python - <<'PY'
import os
from minio import Minio

endpoint = os.environ.get("MINIO_ENDPOINT", "127.0.0.1:9000")
for prefix in ("https://", "http://"):
    if endpoint.startswith(prefix):
        endpoint = endpoint[len(prefix):]
        break
bucket = os.environ.get("MINIO_BUCKET_NAME", "zq-platform")
client = Minio(
    endpoint,
    access_key=os.environ.get("MINIO_ACCESS_KEY", "zqplatform"),
    secret_key=os.environ.get("MINIO_SECRET_KEY", "zqplatform"),
    secure=os.environ.get("MINIO_SECURE", "false").lower() in ("1", "true", "yes"),
)
if not client.bucket_exists(bucket):
    client.make_bucket(bucket)
    print(f"[backend] created minio bucket {bucket}")
else:
    print(f"[backend] minio bucket {bucket} ready")
PY
fi

echo "[backend] waiting for qdrant..."
/wait-for-it.sh "${QDRANT_HOST}" "${QDRANT_PORT}" 30 || echo "[backend] qdrant not ready, continue"

echo "[backend] waiting for elasticsearch..."
/wait-for-it.sh "${ES_HOST}" "${ES_PORT}" 180 || echo "[backend] elasticsearch not ready, fulltext may be unavailable"

export PGPASSWORD="${DB_PASSWORD}"
EXISTS="$(psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='${DB_NAME}'" || true)"
if [ "${EXISTS}" != "1" ]; then
  echo "[backend] creating database ${DB_NAME}..."
  psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d postgres -c "CREATE DATABASE ${DB_NAME} ENCODING 'UTF8' TEMPLATE template0;"
fi

cd /app
echo "[backend] running alembic migrations..."
python -m alembic upgrade head

USER_COUNT="$(python - <<'PY'
import asyncio
from sqlalchemy import text
from app.database import AsyncSessionLocal

async def check():
    try:
        async with AsyncSessionLocal() as db:
            result = await db.execute(text("SELECT COUNT(*) FROM core_user"))
            print(result.scalar() or 0)
    except Exception:
        print(0)

asyncio.run(check())
PY
)"

if [ "${USER_COUNT}" = "0" ]; then
  if [ -f /app/db_init.json ]; then
    echo "[backend] empty database, loading /app/db_init.json ..."
    python scripts/loaddata.py /app/db_init.json
    # 本地补丁（acc98fd）：core_role_menu 关联表不在 db_init.json 里，首次部署需补种角色-菜单分配
    echo "[backend] seeding role-menu assignments..."
    python scripts/seed_role_menu.py 2>&1 || echo "[backend] WARN: seed_role_menu failed (non-fatal)"
  else
    echo "[backend] WARNING: db_init.json not found, skip seed"
  fi
else
  echo "[backend] database already has ${USER_COUNT} user(s), skip seed"
fi

echo "[backend] starting uvicorn (${UVICORN_WORKERS} workers)..."
exec python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers "${UVICORN_WORKERS}"
