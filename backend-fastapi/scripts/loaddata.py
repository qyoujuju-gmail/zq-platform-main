#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Author: 臧成龙
@Contact: 939589097@qq.com
@Time: 2025-12-31
@File: loaddata.py
@Desc: 数据导入脚本 - 类似 Django 的 loaddata - 使用方法: python scripts/loaddata.py data.json
"""
"""
数据导入脚本 - 类似 Django 的 loaddata
使用方法: python scripts/loaddata.py data.json
"""
import asyncio
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, List

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text
from app.config import settings
from app.database import AsyncSessionLocal, Base

MODEL_IMPORT_ORDER: List[str] = [
    "core.application.model.Application",
    "core.ui_config.model.UIConfig",
    "core.role.model.Role",
    "core.region.model.Province",
    "core.region.model.City",
    "core.dept.model.Dept",
    "core.user.model.User",
    "core.user.user_role_model.UserRole",
    "core.post.model.Post",
    "core.menu.model.Menu",
    "core.permission.model.Permission",
    "core.file_manager.model.FileManager",
    "core.file_manager.temp_token_model.FileAccessToken",
    "core.message.model.Message",
    "core.data_source.model.DataSource",
    "online_dev.form_manager.model.FormMeta",
    "online_dev.page_manager.model.PageMeta",
]


def auto_import_models():
    """自动导入所有模型"""
    import importlib
    project_root = Path(__file__).parent.parent
    
    # 需要扫描的目录
    scan_dirs = ["zq_demo", "core", "scheduler", "online_dev", "ai_platform", "zq_smart_table"]
    
    for scan_dir in scan_dirs:
        scan_path = project_root / scan_dir
        if not scan_path.exists():
            continue
        
        # 递归查找所有 model.py 文件
        for model_file in scan_path.rglob("*model.py"):
            # 计算模块路径
            relative_path = model_file.relative_to(project_root)
            module_path = str(relative_path.with_suffix("")).replace("/", ".").replace("\\", ".")
            
            try:
                importlib.import_module(module_path)
            except ImportError as e:
                print(f"警告: 导入失败 {module_path}: {e}")


# 自动导入所有模型
auto_import_models()


def parse_value(value):
    """自动解析值类型（日期/日期时间字符串 → date/datetime 对象）"""
    if not isinstance(value, str):
        return value
    # ISO 日期时间（如 2026-02-14T23:04:19.451515 或 2026-02-14 23:04:19）
    if len(value) >= 19 and value[4] == '-' and value[7] == '-':
        try:
            return datetime.fromisoformat(value)
        except (ValueError, TypeError):
            pass
    # 短日期（如 2025-12-28）
    if len(value) == 10 and value[4] == '-' and value[7] == '-':
        try:
            return datetime.strptime(value, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            pass
    return value


def sort_seed_data(data: List[dict]) -> List[dict]:
    order_index = {name: idx for idx, name in enumerate(MODEL_IMPORT_ORDER)}

    def sort_key(item: dict) -> tuple:
        model = item.get("model", "")
        return (order_index.get(model, len(MODEL_IMPORT_ORDER)), model)

    return sorted(data, key=sort_key)


async def clear_platform_data() -> None:
    """清空平台表数据（保留 alembic_version）。"""
    tables = [
        table.name
        for table in reversed(Base.metadata.sorted_tables)
        if table.name != "alembic_version"
    ]
    async with AsyncSessionLocal() as session:
        if settings.DB_TYPE == "sqlserver":
            # SQL Server: 逐表 TRUNCATE，避免单事务 DELETE 全库导致长时间锁表
            for table_name in tables:
                try:
                    await session.execute(text(f"TRUNCATE TABLE [{table_name}]"))
                    await session.commit()
                except Exception:
                    await session.rollback()
                    await session.execute(text(f"DELETE FROM [{table_name}]"))
                    await session.commit()
        else:
            for table_name in tables:
                await session.execute(text(f"DELETE FROM {table_name}"))
            await session.commit()
    print("已清空平台业务表数据")


async def load_data(file_path: str, *, fresh: bool = False):
    """从 JSON 文件加载数据"""
    if fresh:
        await clear_platform_data()

    with open(file_path, "r", encoding="utf-8") as f:
        data = sort_seed_data(json.load(f))

    print(f"读取到 {len(data)} 条记录（已按依赖顺序排序）")

    model_map: Dict[str, Any] = {}
    for mapper in Base.registry.mappers:
        model_class = mapper.class_
        model_key = f"{model_class.__module__}.{model_class.__name__}"
        model_map[model_key] = model_class

    commit_each = settings.DB_TYPE == "dameng"

    async with AsyncSessionLocal() as session:
        if settings.DB_TYPE == "postgresql":
            await session.execute(text("SET session_replication_role = 'replica'"))

        success_count = 0
        error_count = 0

        for item in data:
            try:
                model_name = item.get("model")
                fields = dict(item.get("fields", {}))

                if model_name not in model_map:
                    print(f"警告: 未找到模型 {model_name}，跳过")
                    error_count += 1
                    continue

                model_class = model_map[model_name]
                for key, value in fields.items():
                    fields[key] = parse_value(value)

                session.add(model_class(**fields))
                if commit_each:
                    await session.commit()
                success_count += 1

                if success_count % 100 == 0:
                    if not commit_each:
                        await session.commit()
                    print(f"已导入 {success_count} 条记录...")

            except Exception as e:
                print(f"错误: 导入记录失败 - {e}")
                print(f"  模型: {item.get('model')}")
                error_count += 1
                await session.rollback()

        if not commit_each:
            try:
                await session.commit()
            except Exception as e:
                print(f"提交失败: {e}")
                await session.rollback()

        if settings.DB_TYPE == "postgresql":
            await session.execute(text("SET session_replication_role = 'origin'"))
            await session.commit()
    
    print(f"\n导入完成:")
    print(f"  成功: {success_count} 条")
    print(f"  失败: {error_count} 条")


async def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("用法: python scripts/loaddata.py <json_file> [--fresh]")
        sys.exit(1)

    file_path = sys.argv[1]
    fresh = "--fresh" in sys.argv[2:]

    if not Path(file_path).exists():
        print(f"错误: 文件不存在 - {file_path}")
        sys.exit(1)

    print(f"从文件导入数据: {file_path}" + (" (fresh)" if fresh else ""))
    await load_data(file_path, fresh=fresh)


if __name__ == "__main__":
    asyncio.run(main())
