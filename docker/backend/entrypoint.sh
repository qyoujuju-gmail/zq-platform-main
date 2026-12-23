#!/bin/bash
set -e

echo "=========================================="
echo "  ZQ Platform Backend - Docker Entrypoint"
echo "=========================================="

DB_TYPE=${DB_TYPE:-postgresql}
PY_SITE="/root/.local/lib/python3.12/site-packages"

if [ "$DB_TYPE" = "dameng" ]; then
  export PY_SITE
  DM_HOME="${DM_HOME:-/opt/dmdbms}"
  export DM_HOME
  DM_LD="$(sh /ld_library_path.sh)"
  export LD_LIBRARY_PATH="${DM_LD}"
  echo "  达梦 LD: ${DAMENG_LD_MODE:-pypi}（PyPI wheel + ${DM_HOME}/bin，勿 patch libdmdpi）"
fi

echo "[1/4] 等待数据库连接..."
if [ "$DB_TYPE" = "dameng" ]; then
  echo "  达梦：使用 dmPython 探测（TCP 5236 通不代表驱动握手成功）..."
  python scripts/probe_dameng_connection.py --wait 60 --interval 2 || {
    echo "  [ERROR] 达梦 dmPython 连接失败，诊断信息:"
    python scripts/probe_dameng_connection.py --diagnose || true
    exit 1
  }
elif [ -n "$DB_HOST" ] && [ -n "$DB_PORT" ]; then
  /wait-for-it.sh "$DB_HOST" "$DB_PORT" 60
fi

echo "[2/4] 等待 Redis 连接..."
if [ -n "$REDIS_HOST" ] && [ -n "$REDIS_PORT" ]; then
    /wait-for-it.sh "$REDIS_HOST" "$REDIS_PORT" 30
fi

if [ -n "$QDRANT_HOST" ] && [ -n "$QDRANT_PORT" ]; then
    echo "  等待 Qdrant 连接..."
    /wait-for-it.sh "$QDRANT_HOST" "$QDRANT_PORT" 30
fi

echo "[3/4] 数据库初始化..."

if [ "$DB_TYPE" = "dameng" ]; then
  echo "  达梦数据库 (DB_NAME=${DB_NAME:-}, DB_SCHEMA=${DB_SCHEMA:-${DB_USER:-}})..."
  ALEMBIC_EXISTS=$(python -c "
import asyncio
from app.db_dialect import (
    apply_platform_session_schema_async,
    create_platform_async_engine,
    dameng_is_alembic_stamped_async,
)
async def check():
    try:
        engine = create_platform_async_engine()
        async with engine.connect() as conn:
            await apply_platform_session_schema_async(conn)
            print(1 if await dameng_is_alembic_stamped_async(conn) else 0)
        await engine.dispose()
    except Exception:
        print(0)
asyncio.run(check())
" 2>/dev/null || echo "0")

  if [ "$ALEMBIC_EXISTS" -eq "0" ] 2>/dev/null; then
    echo "  首次部署达梦库，执行 bootstrap..."
    BOOTSTRAP_OK=0
    for attempt in 1 2 3; do
      if python scripts/bootstrap_dameng_schema.py 2>&1; then
        BOOTSTRAP_OK=1
        break
      fi
      if [ "$attempt" -lt 3 ]; then
        echo "  [WARN] bootstrap 第 ${attempt} 次失败，5 秒后重试..."
        sleep 5
      fi
    done
    if [ "$BOOTSTRAP_OK" -ne 1 ]; then
      echo "  [ERROR] bootstrap 失败，诊断信息:"
      python scripts/probe_dameng_connection.py --diagnose || true
      exit 1
    fi
  else
    echo "  达梦 schema 已初始化 (alembic_version)，跳过 Alembic 迁移"
  fi
else
  MIGRATION_COUNT=$(ls alembic/versions/*.py 2>/dev/null | wc -l)

  if [ "$MIGRATION_COUNT" -eq "0" ]; then
    echo "  未发现迁移文件，自动生成..."
    python -m alembic revision --autogenerate -m "initial" 2>&1 | tail -3
  fi

  python -m alembic upgrade head 2>&1 || {
    echo "  [WARN] 迁移失败，5秒后重试..."
    sleep 5
    python -m alembic upgrade head 2>&1 || echo "  [WARN] 迁移再次失败，跳过"
  }
fi

USER_COUNT=$(python -c "
import asyncio
from app.database import AsyncSessionLocal
from sqlalchemy import text
async def check():
    try:
        async with AsyncSessionLocal() as db:
            result = await db.execute(text('SELECT COUNT(*) FROM core_user'))
            print(result.scalar())
    except Exception:
        print(0)
asyncio.run(check())
" 2>/dev/null || echo "0")

if [ "$USER_COUNT" -eq "0" ] 2>/dev/null; then
    if [ -f "db_init.json" ]; then
        echo "  首次部署，导入初始化数据..."
        python scripts/loaddata.py db_init.json 2>&1
        # 补种「角色-菜单」分配（core_role_menu 是关联表，loaddata 无法写入，需独立种子）
        echo "  初始化角色-菜单权限..."
        python scripts/seed_role_menu.py 2>&1 || echo "  [WARN] 角色-菜单初始化失败（不影响主流程）"
    else
        echo "  [WARN] 未找到 db_init.json，跳过数据导入"
    fi
else
    echo "  数据库已有数据 ($USER_COUNT 个用户)，跳过导入"
fi

echo "  数据库就绪"

echo "[4/4] 启动 FastAPI..."
exec python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
