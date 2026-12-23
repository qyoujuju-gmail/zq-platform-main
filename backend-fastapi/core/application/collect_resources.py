#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""按 application_id 收集绑定资源 ID（与 cascade_delete 对称）"""
from __future__ import annotations

from typing import Dict, List, Type

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.knowledge.models.knowledge_base_model import KnowledgeBase
from ai_platform.models.agent import Agent
from ai_platform.models.workflow import AIWorkflow
from core.data_source.model import DataSource
from core.dict.model import Dict
from core.menu.model import Menu
from core.ui_config.model import UIConfig
from online_dev.form_manager.model import FormMeta
from online_dev.page_manager.model import PageMeta
from scheduler.model import SchedulerJob


async def _fetch_ids(db: AsyncSession, model: Type, application_id: str) -> List[str]:
    stmt = select(model.id).where(
        model.application_id == application_id,
        model.is_deleted == False,  # noqa: E712
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def collect_resource_ids(db: AsyncSession, application_id: str) -> Dict[str, List[str]]:
    """收集应用下各资源类型的记录 ID"""
    return {
        "dict": await _fetch_ids(db, Dict, application_id),
        "data_source": await _fetch_ids(db, DataSource, application_id),
        "form": await _fetch_ids(db, FormMeta, application_id),
        "page": await _fetch_ids(db, PageMeta, application_id),
        "ai_workflow": await _fetch_ids(db, AIWorkflow, application_id),
        "agent": await _fetch_ids(db, Agent, application_id),
        "knowledge_base": await _fetch_ids(db, KnowledgeBase, application_id),
        "scheduler_job": await _fetch_ids(db, SchedulerJob, application_id),
        "ui_config": await _fetch_ids(db, UIConfig, application_id),
        "menu": await _fetch_ids(db, Menu, application_id),
    }
