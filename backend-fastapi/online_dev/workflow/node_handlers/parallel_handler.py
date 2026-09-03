"""并行分支处理器：返回 fork action，由 engine 创建所有分支任务"""
from typing import Any, Dict, Optional
from online_dev.workflow.node_handlers import BaseNodeHandler


class ParallelHandler(BaseNodeHandler):
    node_type = "parallel"

    async def execute(self, db, instance, node, context):
        """
        并行分支（对齐宜搭）：
        读取 node.branches 配置，返回 fork action。
        engine 负责为每个分支首节点创建任务/推进，
        instance.parallel_context 记录 {active_branches, merge_node_id}。
        """
        branches = node.get("branches", [])
        if not branches:
            raise ValueError(f"并行分支节点「{node.get('name', '')}」未配置任何分支")

        branch_node_ids = [b.get("branchId") for b in branches if b.get("branchId")]
        merge_node_id = node.get("mergeNodeId")  # join 节点 ID

        return {
            "action": "fork",
            "branches": branch_node_ids,
            "merge_node_id": merge_node_id,
        }
