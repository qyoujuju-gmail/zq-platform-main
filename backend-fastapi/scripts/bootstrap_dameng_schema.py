#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
达梦 DM8 平台库 Schema 初始化

现有 Alembic 迁移链面向 PostgreSQL，不可在达梦上直接 upgrade。
本脚本通过 ORM metadata create_all 建表，并 stamp 至 head。
"""
from __future__ import annotations

import asyncio
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def auto_import_models() -> None:
    project_root = Path(__file__).parent.parent
    scan_dirs = ["zq_demo", "core", "scheduler", "online_dev", "ai_platform", "zq_smart_table"]
    for scan_dir in scan_dirs:
        scan_path = project_root / scan_dir
        if not scan_path.exists():
            continue
        for model_file in scan_path.rglob("*model.py"):
            relative_path = model_file.relative_to(project_root)
            module_path = str(relative_path.with_suffix("")).replace("/", ".").replace("\\", ".")
            try:
                importlib.import_module(module_path)
            except ImportError as exc:
                print(f"Warning: Failed to import {module_path}: {exc}")


def _is_dameng_ddl_skip_error(exc: Exception) -> bool:
    err = str(exc)
    if "已存在" in err or "already exists" in err.lower():
        return True
    if "-2124" in err:  # object already exists
        return True
    if "-3236" in err:  # column/index already indexed
        return True
    return False


def _dameng_table_exists_sync(connection, table_name: str) -> bool:
    from sqlalchemy import text

    from app.db_dialect import get_platform_schema

    schema = get_platform_schema()
    if not schema:
        return False
    result = connection.execute(
        text(
            "SELECT COUNT(*) FROM ALL_TABLES "
            "WHERE UPPER(OWNER) = UPPER(:owner) "
            "AND UPPER(TABLE_NAME) = UPPER(:table)"
        ),
        {"owner": schema, "table": table_name},
    )
    return (result.scalar() or 0) > 0


def _create_platform_tables_resilient(connection) -> None:
    """逐表建表；达梦 dialect 的 checkfirst 不可靠，需捕获「对象已存在」。"""
    from sqlalchemy.exc import DatabaseError

    from app.database import Base

    created = skipped = 0
    for table in Base.metadata.sorted_tables:
        if _dameng_table_exists_sync(connection, table.name):
            skipped += 1
            print(f"  ~ {table.name} (exists)")
            continue
        try:
            table.create(connection, checkfirst=False)
            connection.commit()
            created += 1
            print(f"  + {table.name}")
        except DatabaseError as exc:
            connection.rollback()
            if _is_dameng_ddl_skip_error(exc):
                skipped += 1
                print(f"  ~ {table.name} (exists/indexed)")
                continue
            print(f"  ! {table.name}: {exc}")
            raise
    print(f"Tables created={created}, skipped={skipped}")


async def stamp_dameng_alembic_head(engine) -> None:
    """达梦无 Alembic dm dialect，直接写入 alembic_version。"""
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    from sqlalchemy import text
    from sqlalchemy.exc import DatabaseError

    from app.db_dialect import (
        apply_platform_session_schema_async,
        dameng_table_exists_async,
    )

    cfg = Config(str(Path(__file__).parent.parent / "alembic.ini"))
    script = ScriptDirectory.from_config(cfg)
    version = script.get_current_head()
    if not version:
        raise RuntimeError("No alembic head revision found")

    async with engine.begin() as conn:
        await apply_platform_session_schema_async(conn)
        if not await dameng_table_exists_async(conn, "alembic_version"):
            try:
                await conn.execute(
                    text(
                        "CREATE TABLE alembic_version "
                        "(version_num VARCHAR(32) NOT NULL PRIMARY KEY)"
                    )
                )
            except DatabaseError as exc:
                if not _is_dameng_ddl_skip_error(exc):
                    raise
        await conn.execute(text("DELETE FROM alembic_version"))
        await conn.execute(
            text("INSERT INTO alembic_version (version_num) VALUES (:v)"),
            {"v": version},
        )
    print(f"Alembic stamped to {version}")


async def bootstrap_schema() -> None:
    from app.config import settings
    from app.db_dialect import (
        apply_platform_session_schema_async,
        create_platform_async_engine,
        dameng_is_alembic_stamped_async,
        ensure_dameng_driver_available,
        is_dameng,
    )

    if not is_dameng():
        raise RuntimeError(f"DB_TYPE must be dameng, got {settings.DB_TYPE}")

    ensure_dameng_driver_available()
    auto_import_models()

    engine = create_platform_async_engine()
    try:
        async with engine.connect() as conn:
            await apply_platform_session_schema_async(conn)
            if await dameng_is_alembic_stamped_async(conn):
                print("Alembic already stamped, skipping bootstrap")
                return
            await conn.run_sync(_create_platform_tables_resilient)
        print("Dameng schema bootstrap finished")
        await stamp_dameng_alembic_head(engine)
    finally:
        await engine.dispose()


def main() -> None:
    asyncio.run(bootstrap_schema())


if __name__ == "__main__":
    main()
