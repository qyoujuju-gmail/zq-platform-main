"""
工作流引擎 — 审批人解析器
支持 6 种审批人来源 + 审批矩阵匹配。
策略：发起时快照（P0-3.6），人员变动不影响当前实例。
"""
from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from online_dev.workflow.model import (
    WorkflowMatrix, MatrixNoMatchAction,
)


# 审批人来源类型
SOURCE_TYPES = {
    "user",         # 指定用户
    "role",         # 按角色
    "dept",         # 按部门
    "submit_user",  # 发起人本人
    "submit_leader",# 发起人直属领导
    "form_field",   # 表单字段值（如选择了审批人字段）
}


class ApproverResolver:
    """审批人解析器"""

    @staticmethod
    async def resolve(
        db: AsyncSession,
        node_config: Dict[str, Any],
        form_data: Dict[str, Any],
        initiator_id: str,
    ) -> List[str]:
        """
        解析节点配置的审批人列表。

        node_config 格式:
        {
            "approvers": [
                {"type": "user", "value": ["user_id_1", "user_id_2"]},
                {"type": "role", "value": ["role_id_1"]},
                ...
            ],
            "matrix_code": "optional_matrix_code",  # 可选：矩阵匹配
            "approveMode": "or" / "and",  # 或签/会签
        }
        """
        approvers: List[str] = []

        # 优先：矩阵匹配
        matrix_code = node_config.get("matrix_code")
        if matrix_code:
            matrix_approvers = await ApproverResolver._resolve_by_matrix(
                db, matrix_code, form_data
            )
            if matrix_approvers:
                return matrix_approvers

        # 常规来源解析
        for source in node_config.get("approvers", []):
            source_type = source.get("type", "")
            source_value = source.get("value", [])

            if source_type == "user":
                approvers.extend(source_value)
            elif source_type == "role":
                role_users = await ApproverResolver._get_users_by_role(db, source_value)
                approvers.extend(role_users)
            elif source_type == "dept":
                dept_users = await ApproverResolver._get_users_by_dept(db, source_value)
                approvers.extend(dept_users)
            elif source_type == "submit_user":
                approvers.append(initiator_id)
            elif source_type == "submit_leader":
                leader_id = await ApproverResolver._get_leader(db, initiator_id)
                if leader_id:
                    approvers.append(leader_id)
            elif source_type == "form_field":
                field_users = ApproverResolver._get_form_field_users(source_value, form_data)
                approvers.extend(field_users)

        # 去重保持顺序
        seen = set()
        unique = []
        for uid in approvers:
            if uid not in seen:
                seen.add(uid)
                unique.append(uid)
        return unique

    @staticmethod
    async def _resolve_by_matrix(
        db: AsyncSession,
        matrix_code: str,
        form_data: Dict[str, Any],
    ) -> Optional[List[str]]:
        """
        审批矩阵匹配（first_match 策略）。
        按 rules 顺序遍历，第一条匹配的规则返回其 approvers。
        无匹配时按 no_match_action 处理。
        """
        from sqlalchemy import select
        result = await db.execute(
            select(WorkflowMatrix).where(
                WorkflowMatrix.code == matrix_code,
                WorkflowMatrix.status == "published",
                WorkflowMatrix.is_deleted == False,  # noqa: E712
            )
        )
        matrix = result.scalar_one_or_none()
        if not matrix:
            return None

        rules = matrix.rules or []
        for rule in rules:
            condition = rule.get("condition")
            if condition and _evaluate_rule_condition(condition, form_data):
                return rule.get("approvers", [])

        # 无匹配
        action = matrix.no_match_action
        if action == MatrixNoMatchAction.default_approver.value:
            return matrix.fallback.get("approvers", []) if matrix.fallback else []
        elif action == MatrixNoMatchAction.auto_pass.value:
            return []  # 空列表触发自动通过
        elif action == MatrixNoMatchAction.reject.value:
            return []  # 空列表 + 特殊标记由 engine 处理
        return []

    # --- 辅助方法（对接 core 模块） ---

    @staticmethod
    async def _get_users_by_role(db, role_ids: List[str]) -> List[str]:
        """按角色查用户ID列表（P1-3.2: 对接 core/role/service.py）"""
        try:
            from core.user.user_role_model import UserRole
            from sqlalchemy import select
            result = await db.execute(
                select(UserRole.user_id).where(
                    UserRole.role_id.in_(role_ids),
                    UserRole.is_deleted == False,  # noqa: E712
                )
            )
            return [row[0] for row in result.all()]
        except Exception as e:
            import logging
            logging.warning(f"approver_resolver: 按角色查询用户失败 ({role_ids}): {e}")
            return []

    @staticmethod
    async def _get_users_by_dept(db, dept_ids: List[str]) -> List[str]:
        """按部门查用户ID列表（P1-3.2: 对接 User.dept_id）"""
        try:
            from core.user.model import User
            from sqlalchemy import select
            result = await db.execute(
                select(User.id).where(
                    User.dept_id.in_(dept_ids),
                    User.user_status == 1,
                    User.is_deleted == False,  # noqa: E712
                )
            )
            return [row[0] for row in result.all()]
        except Exception as e:
            import logging
            logging.warning(f"approver_resolver: 按部门查询用户失败 ({dept_ids}): {e}")
            return []

    @staticmethod
    async def _get_leader(db, user_id: str) -> Optional[str]:
        """查直属领导（P1-3.2: 对接 User.manager_id）"""
        try:
            from core.user.model import User
            from sqlalchemy import select
            result = await db.execute(
                select(User.manager_id).where(User.id == user_id)
            )
            row = result.scalar_one_or_none()
            return row if row else None
        except Exception as e:
            import logging
            logging.warning(f"approver_resolver: 查询直属领导失败 ({user_id}): {e}")
            return None

    @staticmethod
    def _get_form_field_users(field_config: Any, form_data: Dict) -> List[str]:
        """
        从表单字段取审批人
        P1-3.3 时序说明：form_data 由调用者传入（start 时 = 提交数据，
        approve 时 = instance.form_data_snapshot）。设计为读取发起时冻结的快照，
        而非运行时最新表单，确保审批人列表在流程生命周期内稳定。
        """
        if isinstance(field_config, str):
            field_value = form_data.get(field_config)
            if isinstance(field_value, list):
                return field_value
            elif field_value:
                return [field_value]
        return []


def _evaluate_rule_condition(condition: Dict, form_data: Dict) -> bool:
    """规则条件求值（复用 expression_evaluator）"""
    from online_dev.workflow.expression_evaluator import evaluate_expression
    return evaluate_expression(condition, form_data)
