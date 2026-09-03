"""数据节点-新增：往动态表写入一条记录"""
from typing import Any, Dict, Optional
from online_dev.workflow.node_handlers import BaseNodeHandler, _resolve_expr


class DataCreateHandler(BaseNodeHandler):
    node_type = "data_create"

    async def execute(self, db, instance, node, context):
        config = node.get("config", {})
        table_name = config.get("tableName")
        field_map = config.get("fieldMap", {})

        form_data = context.get("form_data", {})
        node_ctx = instance.node_context or {}
        row_data = {}
        for col, expr in field_map.items():
            row_data[col] = _resolve_expr(expr, form_data, node_ctx)

        # TODO: 对接 core/form_data_manager 动态建表写入
        # await FormDataService.create_record(table_name, row_data)
        return None
