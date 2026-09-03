"""数据节点-更新：按条件更新动态表记录"""
from typing import Any, Dict, Optional
from online_dev.workflow.node_handlers import BaseNodeHandler, _resolve_expr


class DataUpdateHandler(BaseNodeHandler):
    node_type = "data_update"

    async def execute(self, db, instance, node, context):
        config = node.get("config", {})
        table_name = config.get("tableName")
        where = config.get("where", {})
        field_map = config.get("fieldMap", {})

        form_data = context.get("form_data", {})
        node_ctx = instance.node_context or {}
        where_vals = {k: _resolve_expr(v, form_data, node_ctx) for k, v in where.items()}
        update_vals = {k: _resolve_expr(v, form_data, node_ctx) for k, v in field_map.items()}

        # TODO: 对接 FormDataService.update_records(table_name, where_vals, update_vals)
        return None
