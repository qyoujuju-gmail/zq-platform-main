"""
工作流引擎 — 节点树遍历器
按 sort 排序 + 条件分支遍历。
"""
from typing import Any, Dict, List, Optional


class NodeTraverser:
    """节点树遍历"""

    def __init__(self, definition: Dict[str, Any]):
        self.definition = definition or {}
        self.nodes = self.definition.get("nodes", [])

    def get_first_node(self) -> Optional[Dict[str, Any]]:
        """获取第一个节点（start 之后）"""
        sorted_nodes = sorted(self.nodes, key=lambda n: n.get("sort", 0))
        for node in sorted_nodes:
            if node.get("type") != "start":
                return node
        return None

    def get_next_node(
        self,
        current_node_id: str,
        preferred_next_ids: Optional[List[str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        获取下一个节点。
        如果 preferred_next_ids 提供（条件分支），优先返回第一个匹配的节点；
        否则按 sort 顺序线性推进，遇到 end 返回 None。
        """
        sorted_nodes = sorted(self.nodes, key=lambda n: n.get("sort", 0))

        # 优先走条件分支指定的 next_node_ids
        if preferred_next_ids:
            for node in sorted_nodes:
                if node.get("id") in preferred_next_ids:
                    return node
            return None

        # 线性推进
        found_current = False
        for node in sorted_nodes:
            if found_current:
                if node.get("type") != "end":
                    return node
                else:
                    return None  # end 节点，流程结束
            if node.get("id") == current_node_id:
                found_current = True
        return None

    def get_node_by_id(self, node_id: str) -> Optional[Dict[str, Any]]:
        """按 ID 查节点"""
        for node in self.nodes:
            if node.get("id") == node_id:
                return node
        return None

    def get_parallel_branches(self, parallel_node_id: str) -> List[str]:
        """
        并行分支：返回 parallel 节点配置的所有分支首节点 ID。
        parallel 节点的 branches 字段格式：[{"branchId": "b1", "name": "..."}]
        """
        node = self.get_node_by_id(parallel_node_id)
        if not node:
            return []
        branches = node.get("branches", [])
        return [b.get("branchId") for b in branches if b.get("branchId")]

    def get_next_nodes_for_branch(self, branch_start_id: str) -> List[Dict[str, Any]]:
        """
        并行分支内遍历：从分支首节点开始，返回该分支内所有节点（sort 排序，不含 end）。
        用于 fork 时确定每个分支要执行的节点列表。
        """
        sorted_nodes = sorted(self.nodes, key=lambda n: n.get("sort", 0))
        collecting = False
        branch_nodes = []
        for node in sorted_nodes:
            if node.get("id") == branch_start_id:
                collecting = True
            if collecting:
                if node.get("type") == "end":
                    break  # end 节点是整个流程的结束，不属于任何分支
                branch_nodes.append(node)
                # 如果遇到 join 节点，分支到此为止
                if node.get("type") == "join":
                    break
        return branch_nodes
