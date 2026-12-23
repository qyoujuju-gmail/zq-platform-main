#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
应用级联删除：删除应用时同步清理所有绑定资源
"""
import logging
from typing import List, Type

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.knowledge.models.annotation_model import KnowledgeAnnotation
from ai_platform.knowledge.models.document_model import KnowledgeDocument
from ai_platform.knowledge.models.knowledge_base_model import KnowledgeBase
from ai_platform.knowledge.models.knowledge_term_model import KnowledgeTerm
from ai_platform.knowledge.models.paragraph_model import KnowledgeParagraph
from ai_platform.knowledge.models.segment_model import KnowledgeSegment
from ai_platform.models.agent import Agent, AgentConversation, AgentMessage
from ai_platform.models.workflow import AIWorkflow, AIWorkflowRun, AIWorkflowVersion
from core.application.model import Application
from core.data_source.model import DataSource
from core.dict.model import Dict
from core.dict_item.model import DictItem
from core.menu.model import Menu
from core.ui_config.model import UIConfig
from online_dev.form_manager.model import FormMeta, FormSubTable
from online_dev.page_manager.model import PageMeta
from scheduler.model import SchedulerJob, SchedulerLog

logger = logging.getLogger(__name__)


async def _fetch_ids(
    db: AsyncSession,
    model,
    application_id: str,
    *,
    include_deleted: bool = False,
) -> List[str]:
    """查询指定应用下某模型的记录 ID 列表。

    hard 删除时应 include_deleted=True，避免已软删子资源残留占用唯一 code。
    """
    conditions = [model.application_id == application_id]
    if not include_deleted and hasattr(model, "is_deleted"):
        conditions.append(model.is_deleted == False)  # noqa: E712
    stmt = select(model.id).where(*conditions)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def _fetch_ids_by_field(
    db: AsyncSession,
    model,
    field_name: str,
    values: List[str],
    *,
    include_deleted: bool = False,
) -> List[str]:
    """按外键字段批量查询记录 ID"""
    if not values:
        return []
    conditions = [getattr(model, field_name).in_(values)]
    if not include_deleted and hasattr(model, "is_deleted"):
        conditions.append(model.is_deleted == False)  # noqa: E712
    stmt = select(model.id).where(*conditions)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def _delete_by_ids(
    db: AsyncSession,
    model: Type,
    ids: List[str],
    hard: bool,
) -> int:
    """按 ID 批量删除或软删除"""
    if not ids:
        return 0
    if hard:
        result = await db.execute(delete(model).where(model.id.in_(ids)))
    else:
        result = await db.execute(
            update(model).where(model.id.in_(ids)).values(is_deleted=True)
        )
    return result.rowcount or 0


async def _delete_by_field(
    db: AsyncSession,
    model: Type,
    field_name: str,
    values: List[str],
    hard: bool,
) -> int:
    """按外键字段批量删除或软删除"""
    if not values:
        return 0
    field = getattr(model, field_name)
    if hard:
        result = await db.execute(delete(model).where(field.in_(values)))
    else:
        result = await db.execute(
            update(model).where(field.in_(values)).values(is_deleted=True)
        )
    return result.rowcount or 0


async def _delete_forms(db: AsyncSession, application_id: str, hard: bool) -> int:
    """删除表单及发布资源（不含业务物理表）"""
    from online_dev.form_manager.service import FormService

    conditions = [FormMeta.application_id == application_id]
    if not hard:
        conditions.append(FormMeta.is_deleted == False)  # noqa: E712
    forms = list((await db.execute(select(FormMeta).where(*conditions))).scalars().all())
    if not forms:
        return 0

    form_ids = [f.id for f in forms]
    for form in forms:
        await FormService._cleanup_form_publish_resources(db, form)

    await _delete_by_field(db, FormSubTable, "form_id", form_ids, hard)

    if hard:
        await db.execute(delete(FormMeta).where(FormMeta.id.in_(form_ids)))
    else:
        await db.execute(
            update(FormMeta).where(FormMeta.id.in_(form_ids)).values(is_deleted=True)
        )
    return len(form_ids)


async def _delete_pages(db: AsyncSession, application_id: str, hard: bool) -> int:
    """删除页面及发布资源"""
    from online_dev.page_manager.service import PageService

    conditions = [PageMeta.application_id == application_id]
    if not hard:
        conditions.append(PageMeta.is_deleted == False)  # noqa: E712
    pages = list((await db.execute(select(PageMeta).where(*conditions))).scalars().all())
    if not pages:
        return 0

    page_ids = [p.id for p in pages]
    for page in pages:
        await PageService._cleanup_page_publish_resources(db, page)

    if hard:
        await db.execute(delete(PageMeta).where(PageMeta.id.in_(page_ids)))
    else:
        await db.execute(
            update(PageMeta)
            .where(PageMeta.id.in_(page_ids))
            .values(is_deleted=True, status="draft")
        )
    return len(page_ids)


async def _delete_dicts(db: AsyncSession, application_id: str, hard: bool) -> int:
    """删除应用字典及字典项"""
    dict_ids = await _fetch_ids(db, Dict, application_id, include_deleted=hard)
    if not dict_ids:
        return 0

    await _delete_by_field(db, DictItem, "dict_id", dict_ids, hard)
    await _delete_by_ids(db, Dict, dict_ids, hard)
    return len(dict_ids)


async def _delete_scheduler_jobs(db: AsyncSession, application_id: str, hard: bool) -> int:
    """删除定时任务并从调度器移除"""
    from scheduler.service import scheduler_service

    conditions = [SchedulerJob.application_id == application_id]
    if not hard:
        conditions.append(SchedulerJob.is_deleted == False)  # noqa: E712
    jobs = list((await db.execute(select(SchedulerJob).where(*conditions))).scalars().all())
    if not jobs:
        return 0

    if scheduler_service.is_running():
        for job in jobs:
            try:
                await scheduler_service.remove_job(job.code)
            except Exception as exc:
                logger.warning("从调度器移除任务失败 %s: %s", job.code, exc)

    job_ids = [j.id for j in jobs]
    if hard:
        await db.execute(delete(SchedulerLog).where(SchedulerLog.job_id.in_(job_ids)))
        await db.execute(delete(SchedulerJob).where(SchedulerJob.id.in_(job_ids)))
    else:
        await db.execute(
            update(SchedulerJob).where(SchedulerJob.id.in_(job_ids)).values(is_deleted=True)
        )
    return len(job_ids)


async def _delete_knowledge_bases(db: AsyncSession, application_id: str, hard: bool) -> int:
    """删除知识库及文档、分段；外部索引仅在物理删除时清理"""
    kb_ids = await _fetch_ids(db, KnowledgeBase, application_id, include_deleted=hard)
    if not kb_ids:
        return 0

    await _delete_by_field(db, KnowledgeSegment, "knowledge_base_id", kb_ids, hard)
    await _delete_by_field(db, KnowledgeParagraph, "knowledge_base_id", kb_ids, hard)
    await _delete_by_field(db, KnowledgeDocument, "knowledge_base_id", kb_ids, hard)
    await _delete_by_field(db, KnowledgeAnnotation, "knowledge_base_id", kb_ids, hard)
    await _delete_by_field(db, KnowledgeTerm, "knowledge_base_id", kb_ids, hard)
    await _delete_by_ids(db, KnowledgeBase, kb_ids, hard)

    if hard:
        try:
            from ai_platform.knowledge.services.fulltext_sync_service import (
                delete_by_knowledge_base,
            )

            for kb_id in kb_ids:
                await delete_by_knowledge_base(kb_id)
        except Exception as exc:
            logger.warning("删除 Elasticsearch 全文索引失败: %s", exc)

        try:
            from ai_platform.knowledge.vector_store import get_vector_store

            vector_store = get_vector_store()
            for kb_id in kb_ids:
                try:
                    await vector_store.delete_collection(kb_id)
                except Exception as exc:
                    logger.warning("删除 Qdrant collection 失败 %s: %s", kb_id, exc)
        except Exception as exc:
            logger.warning("初始化向量存储失败: %s", exc)

    return len(kb_ids)


async def _delete_ai_workflows(db: AsyncSession, application_id: str, hard: bool) -> int:
    """删除 AI 工作流及版本、运行记录"""
    workflow_ids = await _fetch_ids(db, AIWorkflow, application_id, include_deleted=hard)
    if not workflow_ids:
        return 0

    await _delete_by_field(db, AIWorkflowRun, "workflow_id", workflow_ids, hard)
    await _delete_by_field(db, AIWorkflowVersion, "workflow_id", workflow_ids, hard)
    await _delete_by_ids(db, AIWorkflow, workflow_ids, hard)
    return len(workflow_ids)


async def _delete_data_sources(db: AsyncSession, application_id: str, hard: bool) -> int:
    """删除数据源并清理缓存"""
    from core.data_source.service import DataSourceService

    conditions = [DataSource.application_id == application_id]
    if not hard:
        conditions.append(DataSource.is_deleted == False)  # noqa: E712
    sources = list((await db.execute(select(DataSource).where(*conditions))).scalars().all())
    if not sources:
        return 0

    source_ids = [s.id for s in sources]
    count = await _delete_by_ids(db, DataSource, source_ids, hard)
    for source in sources:
        await DataSourceService.clear_cache(source.code)
    return count


async def _delete_agents(db: AsyncSession, application_id: str, hard: bool) -> int:
    """删除智能体及对话、消息"""
    agent_ids = await _fetch_ids(db, Agent, application_id, include_deleted=hard)
    if not agent_ids:
        return 0

    conversation_ids = await _fetch_ids_by_field(
        db, AgentConversation, "agent_id", agent_ids, include_deleted=hard
    )
    if conversation_ids:
        await _delete_by_field(db, AgentMessage, "conversation_id", conversation_ids, hard)
        await _delete_by_ids(db, AgentConversation, conversation_ids, hard)

    await _delete_by_ids(db, Agent, agent_ids, hard)
    return len(agent_ids)


async def _delete_menus(db: AsyncSession, application_id: str, hard: bool) -> int:
    """删除应用菜单；硬删时同步清理 Permission（逻辑外键无 DB CASCADE）。

    系统菜单（is_system=True）不随应用删除，仅解除 application_id 绑定。
    """
    # 系统菜单只解绑，避免误删平台脚手架
    await db.execute(
        update(Menu)
        .where(
            Menu.application_id == application_id,
            Menu.is_system == True,  # noqa: E712
        )
        .values(application_id=None)
    )

    app_menu_filter = (
        Menu.application_id == application_id,
        Menu.is_system == False,  # noqa: E712
    )

    if hard:
        menu_ids = list(
            (
                await db.execute(select(Menu.id).where(*app_menu_filter))
            ).scalars().all()
        )
        if menu_ids:
            from core.permission.model import Permission

            await db.execute(delete(Permission).where(Permission.menu_id.in_(menu_ids)))
        result = await db.execute(delete(Menu).where(*app_menu_filter))
    else:
        result = await db.execute(
            update(Menu)
            .where(
                *app_menu_filter,
                Menu.is_deleted == False,  # noqa: E712
            )
            .values(is_deleted=True)
        )
    return result.rowcount or 0


async def delete_application_cascade(
    db: AsyncSession,
    application_id: str,
    hard: bool = True,
    auto_commit: bool = True,
) -> bool:
    """
    删除应用并级联清理所有绑定资源

    :param db: 数据库会话
    :param application_id: 应用 ID
    :param hard: True 物理删除，False 逻辑删除
    :param auto_commit: 是否自动提交（导入覆盖模式需与新建同事务提交）
    :return: 是否删除成功
    """
    conditions = [Application.id == application_id]
    if not hard:
        conditions.append(Application.is_deleted == False)  # noqa: E712
    app = (await db.execute(select(Application).where(*conditions))).scalar_one_or_none()
    if not app:
        return False

    app_code = app.code
    stats = {}
    committed = False

    try:
        stats["forms"] = await _delete_forms(db, application_id, hard)
        stats["pages"] = await _delete_pages(db, application_id, hard)

        stats["menus"] = await _delete_menus(db, application_id, hard)
        stats["dicts"] = await _delete_dicts(db, application_id, hard)
        stats["data_sources"] = await _delete_data_sources(db, application_id, hard)

        ui_config_ids = await _fetch_ids(
            db, UIConfig, application_id, include_deleted=hard
        )
        stats["ui_configs"] = await _delete_by_ids(db, UIConfig, ui_config_ids, hard)

        stats["scheduler_jobs"] = await _delete_scheduler_jobs(db, application_id, hard)

        # 智能体需在 AI 工作流之前删除（对话可能引用 workflow_run）
        stats["ai_agents"] = await _delete_agents(db, application_id, hard)
        stats["ai_workflows"] = await _delete_ai_workflows(db, application_id, hard)

        stats["knowledge_bases"] = await _delete_knowledge_bases(db, application_id, hard)

        if hard:
            await db.delete(app)
        else:
            app.is_deleted = True

        if auto_commit:
            await db.commit()
            committed = True
        else:
            await db.flush()

        if auto_commit:
            try:
                from core.menu.service import MenuService

                await MenuService.invalidate_app_menu_cache(app_code)
                await MenuService.invalidate_cache()
            except Exception as exc:
                logger.warning("删除后失效菜单缓存失败（数据已删除）: %s", exc)
            try:
                from utils.permission import api_permission_checker

                await api_permission_checker.clear_cache()
            except Exception as exc:
                logger.warning("删除后清理 API 权限缓存失败（数据已删除）: %s", exc)

        logger.info(
            "应用级联删除完成: id=%s code=%s hard=%s stats=%s",
            application_id,
            app_code,
            hard,
            stats,
        )
        return True
    except Exception:
        if not committed:
            await db.rollback()
        logger.exception(
            "应用级联删除失败: id=%s code=%s hard=%s",
            application_id,
            app_code,
            hard,
        )
        raise
