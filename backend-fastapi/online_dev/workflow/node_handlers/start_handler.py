"""开始节点处理器"""
from typing import Any, Dict, Optional
from online_dev.workflow.node_handlers import BaseNodeHandler


class StartHandler(BaseNodeHandler):
    node_type = "start"

    async def execute(self, db, instance, node, context):
        return None  # 开始节点直接推进
