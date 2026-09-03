"""数据节点-获取多条：读多条记录写入 instance.node_context"""
from typing import Any, Dict, Optional
from online_dev.workflow.node_handlers import BaseNodeHandler, _resolve_expr


class DataReadMultiHandler(BaseNodeHandler):
    node_type = "data_read_multi"

    async def execute(self, db, instance, node, context):
        config = node.get("config", {})
        table_name = config.get("tableName")
        where = config.get("where", {})
        limit = config.get("limit", 100)
        output_key = config.get("outputKey", "records")

        form_data = context.get("form_data", {})
        node_ctx = instance.node_context or {}
        where_vals = {k: _resolve_expr(v, form_data, node_ctx) for k, v in where.items()}

        # TODO: 对接 FormDataService.get_records(table_name, where_vals, limit)
        records = []  # 占位

        if not instance.node_context:
            instance.node_context = {}
        instance.node_context[output_key] = records
        return None
