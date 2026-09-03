"""条件分支处理器（P0-3.3）"""
from typing import Any, Dict, Optional
from online_dev.workflow.node_handlers import BaseNodeHandler


class ConditionHandler(BaseNodeHandler):
    node_type = "condition"

    async def execute(self, db, instance, node, context):
        from online_dev.workflow.expression_evaluator import evaluate_expression

        branches = node.get("branches", [])
        form_data = context.get("form_data", {})

        # 校验：至少一个默认分支
        has_default = any(b.get("isDefault") for b in branches)
        if not has_default:
            raise ValueError(f"条件节点「{node.get('name', '')}」缺少默认分支")

        # 按顺序评估条件
        for branch in branches:
            if branch.get("isDefault"):
                continue
            condition = branch.get("condition")
            if condition and evaluate_expression(condition, form_data):
                return {"action": "branch", "next_node_ids": branch.get("nextNodeIds", [])}

        # 全不匹配，走默认分支
        for branch in branches:
            if branch.get("isDefault"):
                return {"action": "branch", "next_node_ids": branch.get("nextNodeIds", [])}

        return None
