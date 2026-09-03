"""数据节点-删除：按条件软删除动态表记录"""
from typing import Any, Dict, Optional
from online_dev.workflow.node_handlers import BaseNodeHandler, _resolve_expr


class DataDeleteHandler(BaseNodeHandler):
    node_type = "data_delete"

    async def execute(self, db, instance, node, context):
        config = node.get("config", {})
        table_name = config.get("tableName")
        where = config.get("where", {})

        form_data = context.get("form_data", {})
        node_ctx = instance.node_context or {}
        where_vals = {k: _resolve_expr(v, form_data, node_ctx) for k, v in where.items()}

        # TODO: 对接 FormDataService.delete_records(table_name, where_vals)
        return None
