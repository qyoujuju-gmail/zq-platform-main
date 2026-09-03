"""审批节点处理器"""
from typing import Any, Dict, Optional
from online_dev.workflow.node_handlers import BaseNodeHandler


class ApprovalHandler(BaseNodeHandler):
    node_type = "approval"

    async def execute(self, db, instance, node, context):
        """审批节点：暂停等待审批，同时构建权限快照"""
        config = node.get("config", {})

        # 字段权限快照：{"fieldKey": "editable"/"readonly"/"hidden"}
        field_perms = config.get("fieldPermissions", [])
        instance.field_auth_snapshot = {
            p["fieldKey"]: p["access"]
            for p in field_perms if "fieldKey" in p
        }

        # 操作按钮快照：{"approve": true, "reject": true, ...}
        btn_configs = config.get("operationButtons", [])
        instance.operation_auth_snapshot = {
            b["key"]: b.get("enabled", False)
            for b in btn_configs if "key" in b
        }

        return {"action": "pause"}
