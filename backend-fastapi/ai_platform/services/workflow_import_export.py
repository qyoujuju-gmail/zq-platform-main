#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI 工作流导入/导出
"""
import copy
import logging
from typing import Any, Dict, List, Optional, Set

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.models import AIWorkflow

logger = logging.getLogger(__name__)


class WorkflowImportExportException(Exception):
    """工作流导入导出异常"""
    pass


def _collect_subflow_codes_from_definition(definition: Dict[str, Any]) -> Set[str]:
    codes: Set[str] = set()
    for node in definition.get("nodes") or []:
        data = node.get("data") or {}
        code = data.get("subflow_code")
        if code:
            codes.add(code)
    return codes


def _collect_subflow_ids_from_definition(definition: Dict[str, Any]) -> Set[str]:
    ids: Set[str] = set()
    for node in definition.get("nodes") or []:
        data = node.get("data") or {}
        sid = data.get("subflow_id")
        if sid:
            ids.add(sid)
    return ids


def _collect_knowledge_base_ids_from_definition(definition: Dict[str, Any]) -> Set[str]:
    ids: Set[str] = set()
    for node in definition.get("nodes") or []:
        data = node.get("data") or {}
        for kid in data.get("knowledge_base_ids") or []:
            if kid:
                ids.add(kid)
    return ids


def _definition_export_kb_ids_to_codes(
    definition: Dict[str, Any],
    id_to_code: Dict[str, str],
) -> tuple[Dict[str, Any], List[str]]:
    """导出时将检索节点 knowledge_base_ids 转为 knowledge_base_codes；无法解析的剥离"""
    result = copy.deepcopy(definition or {})
    unresolved_all: List[str] = []
    for node in result.get("nodes") or []:
        data = node.get("data")
        if not isinstance(data, dict):
            continue
        kb_ids = data.get("knowledge_base_ids") or []
        if not kb_ids:
            continue
        codes = [id_to_code[k] for k in kb_ids if k in id_to_code]
        unresolved = [str(k) for k in kb_ids if k not in id_to_code]
        if codes:
            data["knowledge_base_codes"] = codes
        unresolved_all.extend(unresolved)
        data.pop("knowledge_base_ids", None)
    return result, unresolved_all


def _definition_import_kb_codes_to_ids(
    definition: Dict[str, Any],
    code_to_id: Dict[str, str],
) -> tuple[Dict[str, Any], List[str], List[str]]:
    """导入时将 knowledge_base_codes 解析为 knowledge_base_ids；残留仅 ID 视为不可移植"""
    result = copy.deepcopy(definition or {})
    unresolved: List[str] = []
    legacy_ids: List[str] = []
    for node in result.get("nodes") or []:
        data = node.get("data")
        if not isinstance(data, dict):
            continue
        codes = data.pop("knowledge_base_codes", None)
        legacy = data.pop("knowledge_base_ids", None)
        if codes:
            ids = []
            for code in codes:
                kb_id = code_to_id.get(code)
                if kb_id:
                    ids.append(kb_id)
                else:
                    unresolved.append(code)
            if ids:
                data["knowledge_base_ids"] = ids
        elif legacy:
            legacy_ids.extend(str(x) for x in legacy if x)
    return result, unresolved, legacy_ids


def _definition_export_subflow_ids_to_codes(
    definition: Dict[str, Any],
    id_to_code: Dict[str, str],
) -> tuple[Dict[str, Any], List[str]]:
    """导出时将子流程节点 subflow_id 转为 subflow_code；无法解析的 ID 剥离"""
    result = copy.deepcopy(definition or {})
    unresolved: List[str] = []
    for node in result.get("nodes") or []:
        data = node.get("data")
        if not isinstance(data, dict):
            continue
        sid = data.get("subflow_id")
        if not sid:
            continue
        if sid in id_to_code:
            data["subflow_code"] = id_to_code[sid]
            data.pop("subflow_id", None)
        else:
            unresolved.append(str(sid))
            data.pop("subflow_id", None)
    return result, unresolved


def _definition_import_subflow_codes_to_ids(
    definition: Dict[str, Any],
    code_to_id: Dict[str, str],
) -> tuple[Dict[str, Any], List[str], List[str]]:
    """导入时将 subflow_code 解析为 subflow_id；残留仅 ID 视为不可移植"""
    result = copy.deepcopy(definition or {})
    unresolved: List[str] = []
    legacy_ids: List[str] = []
    for node in result.get("nodes") or []:
        data = node.get("data")
        if not isinstance(data, dict):
            continue
        code = data.pop("subflow_code", None)
        legacy_id = data.pop("subflow_id", None)
        if code:
            wf_id = code_to_id.get(code)
            if wf_id:
                data["subflow_id"] = wf_id
            else:
                unresolved.append(code)
        elif legacy_id:
            legacy_ids.append(str(legacy_id))
    return result, unresolved, legacy_ids


async def export_config(db: AsyncSession, workflow_id: str) -> Dict[str, Any]:
    """导出工作流配置（草稿 definition，子流程引用使用 code）"""
    result = await db.execute(
        select(AIWorkflow).where(
            AIWorkflow.id == workflow_id,
            AIWorkflow.is_deleted == False,
        )
    )
    workflow = result.scalar_one_or_none()
    if not workflow:
        raise WorkflowImportExportException("工作流不存在")

    definition = copy.deepcopy(workflow.definition or {})
    subflow_ids = _collect_subflow_ids_from_definition(definition)
    kb_ids = _collect_knowledge_base_ids_from_definition(definition)

    id_to_code: Dict[str, str] = {}
    if subflow_ids:
        rows = await db.execute(
            select(AIWorkflow.id, AIWorkflow.code).where(
                AIWorkflow.id.in_(subflow_ids),
                AIWorkflow.is_deleted == False,
            )
        )
        id_to_code = {row.id: row.code for row in rows}

    kb_id_to_code: Dict[str, str] = {}
    if kb_ids:
        from ai_platform.knowledge.models import KnowledgeBase

        kb_rows = await db.execute(
            select(KnowledgeBase.id, KnowledgeBase.code).where(
                KnowledgeBase.id.in_(kb_ids),
                KnowledgeBase.is_deleted == False,
            )
        )
        kb_id_to_code = {row.id: row.code for row in kb_rows}

    definition, unresolved_subflow = _definition_export_subflow_ids_to_codes(
        definition, id_to_code
    )
    definition, unresolved_kb = _definition_export_kb_ids_to_codes(
        definition, kb_id_to_code
    )
    warnings: List[str] = []
    if unresolved_subflow:
        warnings.append(
            f"子流程 ID 无法解析为编码，已剥离: {', '.join(unresolved_subflow)}"
        )
    if unresolved_kb:
        warnings.append(
            f"知识库 ID 无法解析为编码，已剥离: {', '.join(unresolved_kb)}"
        )

    payload = {
        "name": workflow.name,
        "code": workflow.code,
        "workflow_type": workflow.workflow_type or "general",
        "description": workflow.description or "",
        "is_global": workflow.is_global or False,
        "definition": definition,
        "input_variables": workflow.input_variables or [],
        "output_variables": workflow.output_variables or [],
        "status": workflow.status or "draft",
    }
    if warnings:
        payload["_warnings"] = warnings
    return payload



async def check_import(db: AsyncSession, code: str) -> Dict[str, Any]:
    """导入预检查：编码是否冲突"""
    code_exists = False
    if code:
        result = await db.execute(
            select(AIWorkflow).where(
                AIWorkflow.code == code,
                AIWorkflow.is_deleted == False,
            )
        )
        code_exists = result.scalar_one_or_none() is not None

    return {
        "code_exists": code_exists,
        "can_import": not code_exists,
    }


async def import_config(db: AsyncSession, data: Dict[str, Any]) -> AIWorkflow:
    """导入工作流配置"""
    required_fields = ["name", "code"]
    for field in required_fields:
        if not data.get(field):
            raise WorkflowImportExportException(f"缺少必要字段: {field}")

    exists = await db.execute(
        select(AIWorkflow).where(
            AIWorkflow.code == data["code"],
            AIWorkflow.is_deleted == False,
        )
    )
    if exists.scalar_one_or_none():
        raise WorkflowImportExportException(f"工作流编码已存在: {data['code']}")

    definition = copy.deepcopy(data.get("definition") or {})
    subflow_codes = _collect_subflow_codes_from_definition(definition)
    kb_codes: Set[str] = set()
    for node in definition.get("nodes") or []:
        node_data = node.get("data") or {}
        for code in node_data.get("knowledge_base_codes") or []:
            if code:
                kb_codes.add(code)

    code_to_id: Dict[str, str] = {}
    if subflow_codes:
        rows = await db.execute(
            select(AIWorkflow.id, AIWorkflow.code).where(
                AIWorkflow.code.in_(subflow_codes),
                AIWorkflow.is_deleted == False,
            )
        )
        code_to_id = {row.code: row.id for row in rows}

    kb_code_to_id: Dict[str, str] = {}
    if kb_codes:
        from ai_platform.knowledge.models import KnowledgeBase

        kb_rows = await db.execute(
            select(KnowledgeBase.id, KnowledgeBase.code).where(
                KnowledgeBase.code.in_(kb_codes),
                KnowledgeBase.is_deleted == False,
            )
        )
        kb_code_to_id = {row.code: row.id for row in kb_rows}

    definition, unresolved_subflow, legacy_subflow = _definition_import_subflow_codes_to_ids(
        definition, code_to_id
    )
    if legacy_subflow:
        raise WorkflowImportExportException(
            "AI 工作流含不可移植的 subflow_id（缺少 subflow_code），请使用新版导出包"
        )
    if unresolved_subflow:
        raise WorkflowImportExportException(
            f"子流程不存在: {', '.join(unresolved_subflow)}"
        )

    definition, unresolved_kb, legacy_kb = _definition_import_kb_codes_to_ids(
        definition, kb_code_to_id
    )
    if legacy_kb:
        raise WorkflowImportExportException(
            "AI 工作流含不可移植的 knowledge_base_ids（缺少 knowledge_base_codes），请使用新版导出包"
        )
    if unresolved_kb:
        raise WorkflowImportExportException(
            f"知识库不存在: {', '.join(unresolved_kb)}"
        )

    want_published = (data.get("status") or "").strip() == "published"
    workflow = AIWorkflow(
        application_id=data.get("application_id"),
        is_global=data.get("is_global", False),
        name=data["name"],
        code=data["code"],
        workflow_type=data.get("workflow_type", "general"),
        description=data.get("description", ""),
        definition=definition,
        input_variables=data.get("input_variables") or [],
        output_variables=data.get("output_variables") or [],
        status="draft",
        version=1,
        published_version=None,
        published_at=None,
        published_definition=None,
    )
    db.add(workflow)
    await db.flush()
    await db.refresh(workflow)

    if want_published:
        from ai_platform.services.workflow_service import AIWorkflowService

        svc = AIWorkflowService(db)
        published = await svc.publish_workflow(
            workflow.id, description="应用导入自动发布"
        )
        if not published:
            raise WorkflowImportExportException(
                f"AI 工作流导入后发布失败: {workflow.code}"
            )
        workflow = published

    logger.info("工作流导入成功: %s", workflow.code)
    return workflow
