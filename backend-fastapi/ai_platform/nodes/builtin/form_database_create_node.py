"""
数据库表创建节点

根据数据库设计配置实际创建Schema和表
"""
import logging
from typing import Any, Dict, List

from core.database_connection.resolver import ConnectionResolver
from core.database_manager.ddl_builder import normalize_db_type

from ..base import BaseNode, NodeContext, NodeResult
from ..registry import NodeRegistry
from ..utils.config_utils import resolve_object_config

logger = logging.getLogger(__name__)


@NodeRegistry.register
class FormDatabaseCreateNode(BaseNode):
    """
    数据库表创建节点

    根据数据库设计配置实际创建Schema和表
    """

    node_type = 'form_database_create'
    node_name = '数据库表创建'
    node_category = 'form'
    node_icon = 'database-zap'
    node_description = '根据设计配置实际创建数据库Schema和表'

    inputs = [
        {
            'name': 'database_design',
            'type': 'object',
            'description': '数据库设计配置',
            'required': True,
        },
        {
            'name': 'if_exists',
            'type': 'string',
            'description': '表已存在时的处理方式',
            'required': False,
        },
        {
            'name': 'create_schema_if_not_exists',
            'type': 'boolean',
            'description': '自动创建Schema',
            'required': False,
        },
    ]

    outputs = [
        {
            'name': 'creation_result',
            'type': 'object',
            'description': '创建结果',
        },
        {
            'name': 'all_tables_ready',
            'type': 'boolean',
            'description': '所有表是否就绪',
        },
    ]

    def execute(self, context: NodeContext) -> NodeResult:
        """执行节点（同步方法，通过运行异步方法实现）"""
        import asyncio

        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, self.execute_async(context))
                return future.result()
        return loop.run_until_complete(self.execute_async(context))

    async def _resolve_db_type(self, db_name: str, meta_db_type: str, context: NodeContext) -> str:
        configured = normalize_db_type(meta_db_type or 'postgresql')
        try:
            conn_info = await ConnectionResolver.resolve(db_name, context.db_session)
            resolved = normalize_db_type(conn_info.db_type)
            if configured != resolved:
                logger.warning(
                    'FormDatabaseCreateNode - db_type 不一致: meta=%s, 连接 %s 解析为 %s，以连接为准',
                    configured,
                    db_name,
                    resolved,
                )
            return resolved
        except Exception as exc:
            logger.warning(
                'FormDatabaseCreateNode - 无法解析连接 %s 的 db_type: %s，使用 meta.dbType=%s',
                db_name,
                exc,
                configured,
            )
            return configured

    async def execute_async(self, context: NodeContext) -> NodeResult:
        """异步执行节点"""
        try:
            database_design = resolve_object_config(
                context, self.config.get('database_design', '')
            )
            if_exists = context.resolve_template(self.config.get('if_exists', 'skip'))
            create_schema = self.config.get('create_schema_if_not_exists', True)

            node_schema_raw = self.config.get('db_schema', '')
            node_schema = context.resolve_template(node_schema_raw)
            node_database_raw = self.config.get('db_database', '')
            node_database = context.resolve_template(node_database_raw)
            logger.info(
                'FormDatabaseCreateNode - database: raw=%s resolved=%s schema: raw=%s resolved=%s',
                node_database_raw,
                node_database,
                node_schema_raw,
                node_schema,
            )

            if database_design is None:
                return NodeResult(
                    success=False,
                    error='数据库设计配置不能为空或解析失败',
                )

            design_type = database_design.get('type', '')
            db_config = database_design.get('dbConfig', 'default')

            if design_type in ['main', 'sub']:
                table_info = database_design.get('table', {})
                if not table_info:
                    return NodeResult(
                        success=False,
                        error='数据库设计配置中缺少 table 信息',
                    )
                all_tables = [table_info]
                main_table = table_info
            elif database_design.get('mainTable'):
                main_table = database_design.get('mainTable', {})
                sub_tables = database_design.get('subTables', [])
                all_tables = [main_table] + sub_tables
                _ = all_tables
            else:
                return NodeResult(
                    success=False,
                    error='数据库设计配置格式无效，需要包含 type+table 或 mainTable',
                )

            meta = main_table.get('meta', {})
            db_name = meta.get('dbName', db_config)
            database = node_database if node_database else meta.get('database', '')
            meta_schema = meta.get('schema', '')
            schema = node_schema if node_schema else meta_schema

            db_type = await self._resolve_db_type(
                db_name,
                meta.get('dbType', 'postgresql'),
                context,
            )

            from online_dev.form_manager.table_create_service import FormTableCreateService

            table_configs: List[Dict[str, Any]] = []
            if design_type in ['main', 'sub']:
                table_info = database_design.get('table', {})
                if table_info:
                    item = dict(table_info)
                    item['type'] = design_type
                    table_configs.append(item)
            else:
                main_copy = dict(main_table)
                main_copy['type'] = 'main'
                table_configs.append(main_copy)
                for sub in database_design.get('subTables', []):
                    sub_copy = dict(sub)
                    sub_copy['type'] = 'sub'
                    table_configs.append(sub_copy)

            creation_result = await FormTableCreateService.create_tables_from_configs(
                context.db_session,
                table_configs=table_configs,
                db_config=db_name,
                database=database,
                schema_name=schema,
                if_exists=if_exists,
                create_schema_if_not_exists=create_schema,
                meta_db_type=meta.get('dbType', ''),
            )

            if creation_result.get('errors'):
                return NodeResult(
                    success=False,
                    error=f'创建表时发生错误: {"; ".join(creation_result["errors"])}',
                    output=creation_result,
                    output_variables={
                        'creation_result': creation_result,
                        'all_tables_ready': creation_result.get('all_tables_ready', False),
                        'created_count': len(creation_result.get('created_tables', [])),
                        'error_count': len(creation_result.get('errors', [])),
                        'schema_name': schema,
                        'table_name': (
                            creation_result.get('created_tables', [None])[0]
                            or creation_result.get('skipped_tables', [None])[0]
                            or ''
                        ),
                        'db_name': db_name,
                        'db_type': db_type,
                    },
                )

            first_table_name = (
                creation_result.get('created_tables', [None])[0]
                or creation_result.get('skipped_tables', [None])[0]
                or ''
            )
            output_vars = {
                'creation_result': creation_result,
                'all_tables_ready': creation_result.get('all_tables_ready', False),
                'created_count': len(creation_result.get('created_tables', [])),
                'error_count': len(creation_result.get('errors', [])),
                'schema_name': schema,
                'table_name': first_table_name,
                'db_name': db_name,
                'db_type': db_type,
            }

            return NodeResult(
                success=True,
                output=creation_result,
                output_variables=output_vars,
            )

        except Exception as exc:
            logger.exception('数据库表创建节点执行失败: %s', exc)
            return NodeResult(
                success=False,
                error=f'节点执行失败: {str(exc)}',
            )

    @classmethod
    def get_config_schema(cls) -> Dict[str, Any]:
        """获取节点配置 Schema"""
        return {
            'type': 'object',
            'properties': {
                'db_schema': {
                    'type': 'string',
                    'title': '数据库 Schema（可选）',
                    'description': 'PostgreSQL/SQL Server schema 名称（如 public、app），支持变量如 {{schema_name}}。如果配置则优先使用此值，否则使用设计节点的 schema',
                    'default': '',
                    'x-component': 'SmartInput',
                },
                'db_database': {
                    'type': 'string',
                    'title': '目标数据库（可选）',
                    'description': 'PostgreSQL/MySQL/SQL Server 目标库名，支持变量。如果配置则优先使用此值，否则使用设计节点的 database',
                    'default': '',
                    'x-component': 'SmartInput',
                },
                'database_design': {
                    'type': 'string',
                    'title': '数据库设计配置',
                    'description': '从上一节点获取的数据库设计配置，支持变量引用如 {{database_design}}',
                    'required': True,
                    'x-component': 'Textarea',
                    'x-component-props': {
                        'placeholder': '请使用变量 {{database_design}}',
                        'rows': 4,
                    },
                },
                'if_exists': {
                    'type': 'string',
                    'title': '表已存在时',
                    'description': '表已存在时的处理方式',
                    'default': 'skip',
                    'enum': ['skip', 'error', 'replace'],
                    'x-component': 'Select',
                    'x-component-props': {
                        'placeholder': '请选择处理方式',
                        'options': [
                            {'label': '跳过（推荐）', 'value': 'skip'},
                            {'label': '报错', 'value': 'error'},
                            {'label': '删除重建（危险）', 'value': 'replace'},
                        ],
                    },
                },
                'create_schema_if_not_exists': {
                    'type': 'boolean',
                    'title': '自动创建Schema',
                    'description': 'Schema不存在时自动创建（PostgreSQL/SQL Server）',
                    'default': True,
                    'x-component': 'Switch',
                },
            },
            'required': ['database_design'],
        }
