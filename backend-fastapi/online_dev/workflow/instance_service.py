"""
工作流引擎 — 实例/任务/日志服务
发起流程、审批操作、进度查询、日志记录。
"""
from typing import Optional, List, Tuple, Any, Dict
from datetime import datetime, timezone

from sqlalchemy import select, func, desc, update as sa_update
from sqlalchemy.ext.asyncio import AsyncSession

from online_dev.workflow.model import (
    WorkflowInstance, WorkflowTask, WorkflowLog, WorkflowInstanceReturn,
    InstStatus, TaskStatus, TaskType,
)
from online_dev.workflow.schema import (
    WorkflowInstanceStart,
    WorkflowTaskApprove,
)


class InstanceService:
    """流程实例/任务/日志服务"""

    # ==================== 发起 ====================

    @classmethod
    async def start(
        cls, db: AsyncSession, data: WorkflowInstanceStart,
        workflow_def: Any, user_id: str, user_name: str = "",
    ) -> WorkflowInstance:
        """发起流程"""
        # 创建实例
        instance = WorkflowInstance(
            instance_no=await cls._generate_instance_no(db),
            title=data.title,
            workflow_id=workflow_def.id,
            workflow_code=workflow_def.code,
            workflow_name=workflow_def.name,
            workflow_version=workflow_def.version,
            definition_snapshot=workflow_def.published_definition or workflow_def.definition,
            form_code=workflow_def.form_code,
            form_data_id=data.form_data_id,
            form_data_snapshot=data.form_data,
            status=InstStatus.running.value,
            initiator_id=user_id,
            initiator_name=user_name,
            started_at=datetime.now(timezone.utc),
            # P0-2.2: sys_creator_id 与 initiator_id 保持一致
            sys_creator_id=user_id,
        )
        db.add(instance)

        # 找到第一个审批节点，创建任务
        definition = instance.definition_snapshot or {}
        nodes = sorted(definition.get("nodes", []), key=lambda n: n.get("sort", 0))
        first_approval_node = None
        for node in nodes:
            if node.get("type") == "approval":
                first_approval_node = node
                break

        if first_approval_node:
            await cls._create_tasks_for_node(
                db, instance, first_approval_node,
                data.form_data or {}, user_id,
            )

        # 记录日志前确保 instance 已落库
        await db.flush()

        # 记录日志
        log = WorkflowLog(
            instance_id=instance.id,
            action="submit",
            operator_id=user_id,
            operator_name=user_name,
            sys_creator_id=user_id,
        )
        db.add(log)

        await db.commit()
        await db.refresh(instance)
        return instance

    # ==================== 审批操作 ====================

    @classmethod
    async def approve(
        cls, db: AsyncSession, task_id: str, data: WorkflowTaskApprove,
        user_id: str, user_name: str = "",
    ) -> WorkflowTask:
        """审批操作（同意/拒绝/驳回）"""
        # 三层身份校验（P1-8.1）
        task = await cls._get_task_and_validate(db, task_id, user_id)

        # 幂等检查
        from online_dev.workflow.idempotency import IdempotencyGuard
        if await IdempotencyGuard.check_approval_idempotency(task_id, data.idempotency_key):
            raise ValueError("重复提交，请勿重复操作")

        # P1-6.3 乐观锁校验
        if data.updated_at is not None and task.sys_update_datetime is not None:
            db_ts = task.sys_update_datetime.replace(microsecond=0)
            incoming = data.updated_at.replace(microsecond=0)
            if db_ts != incoming:
                raise ValueError("任务已被他人处理，请刷新")

        # 或签并发原子更新（P0-3.5）
        if data.action == "approve":
            result = await db.execute(
                sa_update(WorkflowTask)
                .where(
                    WorkflowTask.id == task_id,
                    WorkflowTask.status == TaskStatus.pending.value,
                )
                .values(
                    status=TaskStatus.approved.value,
                    comment=data.comment,
                    handled_at=datetime.now(timezone.utc),
                )
            )
            if result.rowcount == 0:
                raise ValueError("任务已被处理或状态已变更")

            # 检查同节点其他任务是否完成（或签/会签判断）
            await cls._check_node_completion(db, task)

        elif data.action == "reject":
            # 拒绝：标记当前任务 + 终止流程（P0-3.1）
            result = await db.execute(
                sa_update(WorkflowTask)
                .where(
                    WorkflowTask.id == task_id,
                    WorkflowTask.status == TaskStatus.pending.value,
                )
                .values(
                    status=TaskStatus.rejected.value,
                    comment=data.comment,
                    handled_at=datetime.now(timezone.utc),
                )
            )
            if result.rowcount == 0:
                raise ValueError("任务已被处理或状态已变更")

            instance = await cls._get_instance(db, task.instance_id)
            if instance:
                instance.status = InstStatus.rejected.value
                instance.completed_at = datetime.now(timezone.utc)
                instance.current_node_id = None
                instance.current_node_name = None
                instance.pending_sequential_approvers = None
                instance.sequential_index = None

        elif data.action == "return":
            # 驳回到发起人（P0-3.2，MVP 仅支持发起人）
            result = await db.execute(
                sa_update(WorkflowTask)
                .where(
                    WorkflowTask.id == task_id,
                    WorkflowTask.status == TaskStatus.pending.value,
                )
                .values(
                    status=TaskStatus.rejected.value,
                    comment=data.comment,
                    handled_at=datetime.now(timezone.utc),
                )
            )
            if result.rowcount == 0:
                raise ValueError("任务已被处理或状态已变更")

            # 记录驳回
            ret = WorkflowInstanceReturn(
                instance_id=task.instance_id,
                from_node_id=task.node_id,
                from_node_name=task.node_name,
                to_node_id="initiator",
                to_node_name="发起人",
                operator_id=user_id,
                operator_name=user_name,
                reason=data.comment,
            )
            db.add(ret)

            # 标记已过节点任务为 superseded
            await cls._mark_superseded(db, task.instance_id)

            # 更新实例状态
            instance = await cls._get_instance(db, task.instance_id)
            if instance:
                instance.status = InstStatus.returned.value
                instance.current_node_id = None
                instance.current_node_name = None
                instance.pending_sequential_approvers = None
                instance.sequential_index = None

        # 记录日志
        log = WorkflowLog(
            instance_id=task.instance_id,
            node_id=task.node_id,
            node_name=task.node_name,
            action=data.action,
            operator_id=user_id,
            operator_name=user_name,
            comment=data.comment,
            sys_creator_id=user_id,
        )
        db.add(log)

        await db.commit()
        await db.refresh(task)
        return task

    # ==================== 待办/已办 ====================

    @classmethod
    async def get_pending_tasks(
        cls, db: AsyncSession, user_id: str,
        page: int = 1, page_size: int = 20,
    ) -> Tuple[List[WorkflowTask], int]:
        """我的待办"""
        base = select(WorkflowTask).where(
            WorkflowTask.assignee_id == user_id,
            WorkflowTask.status == TaskStatus.pending.value,
            WorkflowTask.is_deleted == False,  # noqa: E712
        )
        count_q = select(func.count()).select_from(WorkflowTask).where(
            WorkflowTask.assignee_id == user_id,
            WorkflowTask.status == TaskStatus.pending.value,
            WorkflowTask.is_deleted == False,  # noqa: E712
        )
        total = (await db.execute(count_q)).scalar() or 0
        query = base.order_by(desc(WorkflowTask.sys_create_datetime)).offset(
            (page - 1) * page_size
        ).limit(page_size)
        result = await db.execute(query)
        return list(result.scalars().all()), total

    @classmethod
    async def get_handled_tasks(
        cls, db: AsyncSession, user_id: str,
        page: int = 1, page_size: int = 20,
    ) -> Tuple[List[WorkflowTask], int]:
        """我的已办"""
        base = select(WorkflowTask).where(
            WorkflowTask.assignee_id == user_id,
            WorkflowTask.status != TaskStatus.pending.value,
            WorkflowTask.is_deleted == False,  # noqa: E712
        )
        count_q = select(func.count()).select_from(WorkflowTask).where(
            WorkflowTask.assignee_id == user_id,
            WorkflowTask.status != TaskStatus.pending.value,
            WorkflowTask.is_deleted == False,  # noqa: E712
        )
        total = (await db.execute(count_q)).scalar() or 0
        query = base.order_by(desc(WorkflowTask.handled_at)).offset(
            (page - 1) * page_size
        ).limit(page_size)
        result = await db.execute(query)
        return list(result.scalars().all()), total

    @classmethod
    async def get_task_detail(
        cls, db: AsyncSession, task_id: str, user_id: str,
    ) -> WorkflowTask:
        """任务详情"""
        task = await cls._get_task(db, task_id)
        if not task:
            raise ValueError("任务不存在")
        if task.assignee_id != user_id:
            instance = await cls._get_instance(db, task.instance_id)
            if not instance or instance.initiator_id != user_id:
                raise ValueError("无权查看此任务")
        # 表单数据兜底
        if not task.form_data_snapshot:
            instance = await cls._get_instance(db, task.instance_id)
            if instance:
                task.form_data_snapshot = {
                    "formData": instance.form_data_snapshot or {},
                    "formConfig": {},
                }
        return task

    # ==================== 进度 ====================

    @classmethod
    async def get_progress(cls, db: AsyncSession, instance_id: str, user_id: str) -> Dict[str, Any]:
        """进度树（P0-3.1: 增加实例可见性校验）"""
        instance = await cls._get_instance(db, instance_id)
        if not instance:
            raise ValueError("实例不存在")

        # 权限校验
        if instance.initiator_id != user_id and instance.sys_creator_id != user_id:
            tasks_check = await db.execute(
                select(WorkflowTask.id).where(
                    WorkflowTask.instance_id == instance_id,
                    WorkflowTask.assignee_id == user_id,
                    WorkflowTask.is_deleted == False,  # noqa: E712
                ).limit(1)
            )
            if not tasks_check.scalar_one_or_none():
                raise PermissionError("无权查看此实例进度")

        tasks_result = await db.execute(
            select(WorkflowTask).where(
                WorkflowTask.instance_id == instance_id,
                WorkflowTask.is_deleted == False,  # noqa: E712
            ).order_by(WorkflowTask.sys_create_datetime)
        )
        tasks = list(tasks_result.scalars().all())

        logs_result = await db.execute(
            select(WorkflowLog).where(
                WorkflowLog.instance_id == instance_id,
            ).order_by(WorkflowLog.sys_create_datetime)
        )
        logs = list(logs_result.scalars().all())

        return {
            "instance": instance,
            "tasks": tasks,
            "logs": logs,
        }

    # ==================== 辅助方法 ====================

    @classmethod
    async def _get_task_and_validate(cls, db, task_id, user_id):
        """三层身份校验"""
        result = await db.execute(
            select(WorkflowTask).where(
                WorkflowTask.id == task_id,
                WorkflowTask.is_deleted == False,  # noqa: E712
            )
        )
        task = result.scalar_one_or_none()
        if not task:
            raise ValueError("任务不存在")
        if task.assignee_id != user_id:
            raise ValueError("无权操作此任务")
        if task.status != TaskStatus.pending.value:
            raise ValueError("任务已处理")
        return task

    @classmethod
    async def _get_task(cls, db, task_id):
        """按 ID 查任务"""
        result = await db.execute(
            select(WorkflowTask).where(
                WorkflowTask.id == task_id,
                WorkflowTask.is_deleted == False,  # noqa: E712
            )
        )
        return result.scalar_one_or_none()

    @classmethod
    async def _check_node_completion(cls, db, task):
        """检查节点任务是否全部完成（或签/会签/串行）+ P1-1.3 死锁检测"""
        result = await db.execute(
            select(func.count()).select_from(WorkflowTask).where(
                WorkflowTask.instance_id == task.instance_id,
                WorkflowTask.node_id == task.node_id,
                WorkflowTask.status == TaskStatus.pending.value,
                WorkflowTask.is_deleted == False,  # noqa: E712
            )
        )
        pending_count = result.scalar() or 0
        if pending_count > 0:
            return  # 还有未完成的任务

        # --- P1-1.3 会签死锁检测 ---
        has_rejected = await db.execute(
            select(func.count()).select_from(WorkflowTask).where(
                WorkflowTask.instance_id == task.instance_id,
                WorkflowTask.node_id == task.node_id,
                WorkflowTask.status == TaskStatus.rejected.value,
                WorkflowTask.is_deleted == False,  # noqa: E712
            )
        )
        if (has_rejected.scalar() or 0) > 0:
            instance = await cls._get_instance(db, task.instance_id)
            if instance:
                instance.status = InstStatus.rejected.value
                instance.completed_at = datetime.now(timezone.utc)
                instance.current_node_id = None
                instance.current_node_name = None
                instance.pending_sequential_approvers = None
                instance.sequential_index = None
            return

        # 节点完成
        instance = await cls._get_instance(db, task.instance_id)
        if not instance:
            return

        # --- 串行审批 ---
        approve_mode = await cls._get_current_node_approve_mode(db, instance)
        if approve_mode == "sequential":
            next_created = await cls._create_next_sequential_task(db, instance, task)
            if next_created:
                return
            instance.pending_sequential_approvers = None
            instance.sequential_index = None

        # --- 并行分支 ---
        if instance.parallel_context:
            join_handled = await cls._handle_parallel_join(db, instance, task)
            if join_handled:
                return

        # 非串行，直接推进
        from online_dev.workflow.engine import WorkflowEngine
        await WorkflowEngine.advance(
            db, instance, instance.form_data_snapshot or {},
            preferred_next_ids=task.preferred_next_node_ids,
        )

    @classmethod
    async def _get_current_node_approve_mode(cls, db, instance) -> str:
        """从实例定义快照中读取当前节点的 approveMode"""
        definition = instance.definition_snapshot or {}
        for node in definition.get("nodes", []):
            if node.get("id") == instance.current_node_id:
                return node.get("config", {}).get("approveMode", "or")
        return "or"

    @classmethod
    async def _create_next_sequential_task(cls, db, instance, completed_task) -> bool:
        """串行审批：为下一层级创建任务"""
        pending_list = instance.pending_sequential_approvers or []
        idx = instance.sequential_index or 0
        next_idx = idx + 1

        if next_idx >= len(pending_list):
            return False

        next_approver_id = pending_list[next_idx]
        task = WorkflowTask(
            instance_id=instance.id,
            node_id=completed_task.node_id,
            node_name=completed_task.node_name,
            task_type=TaskType.approval.value,
            status=TaskStatus.pending.value,
            assignee_id=next_approver_id,
            definition_version=completed_task.definition_version,
            preferred_next_node_ids=completed_task.preferred_next_node_ids,
            sys_creator_id=instance.sys_creator_id,
        )
        db.add(task)
        instance.sequential_index = next_idx
        return True

    @classmethod
    async def _handle_parallel_join(cls, db, instance, completed_task) -> bool:
        """并行分支 join 逻辑"""
        ctx = instance.parallel_context
        if not ctx:
            return False

        active = ctx.get("active_branches", [])
        merge_node_id = ctx.get("merge_node_id")

        if completed_task.node_id in active:
            active.remove(completed_task.node_id)

        if active:
            ctx["active_branches"] = active
            return True

        # 所有分支完成，推进到 merge 节点后续
        instance.parallel_context = None
        if merge_node_id:
            from online_dev.workflow.engine import WorkflowEngine
            await WorkflowEngine.advance(
                db, instance, instance.form_data_snapshot or {},
                preferred_next_ids=[merge_node_id],
            )
            return True
        return False

    @classmethod
    async def _mark_superseded(cls, db, instance_id):
        """标记已过节点任务为 superseded"""
        await db.execute(
            sa_update(WorkflowTask)
            .where(
                WorkflowTask.instance_id == instance_id,
                WorkflowTask.status == TaskStatus.pending.value,
            )
            .values(status=TaskStatus.superseded.value)
        )

    @classmethod
    async def _get_instance(cls, db, instance_id):
        result = await db.execute(
            select(WorkflowInstance).where(WorkflowInstance.id == instance_id)
        )
        return result.scalar_one_or_none()

    @classmethod
    async def _generate_instance_no(cls, db):
        """生成实例编号"""
        today = datetime.now(timezone.utc).strftime("%Y%m%d")
        for attempt in range(5):
            suffix = cls._random_instance_suffix()
            candidate = f"WF{today}{suffix}"
            existing = await db.execute(
                select(WorkflowInstance).where(WorkflowInstance.instance_no == candidate)
            )
            if existing.scalar_one_or_none() is None:
                return candidate
        raise RuntimeError("无法生成唯一实例编号")

    @staticmethod
    def _random_instance_suffix() -> str:
        """生成 6 位随机后缀"""
        import secrets
        return secrets.token_hex(3).upper()

    @classmethod
    async def _create_tasks_for_node(
        cls, db: AsyncSession,
        instance: WorkflowInstance,
        node: Dict[str, Any],
        form_data: Dict[str, Any],
        user_id: str,
        preferred_next_ids: Optional[List[str]] = None,
    ):
        """为指定审批节点创建任务"""
        from online_dev.workflow.approver_resolver import ApproverResolver

        config = node.get("config", {})
        instance.current_node_id = node.get("id")
        instance.current_node_name = node.get("name")

        approver_ids = await ApproverResolver.resolve(
            db, config,
            form_data or {}, instance.initiator_id,
        )

        approve_mode = config.get("approveMode", "or")
        if not approver_ids:
            raise ValueError("审批节点未解析到任何审批人")

        # --- or / and ---
        if approve_mode in ("or", "and"):
            for approver_id in approver_ids:
                task = WorkflowTask(
                    instance_id=instance.id,
                    node_id=node.get("id"),
                    node_name=node.get("name"),
                    task_type=TaskType.approval.value,
                    status=TaskStatus.pending.value,
                    assignee_id=approver_id,
                    definition_version=instance.workflow_version,
                    preferred_next_node_ids=preferred_next_ids,
                    form_data_snapshot=instance.form_data_snapshot or form_data,
                    field_auth_json=instance.field_auth_snapshot or {},
                    operation_auth_json=instance.operation_auth_snapshot or {},
                    need_opinion_reject=_need_opinion(config, "reject"),
                    need_opinion_pass=_need_opinion(config, "approve"),
                    need_sign=config.get("advanced", {}).get("need_signature", False),
                    sys_creator_id=user_id,
                )
                db.add(task)

        # --- sequential ---
        else:
            task = WorkflowTask(
                instance_id=instance.id,
                node_id=node.get("id"),
                node_name=node.get("name"),
                task_type=TaskType.approval.value,
                status=TaskStatus.pending.value,
                assignee_id=approver_ids[0],
                definition_version=instance.workflow_version,
                preferred_next_node_ids=preferred_next_ids,
                form_data_snapshot=instance.form_data_snapshot or form_data,
                field_auth_json=instance.field_auth_snapshot or {},
                operation_auth_json=instance.operation_auth_snapshot or {},
                need_opinion_reject=_need_opinion(config, "reject"),
                need_opinion_pass=_need_opinion(config, "approve"),
                need_sign=config.get("advanced", {}).get("need_signature", False),
                sys_creator_id=user_id,
            )
            db.add(task)
            instance.pending_sequential_approvers = approver_ids
            instance.sequential_index = 0


def _need_opinion(config: dict, button_key: str) -> bool:
    """从 operationButtons 配置中判断某按钮是否要求必填审批意见"""
    for btn in config.get("operationButtons", []):
        if btn.get("key") == button_key:
            return btn.get("opinionRequired") == "required"
    return False
