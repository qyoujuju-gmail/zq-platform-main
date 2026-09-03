"""数据节点-获取单条：读一条记录写入 instance.node_context"""
from typing import Any, Dict, Optional
from online_dev.workflow.node_handlers import BaseNodeHandler, _resolve_expr


class DataReadSingleHandler(BaseNodeHandler):
    node_type = "data_read_single"

    async def execute(self, db, instance, node, context):
        config = node.get("config", {})
        table_name = config.get("tableName")
        where = config.get("where", {})
        output_key = config.get("outputKey", "record")

        form_data = context.get("form_data", {})
        node_ctx = instance.node_context or {}
        where_vals = {k: _resolve_expr(v, form_data, node_ctx) for k, v in where.items()}

        # TODO: 对接 FormDataService.get_single_record(table_name, where_vals)
        record = {}  # 占位

        # 将读取结果写入上下文
        if not instance.node_context:
            instance.node_context = {}
        instance.node_context[output_key] = record
        return None
