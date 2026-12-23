"""
Re-chat 去重服务（对齐  re_chat）

同一问题重问时，排除当前会话历史中已召回的分段/逻辑段。
"""
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


def normalize_query_text(query: str) -> str:
    return (query or '').strip()


def normalize_workflow_user_input(user_input: str) -> str:
    """归一化工作流 user_input（去除 Agent 注入的附件/图片文本）"""
    text = normalize_query_text(user_input)
    for marker in ('\n[附件:', '\n[图片 OCR', '\n[图片:'):
        if marker in text:
            text = text.split(marker, 1)[0].strip()
    return text


def extract_ids_from_retrieval_results(
    results: Iterable[Any],
) -> Tuple[List[str], List[str]]:
    """从检索结果提取 segment_id / paragraph_id 列表"""
    segment_ids: Set[str] = set()
    paragraph_ids: Set[str] = set()
    for item in results:
        if isinstance(item, dict):
            segment_id = item.get('segment_id')
            paragraph_id = item.get('paragraph_id')
        else:
            segment_id = getattr(item, 'segment_id', None)
            paragraph_id = getattr(item, 'paragraph_id', None)
        if segment_id:
            segment_ids.add(str(segment_id))
        if paragraph_id:
            paragraph_ids.add(str(paragraph_id))
    return list(segment_ids), list(paragraph_ids)


def extract_ids_from_reasoning_steps(
    reasoning_steps: Optional[List[Dict[str, Any]]],
) -> Tuple[List[str], List[str]]:
    """从助手消息 reasoning_steps 中提取已召回分段"""
    segment_ids: Set[str] = set()
    paragraph_ids: Set[str] = set()
    for step in reasoning_steps or []:
        if step.get('type') != 'knowledge_retrieval':
            continue
        for result in step.get('results') or []:
            segment_id = result.get('segment_id')
            paragraph_id = result.get('paragraph_id')
            if segment_id:
                segment_ids.add(str(segment_id))
            if paragraph_id:
                paragraph_ids.add(str(paragraph_id))
    return list(segment_ids), list(paragraph_ids)


def _merge_ids_from_retrieval_items(
    items: Iterable[Any],
    exclude_segment_ids: Set[str],
    exclude_paragraph_ids: Set[str],
) -> None:
    for item in items or []:
        if isinstance(item, dict):
            segment_id = item.get('segment_id')
            paragraph_id = item.get('paragraph_id')
        else:
            segment_id = getattr(item, 'segment_id', None)
            paragraph_id = getattr(item, 'paragraph_id', None)
        if segment_id:
            exclude_segment_ids.add(str(segment_id))
        if paragraph_id:
            exclude_paragraph_ids.add(str(paragraph_id))


async def find_rechat_target_messages(
    db: AsyncSession,
    conversation_id: str,
    query: str,
):
    """
    查找 Re-chat 时应复用的用户消息与助手消息（避免重复写入用户消息）。
    """
    from ai_platform.models.agent import AgentMessage

    normalized_query = normalize_query_text(query)
    if not normalized_query:
        return None, None

    result = await db.execute(
        select(AgentMessage)
        .where(
            AgentMessage.conversation_id == conversation_id,
            AgentMessage.is_deleted == False,  # noqa: E712
        )
        .order_by(AgentMessage.sys_create_datetime.asc())
    )
    messages = list(result.scalars().all())

    last_user = None
    last_user_index = -1
    for index, message in enumerate(messages):
        if message.role == 'user' and normalize_query_text(message.content) == normalized_query:
            last_user = message
            last_user_index = index

    if not last_user or last_user_index < 0:
        return None, None

    target_assistant = None
    for followup in messages[last_user_index + 1:]:
        if followup.role == 'user':
            break
        if followup.role == 'assistant':
            target_assistant = followup

    return last_user, target_assistant


def trim_history_for_rechat(
    history: List[Dict[str, Any]],
    user_message: str,
    user_content: Any,
) -> List[Dict[str, Any]]:
    """
    Re-chat 时重建 LLM 对话历史：
    - 截断到正在重新生成的问题之前（不含之后的轮次）
    - 末尾仅保留当前问题一次
    """
    normalized_query = normalize_query_text(user_message)
    if not normalized_query:
        return [*history, {'role': 'user', 'content': user_content}]

    truncated: List[Dict[str, Any]] = []
    for msg in history:
        if msg.get('role') == 'user' and normalize_query_text(str(msg.get('content', ''))) == normalized_query:
            truncated.append({'role': 'user', 'content': user_content})
            return truncated
        truncated.append(msg)

    truncated.append({'role': 'user', 'content': user_content})
    return truncated


async def _collect_exclude_ids_from_workflow_runs(
    db: AsyncSession,
    conversation_id: str,
    normalized_query: str,
) -> Tuple[List[str], List[str]]:
    """从对话流工作流运行记录中收集已召回分段"""
    from ai_platform.models.workflow import AIWorkflowRun

    exclude_segment_ids: Set[str] = set()
    exclude_paragraph_ids: Set[str] = set()

    result = await db.execute(
        select(AIWorkflowRun)
        .where(
            AIWorkflowRun.conversation_id == conversation_id,
            AIWorkflowRun.is_deleted == False,  # noqa: E712
            AIWorkflowRun.status.in_(['completed', 'waiting']),
        )
        .order_by(AIWorkflowRun.sys_create_datetime.asc())
    )
    runs = list(result.scalars().all())

    for run in runs:
        run_query = normalize_workflow_user_input((run.inputs or {}).get('user_input', ''))
        if run_query != normalized_query:
            continue
        for log in run.execution_log or []:
            if log.get('node_type') != 'knowledge_retrieval':
                continue
            output = log.get('output') or {}
            _merge_ids_from_retrieval_items(
                output.get('results') or [],
                exclude_segment_ids,
                exclude_paragraph_ids,
            )

    return list(exclude_segment_ids), list(exclude_paragraph_ids)


async def collect_exclude_ids_from_conversation(
    db: AsyncSession,
    conversation_id: str,
    query: str,
) -> Tuple[List[str], List[str]]:
    """
    收集当前会话内、与 query 完全相同的历史用户问题所召回的分段/逻辑段 ID。
    """
    from ai_platform.models.agent import AgentMessage

    normalized_query = normalize_query_text(query)
    if not normalized_query:
        return [], []

    result = await db.execute(
        select(AgentMessage)
        .where(
            AgentMessage.conversation_id == conversation_id,
            AgentMessage.is_deleted == False,  # noqa: E712
        )
        .order_by(AgentMessage.sys_create_datetime.asc())
    )
    messages = list(result.scalars().all())

    exclude_segment_ids: Set[str] = set()
    exclude_paragraph_ids: Set[str] = set()

    for index, message in enumerate(messages):
        if message.role != 'user':
            continue
        if normalize_query_text(message.content) != normalized_query:
            continue

        for followup in messages[index + 1:]:
            if followup.role == 'user':
                break
            if followup.role != 'assistant':
                continue
            seg_ids, para_ids = extract_ids_from_reasoning_steps(followup.reasoning_steps)
            exclude_segment_ids.update(seg_ids)
            exclude_paragraph_ids.update(para_ids)

    workflow_segment_ids, workflow_paragraph_ids = await _collect_exclude_ids_from_workflow_runs(
        db,
        conversation_id,
        normalized_query,
    )
    exclude_segment_ids.update(workflow_segment_ids)
    exclude_paragraph_ids.update(workflow_paragraph_ids)

    return list(exclude_segment_ids), list(exclude_paragraph_ids)


def build_reasoning_steps_from_workflow_logs(
    execution_log: Optional[List[Dict[str, Any]]],
) -> List[Dict[str, Any]]:
    """从工作流 execution_log 提取 knowledge_retrieval reasoning steps"""
    steps: List[Dict[str, Any]] = []
    for log in execution_log or []:
        if log.get('node_type') != 'knowledge_retrieval':
            continue
        output = log.get('output') or {}
        query = output.get('query') or ''
        results = output.get('results') or []
        if not results:
            continue
        step = build_retrieval_reasoning_step(query, results)
        if log.get('node_id'):
            step['node_id'] = log.get('node_id')
        if log.get('node_label'):
            step['node_label'] = log.get('node_label')
        steps.append(step)
    return steps


def filter_retrieval_results(
    results: Sequence[Any],
    exclude_segment_ids: Optional[List[str]] = None,
    exclude_paragraph_ids: Optional[List[str]] = None,
) -> List[Any]:
    """过滤已排除的分段/逻辑段"""
    if not results:
        return []
    excluded_segments = {str(item) for item in (exclude_segment_ids or []) if item}
    excluded_paragraphs = {str(item) for item in (exclude_paragraph_ids or []) if item}
    if not excluded_segments and not excluded_paragraphs:
        return list(results)

    filtered = []
    for item in results:
        if isinstance(item, dict):
            segment_id = str(item.get('segment_id') or '')
            paragraph_id = str(item.get('paragraph_id') or '')
        else:
            segment_id = str(getattr(item, 'segment_id', '') or '')
            paragraph_id = str(getattr(item, 'paragraph_id', '') or '')

        if segment_id and segment_id in excluded_segments:
            continue
        if paragraph_id and paragraph_id in excluded_paragraphs:
            continue
        filtered.append(item)
    return filtered


CONTENT_PREVIEW_MAX_LEN = 200


def _truncate_preview(text: Optional[str], max_len: int = CONTENT_PREVIEW_MAX_LEN) -> str:
    content = (text or '').strip()
    if len(content) <= max_len:
        return content
    return f'{content[:max_len]}...'


def _extract_result_content(item: Any) -> str:
    if isinstance(item, dict):
        parent_content = item.get('parent_content')
        if parent_content and str(parent_content).strip():
            return str(parent_content)
        content = item.get('content')
        if content and str(content).strip():
            return str(content)
        preview = item.get('content_preview')
        if preview and str(preview).strip():
            return str(preview)
        return ''
    parent_content = getattr(item, 'parent_content', None)
    if parent_content and str(parent_content).strip():
        return str(parent_content)
    return str(getattr(item, 'content', '') or '')


def _build_content_preview(item: Any) -> str:
    if isinstance(item, dict):
        existing = item.get('content_preview')
        if existing and str(existing).strip():
            return _truncate_preview(str(existing))
    return _truncate_preview(_extract_result_content(item))


def _serialize_retrieval_result(item: Any, index: int) -> Dict[str, Any]:
    if isinstance(item, dict):
        metadata = item.get('metadata') or {}
        return {
            'index': index,
            'segment_id': item.get('segment_id'),
            'paragraph_id': item.get('paragraph_id'),
            'document_id': item.get('document_id'),
            'document_name': item.get('document_name', ''),
            'file_id': item.get('file_id'),
            'file_type': item.get('file_type'),
            'knowledge_base_id': item.get('knowledge_base_id'),
            'knowledge_base_name': item.get('knowledge_base_name', ''),
            'score': item.get('score', 0),
            'content_preview': _build_content_preview(item),
            'match_source': item.get('match_source') or metadata.get('type'),
        }
    metadata = getattr(item, 'metadata', None) or {}
    return {
        'index': index,
        'segment_id': getattr(item, 'segment_id', None),
        'paragraph_id': getattr(item, 'paragraph_id', None),
        'document_id': getattr(item, 'document_id', None),
        'document_name': getattr(item, 'document_name', ''),
        'file_id': getattr(item, 'file_id', None),
        'file_type': getattr(item, 'file_type', None),
        'knowledge_base_id': getattr(item, 'knowledge_base_id', None),
        'knowledge_base_name': getattr(item, 'knowledge_base_name', ''),
        'score': getattr(item, 'score', 0),
        'content_preview': _build_content_preview(item),
        'match_source': getattr(item, 'match_source', None) or metadata.get('type'),
    }


def build_retrieval_reasoning_step(query: str, results: Iterable[Any]) -> Dict[str, Any]:
    """构建可持久化的知识检索 reasoning step"""
    serialized_results = [
        _serialize_retrieval_result(item, index)
        for index, item in enumerate(results, 1)
    ]
    return {
        'type': 'knowledge_retrieval',
        'query': query,
        'content': f'检索到 {len(serialized_results)} 条相关结果',
        'results': serialized_results,
    }


def extract_citation_indices(content: str, max_index: int) -> List[int]:
    """从助手回复中提取引用序号 [N]"""
    import re

    if not content or max_index <= 0:
        return []

    normalized = re.sub(r'\(参考\s*\[(\d+)\]\)', r'[\1]', content)
    indices: List[int] = []
    seen = set()
    for match in re.finditer(r'(?<!\[)\[(\d+)\](?!\()', normalized):
        value = int(match.group(1))
        if 1 <= value <= max_index and value not in seen:
            seen.add(value)
            indices.append(value)
    return indices


def strip_citation_markers_from_content(content: str) -> str:
    """移除历史助手消息中的引用角标，避免污染后续轮次的编号语义。"""
    import re

    if not content:
        return content

    text = re.sub(r'\(参考\s*\[(\d+)\]\)', r'', content)
    text = re.sub(r'(?<!\[)\[(\d+)\](?!\()', '', text)
    text = re.sub(r'[ \t]{2,}', ' ', text)
    text = re.sub(r' *\n *', '\n', text)
    return text.strip()

