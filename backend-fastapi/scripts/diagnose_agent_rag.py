#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Agent RAG 诊断脚本（自主规划 + 对话流）

用于排查：Agent 已绑定知识库，但对话时未引用知识库内容。

用法示例：
  cd backend-fastapi
  python scripts/diagnose_agent_rag.py --agent-name 药品 --kb-code test --query "阿司匹林用法"
  python scripts/diagnose_agent_rag.py --agent-code drug_agent --query "某个问题"
  python scripts/diagnose_agent_rag.py --list-agents
  python scripts/diagnose_agent_rag.py --list-kbs
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import func, or_, select

from app.database import AsyncSessionLocal
from ai_platform.knowledge.models import KnowledgeBase, KnowledgeDocument, KnowledgeSegment
from ai_platform.knowledge.services.rechat_service import build_retrieval_reasoning_step
from ai_platform.knowledge.services.retrieval_service import (
    RetrievalService,
    should_filter_by_score_threshold,
)
from ai_platform.models import Agent
from ai_platform.models.workflow import AIWorkflow
from ai_platform.services.agent_service import AgentService


def _truncate(text: str, max_len: int = 120) -> str:
    content = (text or '').strip().replace('\n', ' ')
    if len(content) <= max_len:
        return content
    return f'{content[:max_len]}...'


def _print_section(title: str) -> None:
    print()
    print('=' * 72)
    print(title)
    print('=' * 72)


def _print_kv(key: str, value: Any) -> None:
    print(f'  {key}: {value}')


def _workflow_definition(workflow: AIWorkflow) -> Dict[str, Any]:
    if workflow.published_definition:
        return workflow.published_definition or {}
    return workflow.definition or {}


async def _inspect_dialog_flow_workflow(db, agent: Agent) -> List[str]:
    """检查对话流 Agent 关联工作流的 RAG 节点配置"""
    issues: List[str] = []
    if agent.mode != 'dialog_flow':
        return issues

    _print_section('1b. 对话流工作流 RAG 配置')
    if not agent.workflow_id:
        issues.append('对话流 Agent 未关联 workflow_id')
        print('  [X] 未关联工作流，请在 Agent 编辑器中选择工作流')
        return issues

    result = await db.execute(
        select(AIWorkflow).where(
            AIWorkflow.id == agent.workflow_id,
            AIWorkflow.is_deleted == False,  # noqa: E712
        )
    )
    workflow = result.scalar_one_or_none()
    if not workflow:
        issues.append(f'关联的工作流 {agent.workflow_id} 不存在或已删除')
        print(f'  [X] 工作流不存在: {agent.workflow_id}')
        return issues

    definition = _workflow_definition(workflow)
    nodes = definition.get('nodes') or []
    _print_kv('工作流', f'{workflow.name} ({workflow.code})')
    _print_kv('状态', workflow.status)
    _print_kv('使用定义', 'published_definition' if workflow.published_definition else 'definition (草稿)')

    retrieval_nodes = [node for node in nodes if node.get('type') == 'knowledge_retrieval']
    llm_nodes = [node for node in nodes if node.get('type') == 'llm']

    if not retrieval_nodes:
        issues.append('工作流缺少 knowledge_retrieval 节点，对话流不会执行知识库检索')
        print('  [X] 未找到知识库检索节点')
    else:
        for node in retrieval_nodes:
            data = node.get('data') or {}
            label = data.get('label') or node.get('label') or node.get('id')
            kb_ids = data.get('knowledge_base_ids') or []
            print(f'  [OK] 知识库检索节点: {label} (id={node.get("id")})')
            _print_kv('    knowledge_base_ids', kb_ids)
            _print_kv('    context_variable', data.get('context_variable', 'knowledge_context'))
            if not kb_ids and not (agent.knowledge_base_ids or []):
                issues.append(f'检索节点 {label} 与 Agent 均未配置 knowledge_base_ids')

    if not llm_nodes:
        issues.append('工作流缺少 llm 节点，无法基于检索结果生成回答')
        print('  [X] 未找到 LLM 节点')
    else:
        for node in llm_nodes:
            data = node.get('data') or {}
            label = data.get('label') or node.get('label') or node.get('id')
            auto_inject = data.get('auto_inject_rag_instructions', True)
            rag_var = data.get('rag_context_variable', 'knowledge_context')
            strip_citations = data.get('strip_history_citations', True)
            system_prompt = data.get('system_prompt') or ''
            print(f'  [OK] LLM 节点: {label} (id={node.get("id")})')
            _print_kv('    auto_inject_rag_instructions', auto_inject)
            _print_kv('    rag_context_variable', rag_var)
            _print_kv('    strip_history_citations', strip_citations)
            if not auto_inject and f'{{{{{rag_var}}}}}' not in system_prompt:
                issues.append(
                    f'LLM 节点 {label} 未开启 auto_inject_rag_instructions，'
                    f'且 system_prompt 未包含 {{{{{rag_var}}}}}'
                )
            if auto_inject and retrieval_nodes and not strip_citations:
                print('  [!] 建议开启 strip_history_citations，避免历史角标干扰本轮引用')

    if retrieval_nodes and llm_nodes:
        print('  对话流 RAG 链路: 知识库检索 → LLM(auto_inject) → 平台 citations_used / [1] 展示')
    return issues


async def _find_agent(
    db,
    *,
    agent_id: Optional[str] = None,
    agent_code: Optional[str] = None,
    agent_name: Optional[str] = None,
) -> Optional[Agent]:
    if agent_id:
        result = await db.execute(
            select(Agent).where(Agent.id == agent_id, Agent.is_deleted == False)  # noqa: E712
        )
        return result.scalar_one_or_none()

    conditions = [Agent.is_deleted == False]  # noqa: E712
    if agent_code:
        conditions.append(Agent.code == agent_code)
    if agent_name:
        conditions.append(
            or_(
                Agent.name.ilike(f'%{agent_name}%'),
                Agent.code.ilike(f'%{agent_name}%'),
            )
        )
    result = await db.execute(select(Agent).where(*conditions).order_by(Agent.sys_update_datetime.desc()))
    agents = list(result.scalars().all())
    if not agents:
        return None
    if len(agents) > 1 and not agent_code:
        print(f'[!] 匹配到 {len(agents)} 个 Agent，默认使用最近更新的: {agents[0].name} ({agents[0].code})')
        for item in agents:
            print(f'    - {item.name} | code={item.code} | id={item.id} | status={item.status}')
    return agents[0]


async def _find_kb(
    db,
    *,
    kb_id: Optional[str] = None,
    kb_code: Optional[str] = None,
    kb_name: Optional[str] = None,
) -> Optional[KnowledgeBase]:
    if kb_id:
        result = await db.execute(
            select(KnowledgeBase).where(
                KnowledgeBase.id == kb_id,
                KnowledgeBase.is_deleted == False,  # noqa: E712
            )
        )
        return result.scalar_one_or_none()

    conditions = [KnowledgeBase.is_deleted == False]  # noqa: E712
    if kb_code:
        conditions.append(KnowledgeBase.code == kb_code)
    if kb_name:
        conditions.append(
            or_(
                KnowledgeBase.name.ilike(f'%{kb_name}%'),
                KnowledgeBase.code.ilike(f'%{kb_name}%'),
            )
        )
    result = await db.execute(
        select(KnowledgeBase).where(*conditions).order_by(KnowledgeBase.sys_update_datetime.desc())
    )
    kbs = list(result.scalars().all())
    if not kbs:
        return None
    if len(kbs) > 1 and not kb_code:
        print(f'[!] 匹配到 {len(kbs)} 个知识库，默认使用最近更新的: {kbs[0].name} ({kbs[0].code})')
        for item in kbs:
            print(f'    - {item.name} | code={item.code} | id={item.id}')
    return kbs[0]


async def _list_agents(db) -> None:
    result = await db.execute(
        select(Agent)
        .where(Agent.is_deleted == False)  # noqa: E712
        .order_by(Agent.sys_update_datetime.desc())
        .limit(50)
    )
    agents = list(result.scalars().all())
    _print_section('Agent 列表（最近 50 个）')
    for agent in agents:
        kb_ids = agent.knowledge_base_ids or []
        print(
            f'  - {agent.name} | code={agent.code} | mode={agent.mode} | '
            f'status={agent.status} | kb_count={len(kb_ids)} | id={agent.id}'
        )


async def _list_kbs(db) -> None:
    result = await db.execute(
        select(KnowledgeBase)
        .where(KnowledgeBase.is_deleted == False)  # noqa: E712
        .order_by(KnowledgeBase.sys_update_datetime.desc())
        .limit(50)
    )
    kbs = list(result.scalars().all())
    _print_section('知识库列表（最近 50 个）')
    for kb in kbs:
        print(f'  - {kb.name} | code={kb.code} | mode={kb.retrieval_mode} | id={kb.id}')


async def _kb_segment_stats(db, kb_id: str) -> Dict[str, Any]:
    total_result = await db.execute(
        select(func.count())
        .select_from(KnowledgeSegment)
        .where(
            KnowledgeSegment.knowledge_base_id == kb_id,
            KnowledgeSegment.is_deleted == False,  # noqa: E712
        )
    )
    enabled_result = await db.execute(
        select(func.count())
        .select_from(KnowledgeSegment)
        .where(
            KnowledgeSegment.knowledge_base_id == kb_id,
            KnowledgeSegment.is_deleted == False,  # noqa: E712
            KnowledgeSegment.enabled == True,  # noqa: E712
        )
    )
    completed_result = await db.execute(
        select(func.count())
        .select_from(KnowledgeSegment)
        .where(
            KnowledgeSegment.knowledge_base_id == kb_id,
            KnowledgeSegment.is_deleted == False,  # noqa: E712
            KnowledgeSegment.embedding_status == 'completed',
        )
    )
    doc_result = await db.execute(
        select(func.count())
        .select_from(KnowledgeDocument)
        .where(
            KnowledgeDocument.knowledge_base_id == kb_id,
            KnowledgeDocument.is_deleted == False,  # noqa: E712
        )
    )
    sample_result = await db.execute(
        select(KnowledgeSegment)
        .where(
            KnowledgeSegment.knowledge_base_id == kb_id,
            KnowledgeSegment.is_deleted == False,  # noqa: E712
        )
        .order_by(KnowledgeSegment.sys_create_datetime.desc())
        .limit(3)
    )
    samples = list(sample_result.scalars().all())
    return {
        'segment_total': total_result.scalar_one(),
        'segment_enabled': enabled_result.scalar_one(),
        'segment_embedded': completed_result.scalar_one(),
        'document_total': doc_result.scalar_one(),
        'samples': samples,
    }


def _resolve_retrieval_config(agent: Agent, kb: Optional[KnowledgeBase]) -> Dict[str, Any]:
    agent_cfg = agent.knowledge_config or {}
    return {
        'top_k': agent_cfg.get('top_k', getattr(kb, 'top_k', 5) if kb else 5),
        'score_threshold': agent_cfg.get(
            'score_threshold',
            getattr(kb, 'score_threshold', 0.5) if kb else 0.5,
        ),
        'retrieval_mode': agent_cfg.get(
            'retrieval_mode',
            getattr(kb, 'retrieval_mode', 'hybrid') if kb else 'hybrid',
        ),
        'rerank_enabled': agent_cfg.get('rerank_enabled', getattr(kb, 'rerank_enabled', False) if kb else False),
        'rerank_model_id': agent_cfg.get('rerank_model_id', getattr(kb, 'rerank_model_id', None) if kb else None),
        'annotation_reply_enabled': agent_cfg.get('annotation_reply_enabled', False),
        'annotation_threshold': agent_cfg.get('annotation_threshold', 0.9),
    }


def _diagnose_issues(
    agent: Agent,
    kb_map: Dict[str, KnowledgeBase],
    kb_stats: Dict[str, Dict[str, Any]],
    retrieval_results: Sequence[Any],
    config: Dict[str, Any],
    *,
    agent_retrieval_results: Sequence[Any],
    probe_results: Sequence[Any],
    knowledge_context: Optional[Dict[str, Any]],
) -> List[str]:
    issues: List[str] = []

    if agent.mode != 'autonomous':
        issues.append(f'Agent 模式为 {agent.mode}，自主规划 RAG 仅在 autonomous 模式生效')

    if agent.status != 'published':
        issues.append(f'Agent 状态为 {agent.status}，编辑器调试面板要求 published 才能对话')

    kb_ids = agent.knowledge_base_ids or []
    if not kb_ids:
        issues.append('Agent 未绑定任何知识库 (knowledge_base_ids 为空)，请先保存配置')

    for kb_id in kb_ids:
        if kb_id not in kb_map:
            issues.append(f'绑定的知识库 ID {kb_id} 在数据库中不存在或已删除')
            continue
        stats = kb_stats.get(kb_id, {})
        if stats.get('segment_total', 0) == 0:
            issues.append(f'知识库 {kb_map[kb_id].name} 没有任何分段，请先上传并索引文档')
        elif stats.get('segment_embedded', 0) == 0:
            issues.append(f'知识库 {kb_map[kb_id].name} 分段未完成向量化 (embedding_status!=completed)')
        if not kb_map[kb_id].embedding_model_id:
            issues.append(f'知识库 {kb_map[kb_id].name} 未配置 embedding 模型')

    agent_cfg = agent.knowledge_config or {}
    agent_threshold = agent_cfg.get('score_threshold', 0.5)
    retrieval_mode = agent_cfg.get('retrieval_mode', 'hybrid')
    rerank_enabled = agent_cfg.get('rerank_enabled')
    rerank_model_id = agent_cfg.get('rerank_model_id')
    if rerank_enabled is None and kb_map:
        primary_kb = next(iter(kb_map.values()))
        rerank_enabled = getattr(primary_kb, 'rerank_enabled', False)
        rerank_model_id = rerank_model_id or getattr(primary_kb, 'rerank_model_id', None)
    threshold_applies = should_filter_by_score_threshold(
        retrieval_mode or 'hybrid',
        rerank_enabled=bool(rerank_enabled),
        rerank_model_id=rerank_model_id,
    ) or bool(rerank_enabled and rerank_model_id)

    if kb_ids and not agent_retrieval_results and probe_results and threshold_applies:
        top_score = max(item.score for item in probe_results)
        issues.append(
            f'score_threshold 过高：Agent 实际阈值={agent_threshold}，'
            f'但当前问题最高相似度仅 {top_score:.4f}，全部被过滤；'
            f'建议将 Agent knowledge_config.score_threshold 降到 {max(0.3, top_score - 0.05):.2f} 左右'
        )
    elif kb_ids and not agent_retrieval_results and probe_results and not threshold_applies:
        issues.append(
            f'检索返回 0 条结果：当前为 {retrieval_mode or "hybrid"} 模式且阈值未参与过滤，'
            '请检查向量/全文索引、Top K 或查询是否匹配知识库内容'
        )
    elif kb_ids and not agent_retrieval_results and not probe_results:
        issues.append(
            '检索返回 0 条结果：查询与知识库内容可能不匹配，或向量/全文索引异常；'
            f'当前 Agent 阈值={agent_threshold}'
        )
    elif kb_ids and agent_retrieval_results and not knowledge_context:
        issues.append('检索有结果但 Agent RAG 上下文为 None，请检查 agent_service._retrieve_knowledge_context 逻辑')

    if threshold_override := config.get('_threshold_override'):
        if retrieval_results and not agent_retrieval_results:
            issues.append(
                f'注意：使用 --threshold {threshold_override} 时有 {len(retrieval_results)} 条命中，'
                f'但 Agent 实际对话仍使用 knowledge_config 中的阈值 {agent_threshold}'
            )

    return issues


async def diagnose(
    *,
    agent_id: Optional[str] = None,
    agent_code: Optional[str] = None,
    agent_name: Optional[str] = None,
    kb_id: Optional[str] = None,
    kb_code: Optional[str] = None,
    kb_name: Optional[str] = None,
    query: str,
    threshold_override: Optional[float] = None,
) -> int:
    async with AsyncSessionLocal() as db:
        if not query.strip():
            print('[X] 请通过 --query 提供测试问题')
            return 1

        agent = await _find_agent(
            db,
            agent_id=agent_id,
            agent_code=agent_code,
            agent_name=agent_name,
        )
        if not agent:
            print('[X] 未找到匹配的 Agent，可用 --list-agents 查看')
            return 1

        _print_section('1. Agent 配置')
        _print_kv('ID', agent.id)
        _print_kv('名称', agent.name)
        _print_kv('编码', agent.code)
        _print_kv('模式', agent.mode)
        _print_kv('状态', agent.status)
        _print_kv('模型ID', agent.model_id)
        _print_kv('绑定知识库IDs', agent.knowledge_base_ids or [])
        _print_kv('knowledge_config', json.dumps(agent.knowledge_config or {}, ensure_ascii=False))

        workflow_issues: List[str] = []
        if agent.mode == 'dialog_flow':
            workflow_issues = await _inspect_dialog_flow_workflow(db, agent)

        kb_ids = list(agent.knowledge_base_ids or [])
        kb_map: Dict[str, KnowledgeBase] = {}
        if kb_id or kb_code or kb_name:
            explicit_kb = await _find_kb(db, kb_id=kb_id, kb_code=kb_code, kb_name=kb_name)
            if explicit_kb and explicit_kb.id not in kb_ids:
                print(f'[!] 指定知识库 {explicit_kb.name} 未出现在 Agent 绑定列表中')
            if explicit_kb:
                kb_map[explicit_kb.id] = explicit_kb
                if explicit_kb.id not in kb_ids:
                    kb_ids.append(explicit_kb.id)

        for bound_kb_id in agent.knowledge_base_ids or []:
            if bound_kb_id in kb_map:
                continue
            kb = await _find_kb(db, kb_id=bound_kb_id)
            if kb:
                kb_map[bound_kb_id] = kb

        _print_section('2. 知识库状态')
        if not kb_map:
            print('  (无可用知识库)')
        kb_stats: Dict[str, Dict[str, Any]] = {}
        for bound_kb_id, kb in kb_map.items():
            stats = await _kb_segment_stats(db, bound_kb_id)
            kb_stats[bound_kb_id] = stats
            print(f'  [{kb.name}] code={kb.code} id={kb.id}')
            _print_kv('    检索模式', kb.retrieval_mode)
            _print_kv('    top_k', kb.top_k)
            _print_kv('    score_threshold', kb.score_threshold)
            _print_kv('    embedding_model_id', kb.embedding_model_id)
            _print_kv('    文档数', stats['document_total'])
            _print_kv('    分段总数', stats['segment_total'])
            _print_kv('    启用分段', stats['segment_enabled'])
            _print_kv('    已向量化', stats['segment_embedded'])
            for index, sample in enumerate(stats['samples'], 1):
                print(f'    样例分段{index}: {_truncate(sample.content)}')

        primary_kb = next(iter(kb_map.values()), None)
        agent_config = _resolve_retrieval_config(agent, primary_kb)
        config = dict(agent_config)
        if threshold_override is not None:
            config['score_threshold'] = threshold_override
            config['_threshold_override'] = threshold_override

        _print_section('3. 检索参数')
        _print_kv('query', query)
        _print_kv('Agent 实际阈值 (对话使用)', agent_config['score_threshold'])
        if threshold_override is not None:
            _print_kv('本次测试覆盖阈值 (--threshold)', threshold_override)
        for key, value in config.items():
            if key.startswith('_'):
                continue
            _print_kv(key, value)

        service = RetrievalService(db)
        retrieval_results: List[Any] = []
        agent_retrieval_results: List[Any] = []
        probe_results: List[Any] = []
        retrieval_error = None

        _print_section('4. Agent 实际配置检索（与对话一致）')
        if kb_ids:
            try:
                agent_retrieval_results = await service.retrieve(
                    query=query,
                    knowledge_base_ids=kb_ids,
                    top_k=agent_config['top_k'],
                    score_threshold=agent_config['score_threshold'],
                    retrieval_mode=agent_config['retrieval_mode'],
                    rerank_enabled=agent_config['rerank_enabled'],
                    rerank_model_id=agent_config['rerank_model_id'],
                )
                print(f'  检索命中: {len(agent_retrieval_results)} 条 (threshold={agent_config["score_threshold"]})')
                for index, item in enumerate(agent_retrieval_results, 1):
                    print(
                        f'  [{index}] score={item.score:.4f} doc={item.document_name} '
                        f'segment={item.segment_id} source={item.match_source}'
                    )
                    print(f'       preview: {_truncate(RetrievalService.get_context_content(item), 160)}')

                if not agent_retrieval_results:
                    probe_results = await service.retrieve(
                        query=query,
                        knowledge_base_ids=kb_ids,
                        top_k=agent_config['top_k'],
                        score_threshold=0.0,
                        retrieval_mode=agent_config['retrieval_mode'],
                        rerank_enabled=False,
                        rerank_model_id=None,
                    )
                    if probe_results:
                        print('  阈值探测 (threshold=0，仅看原始分数):')
                        for index, item in enumerate(probe_results[:5], 1):
                            print(
                                f'    [{index}] score={item.score:.4f} doc={item.document_name} '
                                f'{"< 被过滤" if item.score < agent_config["score_threshold"] else ""}'
                            )
            except Exception as exc:
                retrieval_error = str(exc)
                print(f'  [X] 检索异常: {exc}')
        else:
            print('  跳过：Agent 未绑定知识库')

        if threshold_override is not None and threshold_override != agent_config['score_threshold']:
            _print_section('4b. 覆盖阈值检索 (--threshold)')
            try:
                retrieval_results = await service.retrieve(
                    query=query,
                    knowledge_base_ids=kb_ids,
                    top_k=config['top_k'],
                    score_threshold=config['score_threshold'],
                    retrieval_mode=config['retrieval_mode'],
                    rerank_enabled=config['rerank_enabled'],
                    rerank_model_id=config['rerank_model_id'],
                )
                print(f'  检索命中: {len(retrieval_results)} 条 (threshold={threshold_override})')
                for index, item in enumerate(retrieval_results, 1):
                    print(
                        f'  [{index}] score={item.score:.4f} doc={item.document_name} '
                        f'segment={item.segment_id} source={item.match_source}'
                    )
                    print(f'       preview: {_truncate(RetrievalService.get_context_content(item), 160)}')
            except Exception as exc:
                retrieval_error = str(exc)
                print(f'  [X] 检索异常: {exc}')
        else:
            retrieval_results = agent_retrieval_results

        _print_section('5. 模拟 AgentService._retrieve_knowledge_context')
        knowledge_context = None
        context_error = None
        if kb_ids:
            try:
                agent_service = AgentService(db)
                knowledge_context = await agent_service._retrieve_knowledge_context(
                    agent,
                    query,
                )
                if knowledge_context:
                    step = knowledge_context['reasoning_step']
                    print('  RAG 上下文: 会注入 LLM')
                    _print_kv('  summary', knowledge_context.get('summary'))
                    _print_kv('  result_count', knowledge_context.get('result_count'))
                    print('  reasoning_step.results:')
                    for result in step.get('results') or []:
                        print(
                            f'    - [{result.get("index")}] {result.get("document_name")} '
                            f'score={result.get("score")} preview={_truncate(result.get("content_preview", ""), 80)}'
                        )
                    print('  prompt 片段:')
                    print('  ' + _truncate(knowledge_context.get('context', ''), 300))
                else:
                    print('  RAG 上下文: None（不会注入参考资料，前端也不会显示来源卡片）')
            except Exception as exc:
                context_error = str(exc)
                print(f'  [X] Agent RAG 模拟异常: {exc}')

        if agent_retrieval_results:
            step = build_retrieval_reasoning_step(query, agent_retrieval_results)
            print('  可持久化 reasoning_step:')
            print(f'    type={step.get("type")} results={len(step.get("results") or [])}')

        _print_section('6. 标注直接回复检查（可选路径）')
        if config['annotation_reply_enabled']:
            try:
                annotation = await AgentService(db)._check_annotation_direct_reply(agent, query)
                if annotation:
                    print('  [!] 此问题会走标注直接回复，跳过常规 RAG + LLM')
                    _print_kv('  score', annotation.get('score'))
                    _print_kv('  answer_preview', _truncate(annotation.get('answer', ''), 160))
                else:
                    print('  未命中标注直接回复')
            except Exception as exc:
                print(f'  [X] 标注检查异常: {exc}')
        else:
            print('  标注直接回复未启用')

        issues = _diagnose_issues(
            agent,
            kb_map,
            kb_stats,
            retrieval_results,
            config,
            agent_retrieval_results=agent_retrieval_results,
            probe_results=probe_results,
            knowledge_context=knowledge_context,
        )
        if retrieval_error:
            issues.append(f'检索服务异常: {retrieval_error}')
        if context_error:
            issues.append(f'Agent RAG 模拟异常: {context_error}')
        issues.extend(workflow_issues)

        _print_section('7. 诊断结论')
        if issues:
            print('  发现以下可能原因:')
            for index, issue in enumerate(issues, 1):
                print(f'    {index}. {issue}')
            print()
            print('  建议排查顺序:')
            print('    1. 确认 Agent 已保存并发布，且 knowledge_base_ids 包含目标知识库')
            print('    2. 确认知识库文档已索引完成（分段 embedding_status=completed）')
            print('    3. 在知识库「召回测试」用同一问题验证；若无结果则调低 score_threshold')
            print('    4. 检查 Qdrant / Elasticsearch 服务是否正常')
            print('    5. 查看后端日志关键字: RAG 开始 / RAG 检索结果 / RAG 跳过')
            return 2

        if knowledge_context:
            print('  [OK] RAG 链路正常，检索有结果且会注入 LLM。')
            print('  若前端仍无引用展示，请确认:')
            print('    - 对话流 Agent 请确认工作流含知识库检索 + LLM（开启 auto_inject_rag_instructions）')
            print('    - 对话时是否出现 knowledge_retrieval 推理步骤')
            print('    - LLM 回答是否包含 [1] 角标（底部来源仅展示实际引用）')
            return 0

        print('  [!] 配置看起来正常，但当前问题未检索到可引用内容。')
        return 2


def main() -> None:
    parser = argparse.ArgumentParser(description='诊断 Agent 知识库 RAG（自主规划 / 对话流）')
    parser.add_argument('--agent-id', help='Agent ID')
    parser.add_argument('--agent-code', help='Agent 编码（精确匹配）')
    parser.add_argument('--agent-name', help='Agent 名称关键词（模糊匹配）')
    parser.add_argument('--kb-id', help='知识库 ID')
    parser.add_argument('--kb-code', help='知识库编码（精确匹配）')
    parser.add_argument('--kb-name', help='知识库名称关键词（模糊匹配）')
    parser.add_argument('--query', '-q', default='', help='测试问题')
    parser.add_argument('--threshold', type=float, help='临时覆盖 score_threshold')
    parser.add_argument('--list-agents', action='store_true', help='列出 Agent')
    parser.add_argument('--list-kbs', action='store_true', help='列出知识库')
    args = parser.parse_args()

    async def _run() -> int:
        async with AsyncSessionLocal() as db:
            if args.list_agents:
                await _list_agents(db)
            if args.list_kbs:
                await _list_kbs(db)
            if args.list_agents or args.list_kbs:
                if not args.query and not args.agent_id and not args.agent_code and not args.agent_name:
                    return 0

        return await diagnose(
            agent_id=args.agent_id,
            agent_code=args.agent_code,
            agent_name=args.agent_name,
            kb_id=args.kb_id,
            kb_code=args.kb_code,
            kb_name=args.kb_name,
            query=args.query,
            threshold_override=args.threshold,
        )

    raise SystemExit(asyncio.run(_run()))


if __name__ == '__main__':
    main()
