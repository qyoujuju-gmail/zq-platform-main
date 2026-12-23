#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
表单表结构创建服务

供 AI 建表、工作流节点、导入自动建表共用：
tableConfigs（canonical 字段）→ build_create_table_ddl → execute_ddl
"""
from __future__ import annotations

import copy
import logging
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from core.database_connection.resolver import ConnectionResolver
from core.database_manager.ddl_builder import (
    build_create_schema_sql,
    build_create_table_ddl,
    ensure_system_fields,
    normalize_db_type,
)
from online_dev.form_manager.ai_service import (
    _ensure_foreign_key_field,
    _merge_table_meta,
)

logger = logging.getLogger(__name__)

EXPORT_VERSION = 2


def default_schema_for_db_type(db_type: str) -> str:
    """按目标库类型返回默认 schema/catalog 层名称。"""
    normalized = normalize_db_type(db_type or 'postgresql')
    if normalized == 'postgresql':
        return 'public'
    if normalized == 'sqlserver':
        return 'dbo'
    return ''


def extract_table_configs(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """从导入/表单数据中提取 tableConfigs。"""
    form_config = data.get('form_config') or {}
    if isinstance(form_config, dict):
        configs = form_config.get('tableConfigs') or []
        if configs:
            return [copy.deepcopy(item) for item in configs if isinstance(item, dict)]
    return []


def validate_table_configs_for_create(
    table_configs: List[Dict[str, Any]],
) -> Tuple[bool, List[str]]:
    """校验 tableConfigs 是否足以生成建表 DDL。"""
    if not table_configs:
        return False, ['缺少 form_config.tableConfigs']

    reasons: List[str] = []
    for table in table_configs:
        table_name = (table.get('tableName') or '').strip()
        if not table_name:
            reasons.append('存在未命名表配置')
            continue
        fields = table.get('fields') or []
        if not fields:
            reasons.append(f'表 {table_name} 缺少字段定义')

    return len(reasons) == 0, reasons


def table_configs_to_binding(table_configs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """从 tableConfigs 派生顶层 main_table / sub_tables 绑定。"""
    main = next((t for t in table_configs if t.get('type') == 'main'), None)
    if not main and table_configs:
        main = next(
            (t for t in table_configs if t.get('type') != 'sub'),
            table_configs[0],
        )

    sub_tables: List[Dict[str, Any]] = []
    from online_dev.form_data_manager.pk_resolve import resolve_table_pk

    main_pk_field, _ = resolve_table_pk(main or {})
    for table in table_configs:
        if table.get('type') != 'sub':
            continue
        meta = table.get('meta') or {}
        sub_tables.append({
            'table_name': table.get('tableName', ''),
            'table_schema': meta.get('schema', ''),
            'table_database': meta.get('database', ''),
            'alias': table.get('alias', table.get('tableName', '')),
            'foreign_key': table.get('foreignKey', ''),
            'related_field': table.get('relatedField') or main_pk_field,
            'relation_type': table.get('relationType', 'one-to-many'),
            'sort': table.get('sort', 0),
        })

    main_meta = (main or {}).get('meta') or {}
    return {
        'main_table': (main or {}).get('tableName', ''),
        'main_table_schema': main_meta.get('schema', ''),
        'main_table_database': main_meta.get('database', ''),
        'sub_tables': sub_tables,
    }


def table_has_complete_schema(
    table_configs: List[Dict[str, Any]],
    table_name: str,
) -> bool:
    """判断指定表在 tableConfigs 中是否有完整字段定义。"""
    for table in table_configs:
        if (table.get('tableName') or '').strip() == table_name:
            return bool(table.get('fields'))
    return False


def validate_import_binding_coverage(
    table_configs: List[Dict[str, Any]],
    main_table: str,
    sub_tables: Optional[List[Any]] = None,
) -> Tuple[bool, List[str]]:
    """校验顶层绑定的主/子表均在 tableConfigs 中有完整字段定义。"""
    reasons: List[str] = []
    main_name = (main_table or '').strip()
    if main_name and not table_has_complete_schema(table_configs, main_name):
        reasons.append(f'主表 {main_name} 在 tableConfigs 中缺少字段定义')

    for sub in sub_tables or []:
        if isinstance(sub, dict):
            sub_name = (sub.get('table_name') or '').strip()
        else:
            sub_name = (getattr(sub, 'table_name', '') or '').strip()
        if sub_name and not table_has_complete_schema(table_configs, sub_name):
            reasons.append(f'子表 {sub_name} 在 tableConfigs 中缺少字段定义')

    return len(reasons) == 0, reasons


def is_table_schema_ready(table_configs: List[Dict[str, Any]]) -> bool:
    """导出/导入用：所有 tableConfigs 均有 tableName 与 fields。"""
    ok, _ = validate_table_configs_for_create(table_configs)
    return ok


def apply_rename_mappings_to_table_configs(
    table_configs: List[Dict[str, Any]],
    rename_mappings: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """将重命名映射应用到 tableConfigs（原地修改）。"""
    if not rename_mappings:
        return

    rename_map: Dict[str, Dict[str, Any]] = {}
    for mapping in rename_mappings:
        if isinstance(mapping, dict):
            orig = (mapping.get('original_name') or '').strip()
            new_name = (mapping.get('new_name') or '').strip()
            new_schema = mapping.get('new_schema')
        else:
            orig = (getattr(mapping, 'original_name', '') or '').strip()
            new_name = (getattr(mapping, 'new_name', '') or '').strip()
            new_schema = getattr(mapping, 'new_schema', None)
        if orig and new_name:
            rename_map[orig] = {'new_name': new_name, 'new_schema': new_schema}

    for table in table_configs:
        table_name = (table.get('tableName') or '').strip()
        if table_name not in rename_map:
            continue
        mapping = rename_map[table_name]
        table['tableName'] = mapping['new_name']
        if mapping.get('new_schema'):
            meta = dict(table.get('meta') or {})
            meta['schema'] = mapping['new_schema']
            table['meta'] = meta


def _to_create_table_format(table: Dict[str, Any]) -> Dict[str, Any]:
    raw_fields = []
    for fld in table.get('fields', []):
        if not isinstance(fld, dict):
            continue
        item = dict(fld)
        if 'maxLength' not in item and item.get('length') is not None:
            item['maxLength'] = item['length']
        raw_fields.append(item)
    fields = ensure_system_fields(raw_fields)
    return {
        'tableName': table.get('tableName', ''),
        'alias': table.get('alias', table.get('tableName', '')),
        'fields': fields,
        'meta': table.get('meta', {}),
        'foreignKey': table.get('foreignKey', ''),
        'relatedField': table.get('relatedField', 'id'),
        'relationType': table.get('relationType', 'one-to-many'),
    }


class FormTableCreateService:
    """根据 canonical tableConfigs 在目标库创建物理表。"""

    @staticmethod
    async def resolve_db_type(
        db: AsyncSession,
        db_config: str,
        meta_db_type: str = '',
    ) -> str:
        configured = normalize_db_type(meta_db_type or 'postgresql')
        try:
            conn_info = await ConnectionResolver.resolve(db_config, db)
            resolved = normalize_db_type(conn_info.db_type)
            if configured != resolved:
                logger.warning(
                    'FormTableCreateService - db_type 不一致: meta=%s, 连接 %s 解析为 %s，以连接为准',
                    configured,
                    db_config,
                    resolved,
                )
            return resolved
        except Exception as exc:
            logger.warning(
                'FormTableCreateService - 无法解析连接 %s: %s，使用 meta.dbType=%s',
                db_config,
                exc,
                configured,
            )
            return configured

    @staticmethod
    def _prepare_tables(
        table_configs: List[Dict[str, Any]],
        *,
        rename_mappings: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        configs = copy.deepcopy(table_configs)
        apply_rename_mappings_to_table_configs(configs, rename_mappings)

        main_table = next((t for t in configs if t.get('type') == 'main'), None)
        if not main_table and configs:
            main_table = next(
                (t for t in configs if t.get('type') != 'sub'),
                configs[0],
            )

        main_table_name = (main_table or {}).get('tableName', '')
        prepared: List[Dict[str, Any]] = []
        for table in configs:
            item = copy.deepcopy(table)
            if item.get('type') == 'sub':
                _ensure_foreign_key_field(item, main_table_name)
            prepared.append(_to_create_table_format(item))
        return prepared

    @staticmethod
    async def _ensure_target_database_exists(
        db_service: Any,
        *,
        db_type: str,
        database: str,
        create_if_not_exists: bool,
    ) -> None:
        """目标 catalog 不存在时先创建，避免 connect(db) 失败（与表单导入共用）。"""
        name = (database or '').strip()
        if not name or not create_if_not_exists:
            return

        normalized = normalize_db_type(db_type)
        if normalized not in ('postgresql', 'mysql', 'sqlserver'):
            return

        existing = await db_service.get_databases()
        known = {
            str(item.get('name', '')).lower()
            for item in existing
            if isinstance(item, dict)
        }
        if name.lower() in known:
            return

        try:
            await db_service.create_database(name)
        except Exception as exc:
            msg = str(exc).lower()
            if 'already exists' in msg or '已经存在' in msg or '已存在' in msg:
                return
            raise

    @staticmethod
    async def create_tables_from_configs(
        db: AsyncSession,
        *,
        table_configs: List[Dict[str, Any]],
        db_config: str,
        database: str = '',
        schema_name: str = '',
        if_exists: str = 'skip',
        create_schema_if_not_exists: bool = True,
        rename_mappings: Optional[List[Dict[str, Any]]] = None,
        meta_db_type: str = '',
    ) -> Dict[str, Any]:
        ok, reasons = validate_table_configs_for_create(table_configs)
        if not ok:
            raise ValueError('; '.join(reasons) or '表配置不完整')

        prepared_tables = FormTableCreateService._prepare_tables(
            table_configs,
            rename_mappings=rename_mappings,
        )

        main_cfg = next((t for t in table_configs if t.get('type') == 'main'), None)
        if not main_cfg and table_configs:
            main_cfg = next(
                (t for t in table_configs if t.get('type') != 'sub'),
                table_configs[0],
            )
        main_table_name = (main_cfg or {}).get('tableName', '')
        main_table = next(
            (t for t in prepared_tables if t.get('tableName') == main_table_name),
            prepared_tables[0] if prepared_tables else {},
        )
        main_meta = main_table.get('meta') or {}
        effective_database = database or main_meta.get('database', '')
        effective_schema = schema_name or main_meta.get('schema', '')

        db_type = await FormTableCreateService.resolve_db_type(
            db,
            db_config,
            meta_db_type or main_meta.get('dbType', ''),
        )
        if not effective_schema:
            effective_schema = default_schema_for_db_type(db_type)

        for table in prepared_tables:
            _merge_table_meta(
                table,
                db_connection=db_config,
                db_type=db_type,
                database=effective_database,
                schema_name=effective_schema,
            )

        created_tables: List[str] = []
        skipped_tables: List[str] = []
        errors: List[str] = []
        sql_statements: List[str] = []
        comment_statements: List[str] = []

        if create_schema_if_not_exists and effective_schema:
            if db_type == 'mysql' and effective_database:
                safe_db = effective_database.replace('`', '``')
                sql_statements.append(
                    f'CREATE DATABASE IF NOT EXISTS `{safe_db}` '
                    'CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;'
                )
            elif db_type in ('postgresql', 'sqlserver'):
                schema_sql = build_create_schema_sql(effective_schema, db_type)
                if schema_sql:
                    sql_statements.append(schema_sql)

        for table in prepared_tables:
            table_name = table.get('tableName', '')
            if not table_name:
                errors.append('表配置缺少 tableName')
                continue
            try:
                ddl_result = build_create_table_ddl(
                    table,
                    db_type=db_type,
                    if_exists=if_exists,
                    effective_schema=effective_schema,
                )
                if ddl_result.skipped:
                    skipped_tables.append(table_name)
                    continue
                if ddl_result.create_sql:
                    sql_statements.append(ddl_result.create_sql)
                    created_tables.append(table_name)
                    comment_statements.extend(ddl_result.comment_sqls)
            except Exception as exc:
                error_msg = f'生成表 {table_name} 的SQL失败: {str(exc)}'
                errors.append(error_msg)
                logger.error(error_msg)

        if sql_statements or (
            create_schema_if_not_exists and effective_schema and db_type == 'dameng'
        ):
            try:
                from core.database_manager.service import AsyncDatabaseManagerService

                db_service = await AsyncDatabaseManagerService.create(db_config)

                if create_schema_if_not_exists and effective_database:
                    await FormTableCreateService._ensure_target_database_exists(
                        db_service,
                        db_type=db_type,
                        database=effective_database,
                        create_if_not_exists=True,
                    )

                if (
                    create_schema_if_not_exists
                    and effective_schema
                    and db_type == 'dameng'
                ):
                    created = await db_service.create_schema(
                        effective_schema,
                        effective_database or None,
                    )
                    if not created:
                        errors.append(
                            f'创建达梦 Schema [{effective_schema}] 失败'
                        )

                if sql_statements:
                    full_sql = '\n\n'.join(sql_statements)
                    logger.info(
                        'FormTableCreateService - 执行 DDL，共 %d 段，db=%s type=%s',
                        len(sql_statements),
                        db_config,
                        db_type,
                    )
                    result = await db_service.execute_ddl(
                        full_sql,
                        effective_database or None,
                        effective_schema or None,
                    )
                    if not result.get('success', False):
                        error_msg = result.get('message', '执行DDL失败')
                        errors.append(
                            f'[{db_config}/{db_type}] {error_msg}; SQL开头: {full_sql[:200]}...'
                        )
                        logger.error('DDL执行失败: %s', error_msg)
                    elif comment_statements:
                        try:
                            comment_sql = '\n'.join(comment_statements)
                            comment_result = await db_service.execute_ddl(
                                comment_sql,
                                effective_database or None,
                                effective_schema or None,
                            )
                            if not comment_result.get('success', False):
                                logger.warning(
                                    '字段注释执行失败: %s',
                                    comment_result.get('message', '未知错误'),
                                )
                        except Exception as comment_error:
                            logger.warning(
                                '执行字段注释时发生异常: %s', comment_error
                            )
            except Exception as exc:
                error_msg = f'执行DDL时发生异常: {str(exc)}'
                errors.append(error_msg)
                logger.exception(error_msg)

        all_tables_ready = len(errors) == 0 and (
            len(created_tables) > 0 or len(skipped_tables) > 0
        )

        return {
            'success': all_tables_ready,
            'all_tables_ready': all_tables_ready,
            'created_tables': created_tables,
            'skipped_tables': skipped_tables,
            'errors': errors,
            'sql_statements': sql_statements,
            'total_tables': len(prepared_tables),
            'db_name': db_config,
            'db_type': db_type,
            'schema_name': effective_schema,
            'database': effective_database,
        }
