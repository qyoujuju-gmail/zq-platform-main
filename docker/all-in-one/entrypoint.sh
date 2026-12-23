#!/bin/bash
set -euo pipefail

echo "=========================================="
echo "  ZQ Platform - All-in-One"
echo "=========================================="

mkdir -p /data/postgres /data/redis /data/minio /data/qdrant /data/elasticsearch/logs /data/storage
chmod 755 /data
chown -R postgres:postgres /data/postgres
chown -R redis:redis /data/redis
chown -R elasticsearch:root /data/elasticsearch

# Persist JWT across restarts; docker -e JWT_SECRET_KEY wins
if [ -f /data/secrets.env ]; then
  while IFS= read -r line || [ -n "${line}" ]; do
    case "${line}" in
      ''|\#*) continue ;;
    esac
    key="${line%%=*}"
    if [ -n "${key}" ] && [ -z "${!key:-}" ]; then
      export "${line?}"
    fi
  done < /data/secrets.env
fi

if [ -z "${JWT_SECRET_KEY:-}" ] || [ "${JWT_SECRET_KEY}" = "your-secret-key-change-in-production" ]; then
  JWT_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
  export JWT_SECRET_KEY
  echo "[init] generated JWT_SECRET_KEY and saved to /data/secrets.env"
fi

export MINIO_ACCESS_KEY="${MINIO_ACCESS_KEY:-zqplatform}"
export MINIO_SECRET_KEY="${MINIO_SECRET_KEY:-zqplatform}"

{
  echo "JWT_SECRET_KEY=${JWT_SECRET_KEY}"
  echo "MINIO_ACCESS_KEY=${MINIO_ACCESS_KEY}"
  echo "MINIO_SECRET_KEY=${MINIO_SECRET_KEY}"
} > /data/secrets.env
chmod 600 /data/secrets.env

export ENV="${ENV:-prod}"
export APP_NAME="${APP_NAME:-zq-platform}"
if [ -z "${APP_VERSION:-}" ] && [ -f /app/VERSION ]; then
  APP_VERSION="$(tr -d ' \r\n' < /app/VERSION)"
  APP_VERSION="${APP_VERSION#v}"
fi
export APP_VERSION="${APP_VERSION:-2.1.0}"
export DB_TYPE="${DB_TYPE:-postgresql}"
export DB_HOST="${DB_HOST:-127.0.0.1}"
export DB_PORT="${DB_PORT:-5432}"
export DB_USER="${DB_USER:-postgres}"
export DB_PASSWORD="${DB_PASSWORD:-zqplatform}"
export DB_NAME="${DB_NAME:-zq_platform}"
export REDIS_HOST="${REDIS_HOST:-127.0.0.1}"
export REDIS_PORT="${REDIS_PORT:-6379}"
export REDIS_PASSWORD="${REDIS_PASSWORD:-zqplatform}"
export REDIS_DB="${REDIS_DB:-0}"
export FILE_STORAGE_TYPE="${FILE_STORAGE_TYPE:-minio}"
export FILE_STORAGE_LOCAL_PATH="${FILE_STORAGE_LOCAL_PATH:-/data/storage}"
export MINIO_ENDPOINT="${MINIO_ENDPOINT:-127.0.0.1:9000}"
export MINIO_ACCESS_KEY="${MINIO_ACCESS_KEY:-zqplatform}"
export MINIO_SECRET_KEY="${MINIO_SECRET_KEY:-zqplatform}"
export MINIO_BUCKET_NAME="${MINIO_BUCKET_NAME:-zq-platform}"
export MINIO_SECURE="${MINIO_SECURE:-false}"
export MINIO_PUBLIC_BASE_URL="${MINIO_PUBLIC_BASE_URL:-/minio}"
export TIMEZONE="${TIMEZONE:-Asia/Shanghai}"
export TZ="${TZ:-${TIMEZONE}}"
export CACHE_PREFIX="${CACHE_PREFIX:-zq-platform:aio:}"
export VECTOR_STORE_TYPE="${VECTOR_STORE_TYPE:-qdrant}"
export QDRANT_HOST="${QDRANT_HOST:-127.0.0.1}"
export QDRANT_PORT="${QDRANT_PORT:-6333}"
export QDRANT_GRPC_PORT="${QDRANT_GRPC_PORT:-6334}"
export FULLTEXT_STORE_TYPE="${FULLTEXT_STORE_TYPE:-elasticsearch}"
export ES_HOST="${ES_HOST:-127.0.0.1}"
export ES_PORT="${ES_PORT:-9200}"
export ES_INDEX_PREFIX="${ES_INDEX_PREFIX:-zq_knowledge}"
export ES_USE_SSL="${ES_USE_SSL:-false}"
export ONLYOFFICE_ENABLED="${ONLYOFFICE_ENABLED:-false}"
export ONLYOFFICE_DS_PUBLIC_URL="${ONLYOFFICE_DS_PUBLIC_URL:-same-origin}"
export ONLYOFFICE_DS_INTERNAL_URL="${ONLYOFFICE_DS_INTERNAL_URL:-http://onlyoffice}"
export ONLYOFFICE_CALLBACK_BASE_URL="${ONLYOFFICE_CALLBACK_BASE_URL:-http://zq-platform:8000}"
export BASE_URL="${BASE_URL:-http://localhost}"
export UVICORN_WORKERS="${UVICORN_WORKERS:-2}"

if [ -f /etc/localtime ]; then
  :
fi

echo "[init] data dir=/data  db=${DB_NAME}  workers=${UVICORN_WORKERS}"
echo "[init] starting supervisord..."
exec /usr/bin/supervisord -n -c /etc/supervisor/supervisord.conf
