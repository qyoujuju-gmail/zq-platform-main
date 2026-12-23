#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
表单 AI 辅助服务

复用 TextToSchemaNode、FormDatabaseDesignNode、FormDatabaseCreateNode、FormUIDesignNode
"""
from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.nodes.base import NodeContext
from ai_platform.nodes.builtin.form_database_create_node import FormDatabaseCreateNode
from ai_platform.nodes.builtin.form_database_design_node import FormDatabaseDesignNode
from ai_platform.nodes.builtin.form_ui_design_node import FormUIDesignNode
from ai_platform.nodes.builtin.text_to_form_ui_node import TextToFormUINode
from ai_platform.nodes.builtin.text_to_schema_node import TextToSchemaNode
from core.database_connection.resolver import ConnectionResolver
from core.database_manager.ddl_builder import (
    ensure_system_fields,
    normalize_db_type,
    normalize_foreign_key_name,
    preview_fields_for_frontend,
    sanitize_field_comment,
)

logger = logging.getLogger(__name__)

SYSTEM_FIELD_NAMES = frozenset({
    'sys_create_datetime', 'sys_update_datetime',
    'sys_creator_id', 'sys_modifier_id', 'sys_dept_id',
})


def _strip_foreign_key_from_fields(
    fields: List[Dict[str, Any]],
    foreign_key: str,
) -> List[Dict[str, Any]]:
    if not foreign_key:
        return list(fields or [])
    return [
        field for field in (fields or [])
        if isinstance(field, dict) and field.get('name') != foreign_key
    ]


def _build_foreign_key_field(foreign_key: str) -> Dict[str, Any]:
    return {
        'name': foreign_key,
        'type': 'varchar',
        'maxLength': 36,
        'comment': '',
        'nullable': False,
        'isPrimaryKey': False,
    }


def _insert_foreign_key_preview_field(
    fields: List[Dict[str, Any]],
    foreign_key: str,
) -> List[Dict[str, Any]]:
    if not foreign_key or any(f.get('name') == foreign_key for f in fields):
        return list(fields or [])

    result = list(fields or [])
    fk_field = _build_foreign_key_field(foreign_key)
    id_index = next((i for i, f in enumerate(result) if f.get('name') == 'id'), -1)
    insert_at = id_index + 1 if id_index >= 0 else 0
    result.insert(insert_at, fk_field)
    return result


def _ensure_foreign_key_field(table: Dict[str, Any], parent_table_name: str = '') -> None:
    """建表前补全从表外键列（固定为 {主表名}_id）。"""
    if table.get('type') != 'sub':
        return

    foreign_key = normalize_foreign_key_name(parent_table_name)
    if not foreign_key:
        return

    table['foreignKey'] = foreign_key
    fields = _strip_foreign_key_from_fields(table.get('fields') or [], foreign_key)
    table['fields'] = fields
    fields.append(_build_foreign_key_field(foreign_key))


def _merge_table_meta(
    table: Dict[str, Any],
    *,
    db_connection: str,
    db_type: str,
    database: str = '',
    schema_name: str = '',
) -> None:
    meta = dict(table.get('meta') or {})
    meta['dbName'] = db_connection
    meta['dbType'] = db_type
    if database:
        meta['database'] = database
    if schema_name:
        meta['schema'] = schema_name
    table['meta'] = meta


def _build_grid_item(
    children_batch: List[Dict[str, Any]],
    *,
    columns_count: int,
    col_span: int,
    gutter: int,
) -> Dict[str, Any]:
    columns = []
    for index in range(columns_count):
        child = children_batch[index] if index < len(children_batch) else None
        columns.append({
            'span': col_span,
            'children': [child] if child else [],
        })
    return {
        'id': str(uuid.uuid4()).replace('-', ''),
        'type': 'grid',
        'label': '',
        'columns': columns,
        'props': {
            'gutter': gutter,
            'justify': 'start',
            'align': 'top',
        },
    }


def _convert_grid_layout_to_grid(item: Dict[str, Any]) -> List[Dict[str, Any]]:
    """将 FormUIDesignNode 的 grid-layout 转为表单设计器识别的 grid 结构。"""
    if item.get('type') != 'grid-layout':
        return [item]

    children = [c for c in (item.get('children') or []) if isinstance(c, dict)]
    if not children:
        return []

    props = item.get('props') or {}
    columns_count = max(int(props.get('columns', 2) or 2), 1)
    gutter = int(props.get('gap', 12) or 12)
    col_span = 24 // columns_count

    result: List[Dict[str, Any]] = []
    batch: List[Dict[str, Any]] = []

    for child in children:
        child_span = int(child.get('colSpan', col_span) or col_span)
        clean_child = {key: value for key, value in child.items() if key != 'colSpan'}

        if child_span >= 24:
            if batch:
                result.append(_build_grid_item(
                    batch,
                    columns_count=columns_count,
                    col_span=col_span,
                    gutter=gutter,
                ))
                batch = []
            result.append(clean_child)
            continue

        batch.append(clean_child)
        if len(batch) >= columns_count:
            result.append(_build_grid_item(
                batch,
                columns_count=columns_count,
                col_span=col_span,
                gutter=gutter,
            ))
            batch = []

    if batch:
        result.append(_build_grid_item(
            batch,
            columns_count=columns_count,
            col_span=col_span,
            gutter=gutter,
        ))

    return result


FULL_WIDTH_FORM_ITEM_TYPES = frozenset({
    'sub-table',
    'textarea',
    'rich-text',
    'code-editor',
    'divider',
    'title',
    'alert',
    'spacer',
    'collapse',
    'zq-collapse',
    'tabs',
    'zq-tabs',
    'steps',
    'button-dropdown',
})


def _infer_grid_columns_from_col_span(col_span: int) -> int:
    if col_span <= 0 or col_span >= 24:
        return 1
    if 24 % col_span == 0:
        return 24 // col_span
    return 1


def _strip_col_span(item: Dict[str, Any]) -> Dict[str, Any]:
    return {key: value for key, value in item.items() if key != 'colSpan'}


def _convert_flat_colspan_to_grid_rows(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """将顶层扁平 colSpan 字段分组为设计器识别的 grid 结构。"""
    result: List[Dict[str, Any]] = []
    batch: List[Dict[str, Any]] = []
    batch_col_span = 12
    batch_columns = 2

    def flush_batch() -> None:
        nonlocal batch, batch_col_span, batch_columns
        if not batch:
            return
        grid_layout = {
            'id': str(uuid.uuid4()).replace('-', ''),
            'type': 'grid-layout',
            'label': '',
            'props': {
                'columns': batch_columns,
                'gap': 16,
            },
            'children': batch,
        }
        result.extend(_convert_grid_layout_to_grid(grid_layout))
        batch = []

    for item in items:
        if not isinstance(item, dict):
            continue

        item_type = str(item.get('type') or '')

        if item_type in ('grid', 'grid-layout'):
            flush_batch()
            result.extend(_convert_grid_layout_to_grid(item))
            continue

        col_span = int(item.get('colSpan', 0) or 0)
        is_full_width = (
            col_span >= 24
            or item_type in FULL_WIDTH_FORM_ITEM_TYPES
            or col_span <= 0
        )

        if is_full_width:
            flush_batch()
            result.append(_strip_col_span(item))
            continue

        columns = _infer_grid_columns_from_col_span(col_span)
        if batch and (col_span != batch_col_span or columns != batch_columns):
            flush_batch()

        batch_col_span = col_span
        batch_columns = columns
        batch.append(item)

        if len(batch) >= batch_columns:
            flush_batch()

    flush_batch()
    return result


def _build_sub_table_item(sub_table: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    foreign_key = sub_table.get('foreignKey', '')
    children = []
    ui_node = FormUIDesignNode()

    for fld in sub_table.get('fields', []):
        name = fld.get('name', '')
        if name in FormUIDesignNode.SYSTEM_FIELDS or name in SYSTEM_FIELD_NAMES:
            continue
        form_item = ui_node._generate_form_item(fld)
        if not form_item:
            continue
        is_system = (
            fld.get('isPrimaryKey')
            or name.lower() == 'id'
            or (foreign_key and name == foreign_key)
        )
        if is_system:
            form_item.setdefault('props', {})['disabled'] = True
            form_item['isSystemField'] = True
        children.append(form_item)

    if not children:
        return None

    return {
        'id': str(uuid.uuid4()).replace('-', ''),
        'type': 'sub-table',
        'label': sub_table.get('alias') or sub_table.get('tableName', ''),
        'field': sub_table.get('tableName', ''),
        'props': {
            'border': True,
            'stripe': True,
            'size': 'default',
        },
        'children': children,
        'colSpan': 24,
    }


def _collect_sub_table_fields(items: List[Dict[str, Any]]) -> set:
    """递归收集 items 树中已存在的 sub-table field（tableName）。"""
    fields: set = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        if item.get('type') == 'sub-table':
            field = str(item.get('field') or '').strip()
            if field:
                fields.add(field)
        children = item.get('children')
        if isinstance(children, list):
            fields.update(_collect_sub_table_fields(children))
        for column in item.get('columns') or []:
            if isinstance(column, dict) and isinstance(column.get('children'), list):
                fields.update(_collect_sub_table_fields(column['children']))
        for tab in item.get('items') or []:
            if isinstance(tab, dict) and isinstance(tab.get('children'), list):
                fields.update(_collect_sub_table_fields(tab['children']))
    return fields


def _dedupe_sub_tables(items: List[Dict[str, Any]], seen: Optional[set] = None) -> None:
    """按 field 去重 sub-table，保留 DFS 遍历中首次出现的节点。"""
    if seen is None:
        seen = set()
    index = 0
    while index < len(items):
        item = items[index]
        if not isinstance(item, dict):
            index += 1
            continue
        if item.get('type') == 'sub-table':
            field = str(item.get('field') or '').strip()
            if field and field in seen:
                items.pop(index)
                continue
            if field:
                seen.add(field)
        children = item.get('children')
        if isinstance(children, list):
            _dedupe_sub_tables(children, seen)
        for column in item.get('columns') or []:
            if isinstance(column, dict) and isinstance(column.get('children'), list):
                _dedupe_sub_tables(column['children'], seen)
        for tab in item.get('items') or []:
            if isinstance(tab, dict) and isinstance(tab.get('children'), list):
                _dedupe_sub_tables(tab['children'], seen)
        index += 1


def _append_missing_sub_tables(
    items: List[Dict[str, Any]],
    table_configs: List[Dict[str, Any]],
) -> None:
    """补全 table_configs 中缺失的 sub-table（仅追加树中尚未存在的从表）。"""
    existing_sub_fields = _collect_sub_table_fields(items)
    for sub in table_configs:
        if not isinstance(sub, dict) or sub.get('type') != 'sub':
            continue
        sub_name = str(sub.get('tableName') or '').strip()
        if sub_name and sub_name not in existing_sub_fields:
            sub_item = _build_sub_table_item(sub)
            if sub_item:
                items.append(sub_item)
                existing_sub_fields.add(sub_name)


def _normalize_form_items_for_designer(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """将 AI 节点输出规范为表单设计器可识别的 items 结构。"""
    normalized: List[Dict[str, Any]] = []
    for item in items:
        if isinstance(item, dict):
            normalized.extend(_convert_grid_layout_to_grid(item))
    normalized = _convert_flat_colspan_to_grid_rows(normalized)
    _dedupe_sub_tables(normalized)
    _normalize_form_item_tree(normalized)
    return normalized


def _normalize_form_item_tree(items: List[Dict[str, Any]]) -> None:
    """将 FormUIDesignNode 的 rules 同步为前端设计器使用的 props.required。"""
    for item in items:
        if not isinstance(item, dict):
            continue
        props = item.setdefault('props', {})
        if not props.get('required'):
            for rule in item.get('rules') or []:
                if isinstance(rule, dict) and rule.get('required'):
                    props['required'] = True
                    break
        children = item.get('children')
        if isinstance(children, list):
            _normalize_form_item_tree(children)
        columns = item.get('columns')
        if isinstance(columns, list):
            for column in columns:
                if isinstance(column, dict) and isinstance(column.get('children'), list):
                    _normalize_form_item_tree(column['children'])


class FormAIService:
    """表单设计 AI 辅助服务"""

    @classmethod
    async def generate_schema(
        cls,
        db: AsyncSession,
        *,
        user_description: str,
        db_connection: str,
        database: str = '',
        schema_name: str = '',
        model_id: str,
        form_type: str = 'normal',
        conversation_history: Optional[List[Dict[str, str]]] = None,
        current_schema: Optional[Dict[str, Any]] = None,
        attachments: Optional[List[Dict[str, str]]] = None,
        enable_thinking: bool = True,
    ) -> Dict[str, Any]:
        description = (user_description or '').strip()
        if not description and not attachments:
            raise ValueError('请输入业务需求描述或上传图片/文件')
        if not model_id:
            raise ValueError('请选择 AI 模型')

        db_type = await cls._resolve_db_type(db, db_connection)

        node = TextToSchemaNode()
        node.config = {
            'user_description': description,
            'model_id': model_id,
            'db_type': db_type,
            'conversation_history': conversation_history or [],
            'current_schema': current_schema,
            'attachments': attachments or [],
            'enable_thinking': enable_thinking,
        }
        context = NodeContext(
            workflow_run_id='temp_form_ai_schema',
            node_config=node.config,
            variables={},
            db_session=db,
        )
        result = await node.execute_async(context)
        if not result.success:
            raise ValueError(result.error or '生成失败')

        schema_result = result.output or {}
        table_configs = await cls._build_table_configs(
            db=db,
            schema_result=schema_result,
            db_connection=db_connection,
            database=database,
            schema_name=schema_name,
            db_type=db_type,
        )

        schema_snapshot = cls._build_schema_snapshot(schema_result)

        return {
            'thought': schema_result.get('thought', ''),
            'table_configs': table_configs,
            'form_type': form_type,
            'schema_snapshot': schema_snapshot,
        }

    @classmethod
    async def generate_schema_stream(
        cls,
        db: AsyncSession,
        *,
        user_description: str,
        db_connection: str,
        database: str = '',
        schema_name: str = '',
        model_id: str,
        form_type: str = 'normal',
        conversation_history: Optional[List[Dict[str, str]]] = None,
        current_schema: Optional[Dict[str, Any]] = None,
        attachments: Optional[List[Dict[str, str]]] = None,
        enable_thinking: bool = True,
    ):
        """流式生成表结构，产出 thought / complete / error 事件。"""
        description = (user_description or '').strip()
        if not description and not attachments:
            yield {'type': 'error', 'message': '请输入业务需求描述或上传图片/文件'}
            return
        if not model_id:
            yield {'type': 'error', 'message': '请选择 AI 模型'}
            return

        db_type = await cls._resolve_db_type(db, db_connection)

        node = TextToSchemaNode()
        node.config = {
            'user_description': description,
            'model_id': model_id,
            'db_type': db_type,
            'conversation_history': conversation_history or [],
            'current_schema': current_schema,
            'attachments': attachments or [],
            'enable_thinking': enable_thinking,
        }
        context = NodeContext(
            workflow_run_id='temp_form_ai_schema_stream',
            node_config=node.config,
            variables={},
            db_session=db,
        )

        async for event in node.stream_events_async(context):
            if event.get('type') != 'complete':
                yield event
                continue

            if event.get('intent') == 'chat':
                yield {
                    'type': 'complete',
                    'intent': 'chat',
                    'thought': event.get('reply', ''),
                    'reasoning': event.get('reasoning', ''),
                }
                continue

            schema_result = event.get('data') or {}
            table_configs = await cls._build_table_configs(
                db=db,
                schema_result=schema_result,
                db_connection=db_connection,
                database=database,
                schema_name=schema_name,
                db_type=db_type,
            )
            schema_snapshot = cls._build_schema_snapshot(schema_result)
            yield {
                'type': 'complete',
                'intent': 'design',
                'thought': schema_result.get('thought', ''),
                'reasoning': event.get('reasoning', ''),
                'table_configs': table_configs,
                'form_type': form_type,
                'schema_snapshot': schema_snapshot,
            }

    @classmethod
    def _build_schema_snapshot(cls, schema_result: Dict[str, Any]) -> Dict[str, Any]:
        main_table = schema_result.get('main_table') or {}
        return {
            'main_table': {
                'table_name': main_table.get('table_name', ''),
                'alias': main_table.get('alias', ''),
                'fields': list(main_table.get('fields') or []),
            },
            'sub_tables': list(schema_result.get('sub_tables') or []),
        }

    @classmethod
    async def create_tables(
        cls,
        db: AsyncSession,
        *,
        table_configs: List[Dict[str, Any]],
        db_connection: str = '',
        database: str = '',
        schema_name: str = '',
        if_exists: str = 'error',
        create_schema_if_not_exists: bool = True,
    ) -> Dict[str, Any]:
        if not table_configs:
            raise ValueError('表配置不能为空')

        main_table = next((t for t in table_configs if t.get('type') == 'main'), None)
        if not main_table:
            raise ValueError('缺少主表配置')

        db_config = db_connection or main_table.get('meta', {}).get('dbName', 'default')

        from online_dev.form_manager.table_create_service import FormTableCreateService

        result = await FormTableCreateService.create_tables_from_configs(
            db,
            table_configs=table_configs,
            db_config=db_config,
            database=database or main_table.get('meta', {}).get('database', ''),
            schema_name=schema_name or main_table.get('meta', {}).get('schema', ''),
            if_exists=if_exists,
            create_schema_if_not_exists=create_schema_if_not_exists,
            meta_db_type=main_table.get('meta', {}).get('dbType', ''),
        )
        if result.get('errors') and not result.get('all_tables_ready'):
            raise ValueError('; '.join(result['errors']) or '建表失败')
        return result

    @classmethod
    async def generate_form_ui(
        cls,
        db: AsyncSession,
        *,
        table_configs: List[Dict[str, Any]],
        form_name: str = '',
        form_code: str = '',
    ) -> Dict[str, Any]:
        if not table_configs:
            raise ValueError('表配置不能为空')

        main_table = next((t for t in table_configs if t.get('type') == 'main'), None)
        if not main_table:
            raise ValueError('缺少主表配置')

        database_design = {
            'type': 'main',
            'table': cls._to_create_table_format(main_table),
            'dbConfig': main_table.get('meta', {}).get('dbName', 'default'),
        }

        node = FormUIDesignNode()
        node.config = {
            'database_design': database_design,
            'form_name': form_name or main_table.get('alias', main_table.get('tableName', '')),
            'form_code': form_code or main_table.get('tableName', ''),
            'require_confirmation': False,
            'hide_system_fields': True,
            'enable_grouping': True,
        }
        context = NodeContext(
            workflow_run_id='temp_form_ai_form_ui',
            node_config=node.config,
            variables={},
            db_session=db,
        )
        result = node.execute(context)
        if not result.success:
            raise ValueError(result.error or '表单 UI 生成失败')

        form_ui = result.output or {}
        items = list(form_ui.get('items', []))

        items = _normalize_form_items_for_designer(items)
        _append_missing_sub_tables(items, table_configs)
        form_ui['items'] = items
        form_ui['tableConfigs'] = table_configs

        return {
            'form_ui_design': form_ui,
            'items': items,
            'field_count': result.output_variables.get('field_count', 0) if result.output_variables else 0,
            'group_count': result.output_variables.get('group_count', 0) if result.output_variables else 0,
        }

    @classmethod
    async def generate_form_ui_chat(
        cls,
        db: AsyncSession,
        *,
        user_description: str,
        model_id: str,
        table_configs: List[Dict[str, Any]],
        form_name: str = '',
        form_code: str = '',
        conversation_history: Optional[List[Dict[str, str]]] = None,
        current_form_ui: Optional[Dict[str, Any]] = None,
        initial: bool = False,
    ) -> Dict[str, Any]:
        description = (user_description or '').strip()
        current_items = (current_form_ui or {}).get('items') or []
        use_rule_engine = initial or (
            not current_items and not (conversation_history or [])
        )

        if use_rule_engine:
            rule_result = await cls.generate_form_ui(
                db,
                table_configs=table_configs,
                form_name=form_name,
                form_code=form_code,
            )
            layout = rule_result.get('form_ui_design', {}).get('layout', {})
            return {
                'thought': '已根据表结构自动生成初始表单布局，可继续通过对话调整。',
                'layout': layout,
                'items': rule_result.get('items', []),
                'form_ui_design': rule_result.get('form_ui_design', {}),
            }

        if not description:
            raise ValueError('请输入表单设计需求描述')
        if not model_id:
            raise ValueError('请选择 AI 模型')

        node = TextToFormUINode()
        node.config = {
            'user_description': description,
            'model_id': model_id,
            'table_configs': table_configs,
            'conversation_history': conversation_history or [],
            'current_form_ui': current_form_ui,
        }
        context = NodeContext(
            workflow_run_id='temp_form_ai_form_ui_chat',
            node_config=node.config,
            variables={},
            db_session=db,
        )
        result = await node.execute_async(context)
        if not result.success:
            raise ValueError(result.error or '表单 UI 生成失败')

        payload = result.output or {}
        items = _normalize_form_items_for_designer(list(payload.get('items') or []))
        _append_missing_sub_tables(items, table_configs)

        layout = payload.get('layout') or {}
        form_ui_design = {
            'formCode': form_code,
            'formName': form_name,
            'layout': layout,
            'items': items,
            'tableConfigs': table_configs,
        }

        return {
            'thought': payload.get('thought', ''),
            'layout': layout,
            'items': items,
            'form_ui_design': form_ui_design,
        }

    @classmethod
    async def generate_form_ui_chat_stream(
        cls,
        db: AsyncSession,
        *,
        user_description: str,
        model_id: str,
        table_configs: List[Dict[str, Any]],
        form_name: str = '',
        form_code: str = '',
        conversation_history: Optional[List[Dict[str, str]]] = None,
        current_form_ui: Optional[Dict[str, Any]] = None,
        initial: bool = False,
        enable_thinking: bool = True,
    ):
        """流式生成/修改表单 UI，产出 thought / complete / error 事件。"""
        description = (user_description or '').strip()
        current_items = (current_form_ui or {}).get('items') or []
        use_rule_engine = initial or (
            not current_items and not (conversation_history or [])
        )

        if use_rule_engine:
            result = await cls.generate_form_ui_chat(
                db,
                user_description=user_description,
                model_id=model_id,
                table_configs=table_configs,
                form_name=form_name,
                form_code=form_code,
                conversation_history=conversation_history,
                current_form_ui=current_form_ui,
                initial=initial,
            )
            yield {'type': 'complete', **result}
            return

        if not description:
            yield {'type': 'error', 'message': '请输入表单设计需求描述'}
            return
        if not model_id:
            yield {'type': 'error', 'message': '请选择 AI 模型'}
            return

        from ai_platform.nodes.base import NodeContext
        from ai_platform.nodes.builtin.text_to_form_ui_node import TextToFormUINode

        node = TextToFormUINode()
        node.config = {
            'user_description': description,
            'model_id': model_id,
            'table_configs': table_configs,
            'conversation_history': conversation_history or [],
            'current_form_ui': current_form_ui,
            'enable_thinking': enable_thinking,
        }
        context = NodeContext(
            workflow_run_id='temp_form_ai_form_ui_chat_stream',
            node_config=node.config,
            variables={},
            db_session=db,
        )

        async for event in node.stream_events_async(context):
            if event.get('type') != 'complete':
                yield event
                continue

            if event.get('intent') == 'chat':
                yield {
                    'type': 'complete',
                    'intent': 'chat',
                    'thought': event.get('reply', ''),
                    'reasoning': event.get('reasoning', ''),
                }
                continue

            payload = event.get('data') or {}
            items = _normalize_form_items_for_designer(list(payload.get('items') or []))
            _append_missing_sub_tables(items, table_configs)

            layout = payload.get('layout') or {}
            form_ui_design = {
                'formCode': form_code,
                'formName': form_name,
                'layout': layout,
                'items': items,
                'tableConfigs': table_configs,
            }
            yield {
                'type': 'complete',
                'intent': 'design',
                'thought': payload.get('thought', ''),
                'reasoning': event.get('reasoning', ''),
                'layout': layout,
                'items': items,
                'form_ui_design': form_ui_design,
            }

    @classmethod
    async def generate_form_script(
        cls,
        db: AsyncSession,
        *,
        script_scenario: str,
        user_description: str,
        model_id: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        current_script: str = '',
        form_fields: Optional[List[Dict[str, Any]]] = None,
        table_configs: Optional[List[Dict[str, Any]]] = None,
        context: Optional[Dict[str, Any]] = None,
        enable_thinking: bool = True,
    ) -> Dict[str, Any]:
        """同步生成/修改表单脚本。"""
        result: Dict[str, Any] = {
            'intent': 'chat',
            'thought': '',
            'reasoning': '',
            'script_code': '',
            'script_document': '',
            'edit_mode': None,
            'replacements': [],
        }
        async for event in cls.generate_form_script_stream(
            db,
            script_scenario=script_scenario,
            user_description=user_description,
            model_id=model_id,
            conversation_history=conversation_history,
            current_script=current_script,
            form_fields=form_fields,
            table_configs=table_configs,
            context=context,
            enable_thinking=enable_thinking,
        ):
            if event.get('type') == 'error':
                raise ValueError(event.get('message', '生成失败'))
            if event.get('type') == 'complete':
                result = {
                    'intent': event.get('intent', 'code'),
                    'thought': event.get('thought', ''),
                    'reasoning': event.get('reasoning', ''),
                    'script_code': event.get('script_code', ''),
                    'script_document': event.get('script_document', ''),
                    'edit_mode': event.get('edit_mode'),
                    'replacements': event.get('replacements') or [],
                }
        return result

    @classmethod
    async def generate_form_script_stream(
        cls,
        db: AsyncSession,
        *,
        script_scenario: str,
        user_description: str,
        model_id: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        current_script: str = '',
        form_fields: Optional[List[Dict[str, Any]]] = None,
        table_configs: Optional[List[Dict[str, Any]]] = None,
        context: Optional[Dict[str, Any]] = None,
        enable_thinking: bool = True,
    ):
        """流式生成/修改表单脚本，产出 thought / complete / error 事件。"""
        description = (user_description or '').strip()
        if not description:
            yield {'type': 'error', 'message': '请输入脚本需求描述'}
            return
        if not model_id:
            yield {'type': 'error', 'message': '请选择 AI 模型'}
            return

        from ai_platform.nodes.base import NodeContext
        from ai_platform.nodes.builtin.text_to_form_script_node import (
            TextToFormScriptNode,
        )

        node = TextToFormScriptNode()
        node.config = {
            'script_scenario': script_scenario,
            'user_description': description,
            'model_id': model_id,
            'conversation_history': conversation_history or [],
            'current_script': current_script or '',
            'form_fields': form_fields or [],
            'table_configs': table_configs or [],
            'context': context or {},
            'enable_thinking': enable_thinking,
        }
        node_context = NodeContext(
            workflow_run_id='temp_form_ai_form_script_stream',
            node_config=node.config,
            variables={},
            db_session=db,
        )

        async for event in node.stream_events_async(node_context):
            yield event

    @classmethod
    async def generate_custom_block_script(
        cls,
        db: AsyncSession,
        *,
        user_description: str,
        model_id: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        current_script: str = '',
        form_fields: Optional[List[Dict[str, Any]]] = None,
        table_configs: Optional[List[Dict[str, Any]]] = None,
        form_name: str = '',
        form_code: str = '',
        block_label: str = '',
        enable_thinking: bool = True,
    ) -> Dict[str, Any]:
        """同步生成/修改自定义区块脚本（兼容别名）。"""
        result = await cls.generate_form_script(
            db,
            script_scenario='custom_block',
            user_description=user_description,
            model_id=model_id,
            conversation_history=conversation_history,
            current_script=current_script,
            form_fields=form_fields,
            table_configs=table_configs,
            context={
                'form_name': form_name,
                'form_code': form_code,
                'block_label': block_label,
            },
            enable_thinking=enable_thinking,
        )
        return {
            'intent': result.get('intent', 'code'),
            'thought': result.get('thought', ''),
            'reasoning': result.get('reasoning', ''),
            'script_document': result.get('script_document', ''),
            'edit_mode': result.get('edit_mode'),
            'replacements': result.get('replacements') or [],
        }

    @classmethod
    async def generate_custom_block_script_stream(
        cls,
        db: AsyncSession,
        *,
        user_description: str,
        model_id: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        current_script: str = '',
        form_fields: Optional[List[Dict[str, Any]]] = None,
        table_configs: Optional[List[Dict[str, Any]]] = None,
        form_name: str = '',
        form_code: str = '',
        block_label: str = '',
        enable_thinking: bool = True,
    ):
        """流式生成/修改自定义区块脚本（兼容别名）。"""
        async for event in cls.generate_form_script_stream(
            db,
            script_scenario='custom_block',
            user_description=user_description,
            model_id=model_id,
            conversation_history=conversation_history,
            current_script=current_script,
            form_fields=form_fields,
            table_configs=table_configs,
            context={
                'form_name': form_name,
                'form_code': form_code,
                'block_label': block_label,
            },
            enable_thinking=enable_thinking,
        ):
            yield event

    @classmethod
    async def _build_table_configs(
        cls,
        db: AsyncSession,
        *,
        schema_result: Dict[str, Any],
        db_connection: str,
        database: str,
        schema_name: str,
        db_type: str,
    ) -> List[Dict[str, Any]]:
        design_node = FormDatabaseDesignNode()
        table_configs: List[Dict[str, Any]] = []

        main = schema_result.get('main_table', {})
        main_result = await cls._process_table_design(
            design_node=design_node,
            db=db,
            design_mode='main',
            table_name=main.get('table_name', ''),
            fields=main.get('fields', []),
            db_connection=db_connection,
            database=database,
            schema_name=schema_name,
            db_type=db_type,
        )
        if not main_result['success']:
            raise ValueError(main_result.get('error', '主表标准化失败'))

        main_config = main_result['table']
        main_config['alias'] = main.get('alias', main_config.get('tableName', ''))
        _merge_table_meta(
            main_config,
            db_connection=db_connection,
            db_type=db_type,
            database=database,
            schema_name=schema_name,
        )
        table_configs.append(main_config)
        main_table_name = main_config.get('tableName', '')
        from online_dev.form_data_manager.pk_resolve import resolve_table_pk

        main_pk_field, _ = resolve_table_pk(main_config)

        for sub in schema_result.get('sub_tables', []):
            foreign_key = normalize_foreign_key_name(main_table_name)
            sub_fields = _strip_foreign_key_from_fields(
                sub.get('fields', []),
                foreign_key,
            )
            sub_result = await cls._process_table_design(
                design_node=design_node,
                db=db,
                design_mode='sub',
                table_name=sub.get('table_name', ''),
                fields=sub_fields,
                db_connection=db_connection,
                database=database,
                schema_name=schema_name,
                db_type=db_type,
                parent_table=main_table_name,
                foreign_key=foreign_key,
            )
            if not sub_result['success']:
                raise ValueError(sub_result.get('error', '从表标准化失败'))

            sub_config = sub_result['table']
            sub_config['alias'] = sub.get('alias', sub_config.get('tableName', ''))
            sub_config['foreignKey'] = foreign_key
            sub_config['relatedField'] = main_pk_field
            sub_config['relationType'] = sub.get('relation_type', 'one-to-many')
            sub_config['fields'] = _strip_foreign_key_from_fields(
                sub_config.get('fields', []),
                foreign_key,
            )
            _merge_table_meta(
                sub_config,
                db_connection=db_connection,
                db_type=db_type,
                database=database,
                schema_name=schema_name,
            )
            table_configs.append(sub_config)

        return table_configs

    @classmethod
    async def _process_table_design(
        cls,
        *,
        design_node: FormDatabaseDesignNode,
        db: AsyncSession,
        design_mode: str,
        table_name: str,
        fields: List[Dict[str, Any]],
        db_connection: str,
        database: str,
        schema_name: str,
        db_type: str,
        parent_table: str = '',
        foreign_key: str = '',
    ) -> Dict[str, Any]:
        import json

        if design_mode == 'sub' and parent_table:
            foreign_key = normalize_foreign_key_name(parent_table)
            fields = _strip_foreign_key_from_fields(fields, foreign_key)

        config: Dict[str, Any] = {
            'design_mode': design_mode,
            'db_config': db_connection,
            'db_database': database,
            'db_schema': schema_name,
            'db_type': db_type,
            'auto_add_system_fields': True,
            'require_confirmation': False,
        }
        if design_mode == 'main':
            config['table_name'] = table_name
            config['fields'] = json.dumps(fields, ensure_ascii=False)
        else:
            config['sub_table_name'] = table_name
            config['sub_fields'] = json.dumps(fields, ensure_ascii=False)
            config['parent_table'] = parent_table
            config['foreign_key'] = foreign_key

        design_node.config = config
        context = NodeContext(
            workflow_run_id='temp_form_ai_db_design',
            node_config=config,
            variables={},
            db_session=db,
        )
        result = await design_node.execute_async(context)
        if not result.success:
            return {'success': False, 'error': result.error}

        database_design = result.output or {}
        table = database_design.get('table', {})
        return {'success': True, 'table': cls._table_to_frontend_format(table)}

    @classmethod
    def _table_to_frontend_format(cls, table: Dict[str, Any]) -> Dict[str, Any]:
        foreign_key = ''
        if table.get('type') == 'sub':
            foreign_key = table.get('foreignKey') or normalize_foreign_key_name(
                table.get('parentTable', ''),
            )
        fields = []
        for fld in preview_fields_for_frontend(
            table.get('fields', []),
            foreign_key=foreign_key,
        ):
            item = {
                'name': fld.get('name', ''),
                'type': fld.get('type', 'varchar'),
                'comment': fld.get('comment', ''),
                'nullable': fld.get('nullable', True),
                'isPrimaryKey': fld.get('isPrimaryKey', False),
            }
            if fld.get('maxLength') is not None:
                item['maxLength'] = fld['maxLength']
            if fld.get('precision') is not None:
                item['precision'] = fld['precision']
            if fld.get('scale') is not None:
                item['scale'] = fld['scale']
            fields.append(item)

        if foreign_key:
            fields = _insert_foreign_key_preview_field(fields, foreign_key)

        result = {
            'id': table.get('id') or str(uuid.uuid4()).replace('-', ''),
            'type': table.get('type', 'main'),
            'tableName': table.get('tableName', ''),
            'alias': table.get('alias', table.get('tableName', '')),
            'fields': fields,
            'meta': table.get('meta', {}),
        }
        if table.get('type') == 'sub':
            result['foreignKey'] = table.get('foreignKey', '')
            result['relatedField'] = table.get('relatedField', 'id')
            result['relationType'] = table.get('relationType', 'one-to-many')
        return result

    @classmethod
    def _to_create_table_format(cls, table: Dict[str, Any]) -> Dict[str, Any]:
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

    @classmethod
    def _build_sub_table_item(cls, sub_table: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        return _build_sub_table_item(sub_table)

    @classmethod
    async def _resolve_db_type(cls, db: AsyncSession, db_connection: str) -> str:
        try:
            conn_info = await ConnectionResolver.resolve(db_connection, db)
            return normalize_db_type(conn_info.db_type)
        except Exception as exc:
            logger.warning('FormAIService - 无法解析连接 %s: %s', db_connection, exc)
            return 'postgresql'
