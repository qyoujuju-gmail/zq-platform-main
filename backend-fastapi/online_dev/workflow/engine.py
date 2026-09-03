"""
工作流引擎 — 主入口
状态机 + 节点遍历调度。
"""
from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from online_dev.workflow.model import (
    WorkflowInstance, InstStatus,
)
from online_dev.workflow.node_traverser import NodeTraverser
from online_dev.workflow.node_handlers import get_handler


class WorkflowEngine:
    """工作流引擎"""

    @staticmethod
    async def start(
        db: AsyncSession,
        instance: WorkflowInstance,
        definition: Dict[str, Any],
        form_data: Dict[str, Any],
        initiator_id: str,
    ) -> None:
        """
        发起流程：
        1. 实例状态 -> running
        2. 找到第一个节点（start 之后的节点）
        3. 执行节点处理器
        """
        instance.status = InstStatus.running.value
        instance.started_at = func_now()

        traverser = NodeTraverser(definition)
        first_node = traverser.get_first_node()

        if first_node:
            await WorkflowEngine._process_node(
                db, instance, first_node, form_data, initiator_id
            )

        await db.commit()

    @staticmethod
    async def advance(
        db: AsyncSession,
        instance: WorkflowInstance,
        form_data: Dict[str, Any],
        preferred_next_ids: Optional[List[str]] = None,
    ) -> None:
        """推进到下一个节点"""
        traverser = NodeTraverser(instance.definition_snapshot)
        next_node = traverser.get_next_node(
            instance.current_node_id, preferred_next_ids=preferred_next_ids
        )

        if next_node is None:
            # 流程结束
            instance.status = InstStatus.approved.value
            instance.completed_at = func_now()
        else:
            await WorkflowEngine._process_node(
                db, instance, next_node, form_data, instance.initiator_id
            )

    @staticmethod
    async def _process_node(
        db: AsyncSession,
        instance: WorkflowInstance,
        node: Dict[str, Any],
        form_data: Dict[str, Any],
        initiator_id: str,
    ) -> None:
        """执行单个节点"""
        handler = get_handler(node.get("type", ""))
        if handler:
            result = await handler.execute(db, instance, node, {
                "form_data": form_data,
                "initiator_id": initiator_id,
            })
            if result and result.get("action") == "pause":
                # 暂停等待审批，更新当前节点
                instance.current_node_id = node.get("id")
                instance.current_node_name = node.get("name")
                return
            if result and result.get("action") == "branch":
                # 条件分支：记录分支选择后继续推进
                preferred_next_ids = result.get("next_node_ids", [])
                await WorkflowEngine.advance(
                    db, instance, form_data,
                    preferred_next_ids=preferred_next_ids,
                )
                return
            if result and result.get("action") == "fork":
                # 并行分支：为每个分支首节点创建任务/推进，记录 parallel_context
                branch_node_ids = result.get("branches", [])
                merge_node_id = result.get("merge_node_id")
                instance.parallel_context = {
                    "active_branches": branch_node_ids,
                    "merge_node_id": merge_node_id,
                }
                # 依次为每个分支首节点触发处理
                for bid in branch_node_ids:
                    branch_node = NodeTraverser(
                        instance.definition_snapshot or {}
                    ).get_node_by_id(bid)
                    if branch_node:
                        await WorkflowEngine._process_node(
                            db, instance, branch_node, form_data, initiator_id,
                        )
                return

        instance.sys_update_datetime = func_now()

    @staticmethod
    async def check_timeout(db: AsyncSession) -> None:
        """
        [P1-1.2] 超时检查（需外部定时器调用，平台无内置调度器）

        扫描所有 status='running' 的实例，检查：
        - 审批节点有 deadline_at 且已超时
        - 根据 config.advanced.timeout_action 执行

        MVP 阶段此方法为空实现。引入后台任务调度器后填充。
        """
        pass


def func_now():
    """获取当前时间"""
    from datetime import datetime, timezone
    return datetime.now(timezone.utc)
