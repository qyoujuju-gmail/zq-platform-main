import asyncio
from app.database import AsyncSessionLocal
from sqlalchemy import text


async def fix():
    async with AsyncSessionLocal() as db:
        print("Creating table smart_record_audit_log...")
        await db.execute(text("""
            CREATE TABLE IF NOT EXISTS smart_record_audit_log (
                table_id VARCHAR(21) NOT NULL,
                record_id VARCHAR(21) NOT NULL,
                field_id VARCHAR(21),
                field_name VARCHAR(200),
                old_value JSONB,
                new_value JSONB,
                change_type VARCHAR(30) DEFAULT 'cell_update',
                id VARCHAR(21) NOT NULL,
                is_deleted BOOLEAN DEFAULT false,
                sort INTEGER DEFAULT 0,
                sys_create_datetime TIMESTAMP,
                sys_update_datetime TIMESTAMP,
                sys_creator_id VARCHAR(21),
                sys_modifier_id VARCHAR(21),
                sys_dept_id VARCHAR(21),
                PRIMARY KEY (id)
            )
        """))

        print("Creating indexes...")
        await db.execute(text("CREATE INDEX IF NOT EXISTS ix_audit_log_record ON smart_record_audit_log (record_id, sys_create_datetime)"))
        await db.execute(text("CREATE INDEX IF NOT EXISTS ix_smart_record_audit_log_field_id ON smart_record_audit_log (field_id)"))
        await db.execute(text("CREATE INDEX IF NOT EXISTS ix_smart_record_audit_log_record_id ON smart_record_audit_log (record_id)"))
        await db.execute(text("CREATE INDEX IF NOT EXISTS ix_smart_record_audit_log_table_id ON smart_record_audit_log (table_id)"))
        await db.execute(text("CREATE INDEX IF NOT EXISTS ix_smart_record_audit_log_sys_create_datetime ON smart_record_audit_log (sys_create_datetime)"))
        await db.execute(text("CREATE INDEX IF NOT EXISTS ix_smart_record_audit_log_sys_creator_id ON smart_record_audit_log (sys_creator_id)"))
        await db.execute(text("CREATE INDEX IF NOT EXISTS ix_smart_record_audit_log_sys_dept_id ON smart_record_audit_log (sys_dept_id)"))
        await db.execute(text("CREATE INDEX IF NOT EXISTS ix_smart_record_audit_log_sys_update_datetime ON smart_record_audit_log (sys_update_datetime)"))
        await db.commit()
        print("Done! Table + indexes created.")

        r = await db.execute(text("SELECT version_num FROM alembic_version"))
        cur = r.scalar()
        print(f"Alembic version: {cur}")
        if cur == "bf3ebf764d9d":
            await db.execute(text("UPDATE alembic_version SET version_num = 'a2c8e4f1b0d3'"))
            await db.commit()
            print("Alembic version updated to a2c8e4f1b0d3")

        # verify
        r = await db.execute(text("SELECT to_regclass('smart_record_audit_log')"))
        ok = r.scalar()
        print(f"Verify table exists: {ok is not None}")


asyncio.run(fix())
