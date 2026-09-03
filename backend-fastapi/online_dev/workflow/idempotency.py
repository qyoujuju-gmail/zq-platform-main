"""
工作流引擎 — 幂等性保护
发起防重（Redis SETNX）+ 审批幂等键校验。
"""
from typing import Optional


class IdempotencyGuard:
    """幂等性守卫"""

    @staticmethod
    async def check_start_duplicate(
        form_code: str,
        form_data_id: str,
        ttl: int = 5,
    ) -> bool:
        """
        发起流程防重（P0-4.2）。
        同一表单同一数据 ID 限制短时间内只能发起一次。
        返回 True 表示重复（应拒绝）。
        """
        # TODO: 对接 Redis SETNX
        # key = f"wf:start:{form_code}:{form_data_id}"
        # return not await redis.set(key, "1", nx=True, ex=ttl)
        return False

    @staticmethod
    async def check_approval_idempotency(
        task_id: str,
        idempotency_key: Optional[str],
    ) -> bool:
        """
        审批幂等校验（P0-4.1）。
        返回 True 表示重复（应跳过）。
        """
        if not idempotency_key:
            return False
        # TODO: 对接 Redis SET NX
        # key = f"wf:approve:{task_id}:{idempotency_key}"
        # return not await redis.set(key, "1", nx=True, ex=3600)
        return False
