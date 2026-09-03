"""
工作流引擎 — 定义服务
流程定义的 CRUD + 发布 + 版本管理 + 校验。

P1-2.3: 本服务不继承 BaseService，原因：
1. 工作流定义的可见性由 application_id + is_global 控制，不由 sys_dept_id 数据权限控制
2. BaseService.__init_subclass__ 会自动注册 RESOURCE_TYPE 到 ResourceRegistry，
   但工作流模块的权限粒度是"应用级"而非"数据权限级"，不适用现有体系
3. 避免不必要的数据权限过滤影响查询性能
"""
from typing import Optional, List, Tuple, Any, Dict
from datetime import datetime, timezone

from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from online_dev.workflow.model import (
    WorkflowDefinition, WorkflowDefinitionVersion,
    DefStatus,
)
from online_dev.workflow.schema import (
    WorkflowDefinitionCreate, WorkflowDefinitionUpdate,
    WorkflowValidateResponse,
)


class DefinitionService:
    """流程定义服务"""

    # ==================== CRUD ====================

    @classmethod
    async def create(
        cls, db: AsyncSession, data: WorkflowDefinitionCreate, user_id: str
    ) -> WorkflowDefinition:
        """创建流程定义（草稿态）"""
        wf = WorkflowDefinition(
            name=data.name,
            code=data.code,
            form_code=data.form_code,
            icon=data.icon,
            icon_bg_color=data.icon_bg_color,
            category=data.category,
            application_id=data.application_id,
            status=DefStatus.draft.value,
            version=1,
            definition={"nodes": [], "schemaVersion": 1},
            sys_creator_id=user_id,
        )
        db.add(wf)
        await db.commit()
        await db.refresh(wf)
        return wf

    @classmethod
    async def get_by_id(cls, db: AsyncSession, wf_id: str) -> Optional[WorkflowDefinition]:
        """按 ID 获取"""
        result = await db.execute(
            select(WorkflowDefinition).where(
                WorkflowDefinition.id == wf_id,
                WorkflowDefinition.is_deleted == False,  # noqa: E712
            )
        )
        return result.scalar_one_or_none()

    @classmethod
    async def get_by_code(cls, db: AsyncSession, code: str) -> Optional[WorkflowDefinition]:
        """按编码获取"""
        result = await db.execute(
            select(WorkflowDefinition).where(
                WorkflowDefinition.code == code,
                WorkflowDefinition.is_deleted == False,  # noqa: E712
            )
        )
        return result.scalar_one_or_none()

    @classmethod
    async def list_definitions(
        cls, db: AsyncSession,
        page: int = 1, page_size: int = 20,
        status: Optional[str] = None,
        keyword: Optional[str] = None,
    ) -> Tuple[List[WorkflowDefinition], int]:
        """分页列表"""
        query = select(WorkflowDefinition).where(
            WorkflowDefinition.is_deleted == False,  # noqa: E712
        )
        count_query = select(func.count()).select_from(WorkflowDefinition).where(
            WorkflowDefinition.is_deleted == False,  # noqa: E712
        )

        if status:
            query = query.where(WorkflowDefinition.status == status)
            count_query = count_query.where(WorkflowDefinition.status == status)
        if keyword:
            query = query.where(WorkflowDefinition.name.contains(keyword))
            count_query = count_query.where(WorkflowDefinition.name.contains(keyword))

        total = (await db.execute(count_query)).scalar() or 0
        query = query.order_by(desc(WorkflowDefinition.sys_create_datetime))
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(query)
        return list(result.scalars().all()), total

    @classmethod
    async def update(
        cls, db: AsyncSession, wf_id: str, data: WorkflowDefinitionUpdate, user_id: str
    ) -> Optional[WorkflowDefinition]:
        """更新流程定义（仅草稿态可编辑）"""
        wf = await cls.get_by_id(db, wf_id)
        if not wf:
            return None
        if wf.status != DefStatus.draft.value:
            raise ValueError("已发布的流程不可直接编辑，请创建新版本")

        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(wf, key, value)
        wf.has_unpublished_changes = True
        wf.sys_modifier_id = user_id

        await db.commit()
        await db.refresh(wf)
        return wf

    @classmethod
    async def delete(cls, db: AsyncSession, wf_id: str) -> bool:
        """软删除"""
        wf = await cls.get_by_id(db, wf_id)
        if not wf:
            return False
        wf.is_deleted = True
        await db.commit()
        return True

    # ==================== 发布 ====================

    @classmethod
    async def publish(
        cls, db: AsyncSession, wf_id: str, description: str, user_id: str
    ) -> WorkflowDefinition:
        """发布流程定义"""
        wf = await cls.get_by_id(db, wf_id)
        if not wf:
            raise ValueError("流程定义不存在")
        if wf.status != DefStatus.draft.value:
            raise ValueError("仅草稿态可发布")

        # 校验
        validation = await cls.validate(wf.definition or {})
        if not validation.valid:
            raise ValueError(f"流程定义校验失败: {'; '.join(validation.errors)}")

        # 保存版本历史
        version_record = WorkflowDefinitionVersion(
            workflow_id=wf.id,
            version=wf.version,
            definition=wf.definition,
            form_code=wf.form_code,
            description=description,
            published_by_id=user_id,
            published_at=datetime.now(timezone.utc),
            sys_creator_id=user_id,
        )
        db.add(version_record)

        # 更新定义
        wf.published_version = wf.version
        wf.published_definition = wf.definition
        wf.published_at = datetime.now(timezone.utc)
        wf.status = DefStatus.published.value
        wf.has_unpublished_changes = False
        wf.version += 1  # 发布后草稿版本号递增，避免版本历史唯一索引冲突

        await db.commit()
        await db.refresh(wf)
        return wf

    @classmethod
    async def disable(cls, db: AsyncSession, wf_id: str) -> WorkflowDefinition:
        """停用流程"""
        wf = await cls.get_by_id(db, wf_id)
        if not wf:
            raise ValueError("流程定义不存在")
        wf.status = DefStatus.disabled.value
        await db.commit()
        await db.refresh(wf)
        return wf

    # ==================== 版本 ====================

    @classmethod
    async def get_versions(
        cls, db: AsyncSession, wf_id: str
    ) -> List[WorkflowDefinitionVersion]:
        """获取版本历史"""
        result = await db.execute(
            select(WorkflowDefinitionVersion).where(
                WorkflowDefinitionVersion.workflow_id == wf_id,
            ).order_by(desc(WorkflowDefinitionVersion.version))
        )
        return list(result.scalars().all())

    @classmethod
    async def rollback_version(
        cls, db: AsyncSession, wf_id: str, version: int
    ) -> WorkflowDefinition:
        """回滚到指定版本"""
        wf = await cls.get_by_id(db, wf_id)
        if not wf:
            raise ValueError("流程定义不存在")

        result = await db.execute(
            select(WorkflowDefinitionVersion).where(
                WorkflowDefinitionVersion.workflow_id == wf_id,
                WorkflowDefinitionVersion.version == version,
            )
        )
        version_record = result.scalar_one_or_none()
        if not version_record:
            raise ValueError(f"版本 {version} 不存在")

        wf.definition = version_record.definition
        wf.form_code = version_record.form_code
        wf.has_unpublished_changes = True
        await db.commit()
        await db.refresh(wf)
        return wf

    # ==================== 校验 ====================

    @classmethod
    async def validate(cls, definition: Dict[str, Any]) -> WorkflowValidateResponse:
        """
        校验流程定义结构。
        检查项：至少有 start/end 节点、条件分支至少一个 isDefault、节点 ID 唯一。
        """
        errors: List[str] = []
        nodes = definition.get("nodes", [])

        if not nodes:
            errors.append("流程定义不能为空")
            return WorkflowValidateResponse(valid=False, errors=errors)

        # 检查 start/end 节点
        node_types = [n.get("type") for n in nodes]
        if "start" not in node_types:
            errors.append("缺少开始节点")
        if "end" not in node_types:
            errors.append("缺少结束节点")

        # 检查节点 ID 唯一
        node_ids = [n.get("id") for n in nodes if n.get("id")]
        if len(node_ids) != len(set(node_ids)):
            errors.append("存在重复的节点ID")

        # 检查条件分支至少一个默认
        for node in nodes:
            if node.get("type") == "condition":
                branches = node.get("branches", [])
                if not any(b.get("isDefault") for b in branches):
                    errors.append(f"条件节点「{node.get('name', '')}」缺少默认分支")

        return WorkflowValidateResponse(valid=len(errors) == 0, errors=errors)
