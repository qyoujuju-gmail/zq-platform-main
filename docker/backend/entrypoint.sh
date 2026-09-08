#!/bin/bash
set -e

echo "=========================================="
echo "  ZQ Platform Backend - Docker Entrypoint"
echo "=========================================="

echo "[1/4] 等待数据库连接..."
if [ -n "$DB_HOST" ] && [ -n "$DB_PORT" ]; then
    /wait-for-it.sh "$DB_HOST" "$DB_PORT" 60
fi

echo "[2/4] 等待 Redis 连接..."
if [ -n "$REDIS_HOST" ] && [ -n "$REDIS_PORT" ]; then
    /wait-for-it.sh "$REDIS_HOST" "$REDIS_PORT" 30
fi

echo "[3/4] 数据库初始化..."

# 确保容器内存储目录 appuser 可读写
if [ -d "/app/storage" ]; then
    chown -R appuser:appuser /app/storage 2>/dev/null || true
fi
# 尝试创建上传目录（在 NAS 挂载下，可能无权操作，忽略失败）
mkdir -p /mnt/nas/gulei/uploads 2>/dev/null || true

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

# 安全网：确认 smart_record_audit_log 表存在（迁移失败时兜底创建）
python -c "
import asyncio
from app.database import AsyncSessionLocal
from sqlalchemy import text
cell_upd = 'cell_update'
async def ensure_audit_log():
    async with AsyncSessionLocal() as db:
        try:
            await db.execute(text('SELECT 1 FROM smart_record_audit_log LIMIT 1'))
        except Exception:
            print('  [INFO] 创建 smart_record_audit_log 表...')
            sql = f'''CREATE TABLE IF NOT EXISTS smart_record_audit_log (
                id VARCHAR(21) PRIMARY KEY,
                sort INTEGER DEFAULT 0,
                is_deleted BOOLEAN DEFAULT FALSE,
                sys_create_datetime TIMESTAMP DEFAULT NOW(),
                sys_update_datetime TIMESTAMP DEFAULT NOW(),
                sys_creator_id VARCHAR(21),
                sys_modifier_id VARCHAR(21),
                sys_dept_id VARCHAR(21),
                table_id VARCHAR(21) NOT NULL,
                record_id VARCHAR(21) NOT NULL,
                field_id VARCHAR(21),
                field_name VARCHAR(200),
                old_value JSONB,
                new_value JSONB,
                change_type VARCHAR(30) DEFAULT '{cell_upd}'
            )'''
            await db.execute(text(sql))
            await db.execute(text('CREATE INDEX IF NOT EXISTS ix_smart_record_audit_log_table_id ON smart_record_audit_log(table_id)'))
            await db.execute(text('CREATE INDEX IF NOT EXISTS ix_smart_record_audit_log_record_id ON smart_record_audit_log(record_id)'))
            await db.execute(text('CREATE INDEX IF NOT EXISTS ix_smart_record_audit_log_field_id ON smart_record_audit_log(field_id)'))
            await db.execute(text('CREATE INDEX IF NOT EXISTS ix_audit_log_record ON smart_record_audit_log(record_id, sys_create_datetime)'))
            await db.commit()
            print('  [INFO] smart_record_audit_log 表创建完成')
asyncio.run(ensure_audit_log())
" 2>&1

# 安全网：确认 smart_export_task 表存在
python -c "
import asyncio
from app.database import AsyncSessionLocal
from sqlalchemy import text
async def ensure_export_task():
    async with AsyncSessionLocal() as db:
        try:
            await db.execute(text('SELECT 1 FROM smart_export_task LIMIT 1'))
        except Exception:
            pass  # table doesn't exist
        # 不论 SELECT 成功还是失败，先 rollback 清掉 aborted transaction
        await db.rollback()
        print('  [INFO] 创建 smart_export_task 表...')
        sql = '''CREATE TABLE IF NOT EXISTS smart_export_task (
            id VARCHAR(21) PRIMARY KEY,
            sort INTEGER DEFAULT 0,
            is_deleted BOOLEAN DEFAULT FALSE,
            sys_create_datetime TIMESTAMP DEFAULT NOW(),
            sys_update_datetime TIMESTAMP DEFAULT NOW(),
            sys_creator_id VARCHAR(21),
            sys_modifier_id VARCHAR(21),
            sys_dept_id VARCHAR(21),
            table_id VARCHAR(21) NOT NULL,
            creator_id VARCHAR(21) NOT NULL,
            status VARCHAR(20) DEFAULT 'pending',
            progress INTEGER DEFAULT 0,
            total_size INTEGER DEFAULT 0,
            file_list JSONB DEFAULT '[]',
            error TEXT,
            expired_at TIMESTAMP WITH TIME ZONE
        )'''
        await db.execute(text(sql))
        await db.execute(text('CREATE INDEX IF NOT EXISTS ix_export_task_table ON smart_export_task(table_id)'))
        await db.execute(text('CREATE INDEX IF NOT EXISTS ix_export_task_creator ON smart_export_task(creator_id, sys_create_datetime)'))
        await db.commit()
        print('  [INFO] smart_export_task 表创建完成')
asyncio.run(ensure_export_task())
" 2>&1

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
echo "  以 root 运行应用（NAS ACL 权限兼容）"
exec python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
