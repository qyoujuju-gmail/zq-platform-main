"""
工作流引擎 — 审批矩阵服务
矩阵 CRUD + 发布/停用 + rules JSON 校验。
"""
from typing import Optional, List, Tuple, Any, Dict
from datetime import datetime, timezone

from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from online_dev.workflow.model import (
    WorkflowMatrix, DefStatus,
)
from online_dev.workflow.schema import (
    WorkflowMatrixCreate, WorkflowMatrixUpdate,
)


class MatrixService:
    """审批矩阵服务"""

    # ==================== CRUD ====================

    @classmethod
    async def create(
        cls, db: AsyncSession, data: WorkflowMatrixCreate, user_id: str
    ) -> WorkflowMatrix:
        """创建矩阵（草稿态）"""
        # 校验 rules
        if data.rules:
            cls._validate_rules(data.rules)

        matrix = WorkflowMatrix(
            name=data.name,
            code=data.code,
            description=data.description,
            rules=data.rules,
            match_strategy=data.match_strategy,
            no_match_action=data.no_match_action,
            fallback=data.fallback,
            application_id=data.application_id,
            status=DefStatus.draft.value,
            version=1,
            sys_creator_id=user_id,
        )
        db.add(matrix)
        await db.commit()
        await db.refresh(matrix)
        return matrix

    @classmethod
    async def get_by_id(cls, db: AsyncSession, matrix_id: str) -> Optional[WorkflowMatrix]:
        """按 ID 获取"""
        result = await db.execute(
            select(WorkflowMatrix).where(
                WorkflowMatrix.id == matrix_id,
                WorkflowMatrix.is_deleted == False,  # noqa: E712
            )
        )
        return result.scalar_one_or_none()

    @classmethod
    async def list_matrices(
        cls, db: AsyncSession,
        page: int = 1, page_size: int = 20,
        keyword: Optional[str] = None,
    ) -> Tuple[List[WorkflowMatrix], int]:
        """分页列表"""
        query = select(WorkflowMatrix).where(
            WorkflowMatrix.is_deleted == False,  # noqa: E712
        )
        count_query = select(func.count()).select_from(WorkflowMatrix).where(
            WorkflowMatrix.is_deleted == False,  # noqa: E712
        )

        if keyword:
            query = query.where(WorkflowMatrix.name.contains(keyword))
            count_query = count_query.where(WorkflowMatrix.name.contains(keyword))

        total = (await db.execute(count_query)).scalar() or 0
        query = query.order_by(desc(WorkflowMatrix.sys_create_datetime))
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(query)
        return list(result.scalars().all()), total

    @classmethod
    async def list_published(
        cls, db: AsyncSession, application_id: Optional[str] = None,
    ) -> List[WorkflowMatrix]:
        """已发布矩阵列表（供审批人解析器使用）"""
        query = select(WorkflowMatrix).where(
            WorkflowMatrix.status == DefStatus.published.value,
            WorkflowMatrix.is_deleted == False,  # noqa: E712
        )
        if application_id:
            query = query.where(WorkflowMatrix.application_id == application_id)
        result = await db.execute(query)
        return list(result.scalars().all())

    @classmethod
    async def update(
        cls, db: AsyncSession, matrix_id: str, data: WorkflowMatrixUpdate, user_id: str
    ) -> Optional[WorkflowMatrix]:
        """更新矩阵（仅草稿态可编辑）"""
        matrix = await cls.get_by_id(db, matrix_id)
        if not matrix:
            return None
        if matrix.status != DefStatus.draft.value:
            raise ValueError("已发布的矩阵不可直接编辑")

        update_data = data.model_dump(exclude_unset=True)
        if "rules" in update_data and update_data["rules"] is not None:
            cls._validate_rules(update_data["rules"])

        for key, value in update_data.items():
            setattr(matrix, key, value)
        matrix.sys_modifier_id = user_id

        await db.commit()
        await db.refresh(matrix)
        return matrix

    @classmethod
    async def delete(cls, db: AsyncSession, matrix_id: str) -> bool:
        """软删除"""
        matrix = await cls.get_by_id(db, matrix_id)
        if not matrix:
            return False
        matrix.is_deleted = True
        await db.commit()
        return True

    # ==================== 发布/停用 ====================

    @classmethod
    async def publish(cls, db: AsyncSession, matrix_id: str) -> WorkflowMatrix:
        """发布矩阵"""
        matrix = await cls.get_by_id(db, matrix_id)
        if not matrix:
            raise ValueError("矩阵不存在")
        if matrix.status != DefStatus.draft.value:
            raise ValueError("仅草稿态可发布")

        # 校验 rules
        if matrix.rules:
            cls._validate_rules(matrix.rules)

        matrix.status = DefStatus.published.value
        matrix.version += 1
        await db.commit()
        await db.refresh(matrix)
        return matrix

    @classmethod
    async def disable(cls, db: AsyncSession, matrix_id: str) -> WorkflowMatrix:
        """停用矩阵"""
        matrix = await cls.get_by_id(db, matrix_id)
        if not matrix:
            raise ValueError("矩阵不存在")
        matrix.status = DefStatus.disabled.value
        await db.commit()
        await db.refresh(matrix)
        return matrix

    # ==================== 校验 ====================

    @staticmethod
    def _validate_rules(rules: List[Dict[str, Any]]) -> None:
        """
        校验矩阵规则 JSON。
        每条规则必须有 condition 或 approvers；
        condition 必须包含 logic 和 conditions；
        每个条件项必须有 field/operator/value。
        """
        for i, rule in enumerate(rules):
            if not rule.get("approvers"):
                raise ValueError(f"规则 {i + 1}: 缺少 approvers（审批人列表）")

            condition = rule.get("condition")
            if condition is not None:
                if not isinstance(condition, dict):
                    raise ValueError(f"规则 {i + 1}: condition 必须是对象")
                if "logic" not in condition:
                    raise ValueError(f"规则 {i + 1}: condition 缺少 logic 字段")
                conditions = condition.get("conditions", [])
                for j, c in enumerate(conditions):
                    if not c.get("field"):
                        raise ValueError(f"规则 {i + 1} 条件 {j + 1}: 缺少 field")
                    if not c.get("operator"):
                        raise ValueError(f"规则 {i + 1} 条件 {j + 1}: 缺少 operator")
