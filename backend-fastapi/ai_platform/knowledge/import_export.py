#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""知识库配置 JSON 导入/导出"""
from __future__ import annotations

import logging
from typing import Any, Dict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.knowledge.models.knowledge_base_model import KnowledgeBase
from ai_platform.models import LLMModel

logger = logging.getLogger(__name__)


class KnowledgeBaseImportExportException(Exception):
    pass


async def _resolve_model_name(db: AsyncSession, model_id: str) -> str:
    if not model_id:
        return ""
    result = await db.execute(
        select(LLMModel.model_name).where(
            LLMModel.id == model_id,
            LLMModel.is_deleted == False,  # noqa: E712
        )
    )
    row = result.first()
    return row[0] if row else ""


async def _resolve_model_id(db: AsyncSession, model_name: str) -> str:
    if not model_name:
        return ""
    result = await db.execute(
        select(LLMModel.id).where(
            LLMModel.model_name == model_name,
            LLMModel.is_deleted == False,  # noqa: E712
        )
    )
    row = result.first()
    return row[0] if row else ""


async def export_config(db: AsyncSession, kb_id: str) -> Dict[str, Any]:
    result = await db.execute(
        select(KnowledgeBase).where(
            KnowledgeBase.id == kb_id,
            KnowledgeBase.is_deleted == False,  # noqa: E712
        )
    )
    kb = result.scalar_one_or_none()
    if not kb:
        raise KnowledgeBaseImportExportException("知识库不存在")

    embedding_model_name = await _resolve_model_name(db, kb.embedding_model_id)
    rerank_model_name = await _resolve_model_name(db, kb.rerank_model_id)

    return {
        "name": kb.name,
        "code": kb.code,
        "description": kb.description or "",
        "icon": kb.icon or "",
        "is_global": kb.is_global or False,
        "embedding_model_name": embedding_model_name,
        "embedding_dimensions": kb.embedding_dimensions or 1536,
        "chunk_strategy": kb.chunk_strategy or "recursive",
        "chunk_size": kb.chunk_size or 500,
        "chunk_overlap": kb.chunk_overlap or 50,
        "paragraph_size": kb.paragraph_size or 4096,
        "separator": kb.separator,
        "retrieval_mode": kb.retrieval_mode or "hybrid",
        "top_k": kb.top_k or 5,
        "score_threshold": kb.score_threshold if kb.score_threshold is not None else 0.5,
        "rerank_enabled": kb.rerank_enabled or False,
        "rerank_model_name": rerank_model_name,
        "retrieval_weight": kb.retrieval_weight if kb.retrieval_weight is not None else 1.0,
        "process_rules": kb.process_rules,
        "indexing_technique": kb.indexing_technique or "high_quality",
        "knowledge_type": kb.knowledge_type or "general",
        "status": kb.status or "active",
    }


async def check_import(db: AsyncSession, code: str) -> Dict[str, Any]:
    code_exists = False
    if code:
        result = await db.execute(
            select(KnowledgeBase.id).where(
                KnowledgeBase.code == code,
                KnowledgeBase.is_deleted == False,  # noqa: E712
            )
        )
        code_exists = result.scalar_one_or_none() is not None
    return {
        "code_exists": code_exists,
        "can_import": not code_exists,
    }


async def import_config(db: AsyncSession, data: Dict[str, Any]) -> KnowledgeBase:
    code = (data.get("code") or "").strip()
    if not code or not data.get("name"):
        raise KnowledgeBaseImportExportException("缺少必要字段: name 或 code")

    check = await check_import(db, code)
    if check["code_exists"]:
        raise KnowledgeBaseImportExportException(f"知识库编码已存在: {code}")

    embedding_name = (data.get("embedding_model_name") or "").strip()
    embedding_model_id = await _resolve_model_id(db, embedding_name)
    if embedding_name and not embedding_model_id:
        raise KnowledgeBaseImportExportException(
            f"嵌入模型不存在: {embedding_name}"
        )

    rerank_name = (data.get("rerank_model_name") or "").strip()
    rerank_model_id = await _resolve_model_id(db, rerank_name)
    if data.get("rerank_enabled") and rerank_name and not rerank_model_id:
        raise KnowledgeBaseImportExportException(
            f"重排序模型不存在: {rerank_name}"
        )

    kb = KnowledgeBase(
        application_id=data.get("application_id"),
        is_global=data.get("is_global", False),
        name=data["name"],
        code=code,
        description=data.get("description") or "",
        icon=data.get("icon") or "",
        embedding_model_id=embedding_model_id or None,
        embedding_dimensions=data.get("embedding_dimensions", 1536),
        chunk_strategy=data.get("chunk_strategy", "recursive"),
        chunk_size=data.get("chunk_size", 500),
        chunk_overlap=data.get("chunk_overlap", 50),
        paragraph_size=data.get("paragraph_size", 4096),
        separator=data.get("separator"),
        retrieval_mode=data.get("retrieval_mode", "hybrid"),
        top_k=data.get("top_k", 5),
        score_threshold=data.get("score_threshold", 0.5),
        rerank_enabled=data.get("rerank_enabled", False),
        rerank_model_id=rerank_model_id or None,
        retrieval_weight=data.get("retrieval_weight", 1.0),
        process_rules=data.get("process_rules"),
        indexing_technique=data.get("indexing_technique", "high_quality"),
        knowledge_type=data.get("knowledge_type", "general"),
        status=data.get("status", "active"),
    )
    from app.base_service import BaseService
    BaseService.apply_create_audit_fields(kb)
    db.add(kb)
    await db.flush()
    await db.refresh(kb)
    logger.info("知识库配置导入成功: %s", kb.code)
    return kb
