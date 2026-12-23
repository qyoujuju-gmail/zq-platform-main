"""
RAG 上下文共享服务

统一自主规划 Agent 与工作流知识库检索节点的：
- 检索结果序列化
- 上下文文本拼装
- RAG 提示词注入
- 引用序号附着
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Iterable, List, Optional, Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.knowledge.services.rechat_service import (
    CONTENT_PREVIEW_MAX_LEN,
    _extract_result_content,
    _serialize_retrieval_result,
    _truncate_preview,
    build_retrieval_reasoning_step,
    extract_citation_indices,
)

logger = logging.getLogger(__name__)

RAG_INSTRUCTION_HEADER = (
    "\n\n"
    "# 参考资料\n"
    "以下是从知识库中检索到的与**用户当前问题**相关的参考资料。\n"
    "- 标记为[标准问答]的条目是预设的权威问答对，当用户问题与其匹配时，请直接使用标准答案回答，不要自行发挥。\n"
    "- 其他条目为文档参考内容，请基于这些资料回答用户的问题。\n"
    "- 如果参考资料中没有相关信息，请基于你自身的知识回答，并说明该回答未基于知识库。\n"
    "- 回答中引用参考资料时，必须在句末标注对应序号，格式为 [1]、[2]，不要使用 (参考[1]) 等其他格式。\n"
    "- 仅引用实际使用的资料序号，不要编造不存在的序号。\n"
    "- **本轮参考资料的序号独立编号**，仅对以上资料列表有效，与历史对话中的引用编号无关。\n"
    "- **仅针对用户当前问题**引用本轮资料；回顾或补充历史话题时不要添加引用角标。\n"
    "- 优先回答用户当前问题，不要主动重复上一轮已解答的内容。\n\n"
)


def serialize_retrieval_results(results: Iterable[Any]) -> List[Dict[str, Any]]:
    """将检索结果序列化为引用/持久化用的标准结构"""
    return [
        _serialize_retrieval_result(item, index)
        for index, item in enumerate(results, 1)
    ]


def build_context_text(results: Sequence[Any]) -> str:
    """拼装带编号的参考资料文本（与自主规划 Agent 一致）"""
    from ai_platform.knowledge.services.retrieval_service import RetrievalService

    if not results:
        return ''

    context_parts: List[str] = []
    for index, item in enumerate(results, 1):
        if isinstance(item, dict):
            score = item.get('score', 0)
            metadata = item.get('metadata') or {}
            match_source = item.get('match_source') or metadata.get('type')
            content = item.get('content') or item.get('segment_content') or ''
            document_name = item.get('document_name', '') or ''
            parent_content = item.get('parent_content')
            if parent_content and str(parent_content).strip():
                display_content = str(parent_content)
            elif content:
                display_content = str(content)
            else:
                display_content = _extract_result_content(item)
        else:
            score = getattr(item, 'score', 0)
            metadata = getattr(item, 'metadata', None) or {}
            match_source = getattr(item, 'match_source', None) or metadata.get('type')
            content = getattr(item, 'content', '')
            document_name = getattr(item, 'document_name', '') or ''
            display_content = RetrievalService.get_context_content(item)

        if match_source == 'annotation' or metadata.get('type') == 'annotation':
            question = metadata.get('question', '')
            context_parts.append(
                f'[{index}] [标准问答] (相似度: {score:.2f})\n'
                f'问题: {question}\n'
                f'标准答案: {content}'
            )
        else:
            context_parts.append(
                f'[{index}] (来源: {document_name}, 相似度: {score:.2f})\n{display_content}'
            )

    return '\n\n'.join(context_parts)


def inject_rag_into_prompt(system_prompt: str, context_text: str) -> str:
    """将 RAG 规范与参考资料注入 system prompt"""
    if not context_text or not context_text.strip():
        return system_prompt
    return (system_prompt or '') + RAG_INSTRUCTION_HEADER + context_text


def apply_rag_to_system_prompt(system_prompt: str, context_text: str) -> str:
    """
    将 RAG 规范应用到 system prompt。

    若上下文中已包含参考资料正文（如通过 {{knowledge_context}} 插入），
    仅追加引用规范，避免重复注入。
    """
    normalized_context = (context_text or '').strip()
    if not normalized_context:
        return system_prompt or ''

    prompt = system_prompt or ''
    if '# 参考资料' in prompt:
        return prompt
    if normalized_context in prompt:
        return prompt + RAG_INSTRUCTION_HEADER
    return inject_rag_into_prompt(prompt, normalized_context)


def build_knowledge_retrieval_output(
    query: str,
    results: Sequence[Any],
    *,
    context_text: Optional[str] = None,
) -> Dict[str, Any]:
    """标准知识库检索节点 output 结构"""
    serialized = serialize_retrieval_results(results)
    context = context_text if context_text is not None else build_context_text(results)
    return {
        'query': query,
        'results': serialized,
        'context': context,
        'total': len(serialized),
    }


def build_knowledge_context_bundle(query: str, results: Sequence[Any]) -> Dict[str, Any]:
    """构建自主规划 Agent 使用的知识上下文包"""
    context_text = build_context_text(results)
    reasoning_step = build_retrieval_reasoning_step(query, results)
    return {
        'context': context_text,
        'result_count': len(results),
        'summary': f'检索到 {len(results)} 条相关结果',
        'reasoning_step': reasoning_step,
    }


def attach_citations_to_steps(
    reasoning_steps: Optional[List[Dict[str, Any]]],
    final_answer: str,
) -> List[Dict[str, Any]]:
    """
    为 reasoning_steps 中的检索步骤写入 citations_used。

    多检索步骤时，引用序号对最后一个含 results 的检索步骤生效（与 LLM 上下文一致）。
    """
    steps = reasoning_steps or []
    if not steps or not final_answer:
        return steps

    retrieval_types = {'knowledge_retrieval', 'annotation_reply'}
    target_index = None
    for index in range(len(steps) - 1, -1, -1):
        step = steps[index]
        if step.get('type') not in retrieval_types:
            continue
        if step.get('results'):
            target_index = index
            break

    if target_index is None:
        return steps

    retrieval_step = steps[target_index]
    results = retrieval_step.get('results') or []
    max_index = len(results)
    citations_used = extract_citation_indices(final_answer, max_index)
    if not citations_used:
        return steps

    updated = [*steps]
    updated[target_index] = {
        **retrieval_step,
        'citations_used': citations_used,
    }
    return updated


async def log_retrieval(
    db: AsyncSession,
    *,
    query: str,
    knowledge_base_ids: List[str],
    results: Sequence[Any],
    retrieval_mode: Optional[str] = None,
    top_k: int = 5,
    score_threshold: float = 0.5,
    rerank_enabled: Optional[bool] = None,
    elapsed_time: int = 0,
    source: str = 'agent',
) -> None:
    """记录知识库检索日志"""
    try:
        from ai_platform.knowledge.models import KnowledgeRetrievalLog

        log = KnowledgeRetrievalLog(
            query=query,
            knowledge_base_ids=knowledge_base_ids,
            retrieval_mode=retrieval_mode or 'hybrid',
            top_k=top_k,
            score_threshold=score_threshold,
            result_count=len(results),
            results=[
                {
                    'segment_id': (
                        item.get('segment_id')
                        if isinstance(item, dict)
                        else getattr(item, 'segment_id', None)
                    ),
                    'score': (
                        item.get('score', 0)
                        if isinstance(item, dict)
                        else getattr(item, 'score', 0)
                    ),
                    'kb_id': (
                        item.get('knowledge_base_id')
                        if isinstance(item, dict)
                        else getattr(item, 'knowledge_base_id', None)
                    ),
                }
                for item in results
            ],
            rerank_applied='true' if rerank_enabled else 'false',
            elapsed_time=elapsed_time,
            source=source,
        )
        db.add(log)
        await db.flush()
    except Exception as exc:
        logger.warning('记录知识库检索日志失败: %s', exc)


def get_rag_preset_system_prompt_snippet() -> str:
    """供工作流 LLM 节点预设使用的 system prompt 片段（不含动态 context）"""
    return (
        '你是知识库问答助手。请基于参考资料准确回答用户问题。\n'
        '引用资料时在句末标注 [1]、[2] 等序号，仅标注实际使用的资料。\n'
        '参考资料见下方 knowledge_context 变量内容。'
    )
