"""抄送节点处理器"""
from typing import Any, Dict, Optional
from online_dev.workflow.node_handlers import BaseNodeHandler


class CopyHandler(BaseNodeHandler):
    node_type = "copy"

    async def execute(self, db, instance, node, context):
        """抄送：创建抄送任务，不阻塞流程"""
        copy_users = node.get("config", {}).get("copyUsers", [])
        # TODO: 创建 copy 类型的 WorkflowTask + 站内通知
        return None  # 不阻塞，继续推进
