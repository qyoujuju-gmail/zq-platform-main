"""
工作流引擎 — 节点处理器基类 + 注册机制
处理器按 node_type 注册，engine 根据节点类型分发。
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Type
from sqlalchemy.ext.asyncio import AsyncSession


# 处理器注册表
_HANDLER_REGISTRY: Dict[str, Type["BaseNodeHandler"]] = {}


class BaseNodeHandler(ABC):
    """节点处理器基类"""

    # 子类必须定义
    node_type: str = ""

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if cls.node_type:
            _HANDLER_REGISTRY[cls.node_type] = cls

    @abstractmethod
    async def execute(
        self,
        db: AsyncSession,
        instance: Any,
        node: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """
        执行节点逻辑。

        返回:
            None — 继续遍历下一个节点
            {"action": "pause"} — 暂停（等待审批）
            {"action": "branch", "next_node_ids": [...]} — 条件分支
        """
        pass


def get_handler(node_type: str) -> Optional[BaseNodeHandler]:
    """根据节点类型获取处理器实例"""
    handler_cls = _HANDLER_REGISTRY.get(node_type)
    if handler_cls:
        return handler_cls()
    return None


def list_handlers() -> Dict[str, str]:
    """列出所有已注册的处理器"""
    return {k: v.__name__ for k, v in _HANDLER_REGISTRY.items()}


def _resolve_expr(expr: Any, form_data: dict, node_context: dict) -> Any:
    """
    解析字段占位符：
    - "{formData.amount}" -> form_data.get("amount")
    - "{nodeContext.record.name}" -> node_context.get("record", {}).get("name")
    - 纯字符串/数字 -> 原样返回
    """
    if not isinstance(expr, str) or not expr.startswith("{"):
        return expr
    path = expr.strip("{}").split(".")
    source_map = {"formData": form_data, "nodeContext": node_context, "instance": {}}
    root = path[0]
    data = source_map.get(root, {})
    current = data
    for part in path[1:]:
        if isinstance(current, dict):
            current = current.get(part)
        else:
            return None
    return current
