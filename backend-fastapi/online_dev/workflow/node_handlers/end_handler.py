"""结束节点处理器"""
from typing import Any, Dict, Optional
from online_dev.workflow.node_handlers import BaseNodeHandler
from online_dev.workflow.model import InstStatus


class EndHandler(BaseNodeHandler):
    node_type = "end"

    async def execute(self, db, instance, node, context):
        from datetime import datetime, timezone
        instance.status = InstStatus.approved.value
        instance.completed_at = datetime.now(timezone.utc)
        return None
