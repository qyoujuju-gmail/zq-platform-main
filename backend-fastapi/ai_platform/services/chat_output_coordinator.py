"""
对话流用户可见输出协调器

参考 Dify Answer / Coze Message 的「单一 UI 通道」原则：
- 每轮对话仅一个主回答通道（llm / end / none）
- message 节点可发中间提示
- complete 在 chat 模式下不重复展示正文
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

CHAT_TRIGGER_TYPES = frozenset({'agent', 'editor_draft', 'editor_published'})

VAR_PATTERN = re.compile(r'\{\{\s*([^}]+?)\s*\}\}')

ChatOutputMode = str  # auto | emit | result_only | never
MessageRole = str  # intermediate | final


def is_chat_trigger(trigger_type: Optional[str]) -> bool:
    return (trigger_type or '') in CHAT_TRIGGER_TYPES


def parse_template_vars(template: str) -> List[str]:
    if not template or not isinstance(template, str):
        return []
    return [m.group(1).strip() for m in VAR_PATTERN.finditer(template)]


def template_references_variable(template: str, node_id: str, var_name: str) -> bool:
    var_name = (var_name or '').strip()
    if not var_name:
        return False
    for ref in parse_template_vars(template):
        if ref == var_name:
            return True
        if ref == f'{node_id}.{var_name}':
            return True
        if ref.endswith(f'.{var_name}'):
            return True
    return False


def get_llm_stream_to_chat(node_data: Dict[str, Any]) -> bool:
    if 'stream_to_chat' in node_data:
        return bool(node_data.get('stream_to_chat'))
    return bool(node_data.get('use_streaming', False))


def get_end_chat_output_mode(node_data: Dict[str, Any]) -> ChatOutputMode:
    mode = (node_data.get('chat_output_mode') or 'auto').strip()
    if mode in ('auto', 'emit', 'result_only', 'never'):
        return mode
    return 'auto'


def get_message_role(node_data: Dict[str, Any]) -> MessageRole:
    role = (node_data.get('message_role') or 'intermediate').strip()
    return role if role in ('intermediate', 'final') else 'intermediate'


def _build_adjacency(edges: List[Dict[str, Any]]) -> Dict[str, List[str]]:
    adj: Dict[str, List[str]] = {}
    for edge in edges:
        source = edge.get('source', '')
        target = edge.get('target', '')
        if not source or not target:
            continue
        adj.setdefault(source, []).append(target)
    return adj


def _collect_reachable_nodes(start_id: str, adj: Dict[str, List[str]]) -> Set[str]:
    visited: Set[str] = set()
    queue = [start_id]
    while queue:
        node_id = queue.pop(0)
        if node_id in visited:
            continue
        visited.add(node_id)
        for nxt in adj.get(node_id, []):
            if nxt not in visited:
                queue.append(nxt)
    return visited


def _find_start_node_id(node_map: Dict[str, Dict[str, Any]]) -> Optional[str]:
    for node in node_map.values():
        if node.get('type') == 'start':
            return node['id']
    return None


def _find_primary_llm_and_end(
    node_map: Dict[str, Dict[str, Any]],
    adj: Dict[str, List[str]],
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    """从 start 沿图遍历，选取可达路径上的主 LLM 与 End 节点"""
    start_id = _find_start_node_id(node_map)
    if not start_id:
        return None, None

    visited: Set[str] = set()
    queue = [start_id]
    reachable_llms: List[Dict[str, Any]] = []
    reachable_ends: List[Dict[str, Any]] = []

    while queue:
        node_id = queue.pop(0)
        if node_id in visited:
            continue
        visited.add(node_id)
        node = node_map.get(node_id) or {}
        node_type = node.get('type')
        if node_type == 'llm':
            reachable_llms.append(node)
        elif node_type == 'end':
            reachable_ends.append(node)
        for nxt in adj.get(node_id, []):
            if nxt not in visited:
                queue.append(nxt)

    end_node = reachable_ends[-1] if reachable_ends else None
    llm_node: Optional[Dict[str, Any]] = None
    if end_node and reachable_llms:
        end_id = end_node['id']
        for llm in reversed(reachable_llms):
            reachable_from_llm = _collect_reachable_nodes(llm['id'], adj)
            if end_id in reachable_from_llm:
                llm_node = llm
                break
    if not llm_node and reachable_llms:
        llm_node = reachable_llms[-1]
    return llm_node, end_node


def _collect_reachable_end_nodes(
    start_id: str,
    adj: Dict[str, List[str]],
    node_map: Dict[str, Dict[str, Any]],
) -> List[str]:
    visited: Set[str] = set()
    queue = [start_id]
    end_nodes: List[str] = []
    while queue:
        node_id = queue.pop(0)
        if node_id in visited:
            continue
        visited.add(node_id)
        node = node_map.get(node_id) or {}
        if node.get('type') == 'end':
            end_nodes.append(node_id)
            continue
        for nxt in adj.get(node_id, []):
            if nxt not in visited:
                queue.append(nxt)
    return end_nodes


@dataclass
class _PrimaryChannelPlan:
    channel: str  # llm | end | none
    llm_node_id: Optional[str] = None
    end_node_id: Optional[str] = None


@dataclass
class ChatOutputSession:
    enabled: bool
    trigger_type: str
    primary_source: Optional[str] = None
    streamed_content: str = ''
    primary_channel: str = 'none'
    intermediate_messages: List[str] = field(default_factory=list)


class ChatOutputCoordinator:
    """协调 Agent 对话流中的用户可见输出通道"""

    def __init__(
        self,
        trigger_type: Optional[str],
        nodes: List[Dict[str, Any]],
        edges: List[Dict[str, Any]],
    ):
        self.trigger_type = trigger_type or 'api'
        self.enabled = is_chat_trigger(self.trigger_type)
        self.node_map = {node['id']: node for node in nodes}
        self.adj = _build_adjacency(edges)
        self.session = ChatOutputSession(
            enabled=self.enabled,
            trigger_type=self.trigger_type,
        )
        self._primary_plan = self._analyze_primary_channel()

    def _analyze_primary_channel(self) -> _PrimaryChannelPlan:
        llm_node, end_node = _find_primary_llm_and_end(self.node_map, self.adj)
        if not llm_node and not end_node:
            return _PrimaryChannelPlan(channel='none')
        if llm_node and not end_node:
            llm_data = llm_node.get('data') or {}
            if get_llm_stream_to_chat(llm_data):
                return _PrimaryChannelPlan(
                    channel='llm',
                    llm_node_id=llm_node['id'],
                )
            return _PrimaryChannelPlan(channel='none')
        if end_node and not llm_node:
            end_data = end_node.get('data') or {}
            if (end_data.get('output') or '').strip():
                return _PrimaryChannelPlan(
                    channel='end',
                    end_node_id=end_node['id'],
                )
            return _PrimaryChannelPlan(channel='none')

        llm_id = llm_node['id']
        end_id = end_node['id']
        llm_data = llm_node.get('data') or {}
        end_data = end_node.get('data') or {}
        llm_wants = get_llm_stream_to_chat(llm_data)
        end_mode = get_end_chat_output_mode(end_data)
        end_template = (end_data.get('output') or '').strip()
        output_var = (llm_data.get('output_variable') or 'llm_response').strip()
        refs_same = template_references_variable(end_template, llm_id, output_var)

        reachable_ends = _collect_reachable_end_nodes(llm_id, self.adj, self.node_map)
        if end_id not in reachable_ends and reachable_ends:
            end_node = self.node_map.get(reachable_ends[0]) or end_node
            end_id = end_node['id']
            end_data = end_node.get('data') or {}
            end_mode = get_end_chat_output_mode(end_data)
            end_template = (end_data.get('output') or '').strip()
            refs_same = template_references_variable(end_template, llm_id, output_var)

        if end_mode == 'never':
            channel = 'llm' if llm_wants else 'none'
        elif end_mode == 'result_only':
            channel = 'llm' if llm_wants else 'none'
        elif end_mode == 'emit':
            channel = 'end' if end_template else ('llm' if llm_wants else 'none')
        else:
            # auto
            if llm_wants and end_template and refs_same:
                channel = 'llm'
            elif not llm_wants and end_template:
                channel = 'end'
            elif llm_wants:
                channel = 'llm'
            elif end_template:
                channel = 'end'
            else:
                channel = 'none'

        self.session.primary_channel = channel
        return _PrimaryChannelPlan(
            channel=channel,
            llm_node_id=llm_id if channel == 'llm' else None,
            end_node_id=end_id if channel == 'end' else None,
        )

    def should_emit_llm_chunk_to_chat(
        self,
        node_id: str,
        node_data: Dict[str, Any],
    ) -> bool:
        if not get_llm_stream_to_chat(node_data):
            return False
        if not self.enabled:
            return True
        if self._primary_plan.channel == 'llm':
            return self._primary_plan.llm_node_id == node_id
        if self._primary_plan.channel == 'end':
            return False
        return get_llm_stream_to_chat(node_data)

    def should_emit_end_answer(
        self,
        node_id: str,
        node_data: Dict[str, Any],
        output_text: Optional[str],
    ) -> bool:
        if not output_text or not str(output_text).strip():
            return False
        if not self.enabled:
            return False
        mode = get_end_chat_output_mode(node_data)
        if mode == 'never':
            return False
        if mode == 'result_only':
            return False
        if mode == 'emit':
            return True
        # auto
        if self._primary_plan.channel == 'end':
            return self._primary_plan.end_node_id == node_id
        if self._primary_plan.channel == 'llm':
            return False
        return bool(str(output_text).strip())

    def should_emit_message_answer(
        self,
        node_data: Dict[str, Any],
        content: str,
    ) -> Tuple[bool, bool]:
        """返回 (emit, is_intermediate)"""
        if not content or not str(content).strip():
            return False, True
        role = get_message_role(node_data)
        if role == 'intermediate':
            return True, True
        if not self.enabled:
            return True, False
        if self.session.primary_source and self.session.streamed_content:
            if str(content).strip() == self.session.streamed_content.strip():
                return False, False
        return True, False

    def record_llm_chunk(self, node_id: str, accumulated: str) -> None:
        if accumulated:
            self.session.streamed_content = accumulated
            self.session.primary_source = f'llm:{node_id}'

    def record_answer(self, node_id: str, node_type: str, content: str) -> None:
        if content:
            self.session.streamed_content = content
            self.session.primary_source = f'{node_type}:{node_id}'

    def record_intermediate_message(self, content: str) -> None:
        self.session.intermediate_messages.append(content)

    def wrap_llm_chunk(
        self,
        node_id: str,
        node_data: Dict[str, Any],
        content: str,
        accumulated_content: str,
    ) -> List[Dict[str, Any]]:
        events: List[Dict[str, Any]] = []
        if not content and not accumulated_content:
            return events

        chunk_event = {
            'type': 'llm_chunk',
            'node_id': node_id,
            'content': content,
            'accumulated_content': accumulated_content,
        }
        events.append(chunk_event)

        if self.should_emit_llm_chunk_to_chat(node_id, node_data):
            self.record_llm_chunk(node_id, accumulated_content or content)
            events.append({
                'type': 'assistant_message',
                'node_id': node_id,
                'node_type': 'llm',
                'content': content,
                'accumulated_content': accumulated_content,
                'node_is_finish': False,
                'source': 'primary',
            })
        return events

    def wrap_answer(
        self,
        node_id: str,
        node_type: str,
        content: str,
        *,
        source: str = 'primary',
        node_is_finish: bool = True,
    ) -> List[Dict[str, Any]]:
        events: List[Dict[str, Any]] = []
        if not content:
            return events
        if self.enabled:
            if source != 'intermediate':
                self.record_answer(node_id, node_type, content)
            events.append({
                'type': 'assistant_message',
                'node_id': node_id,
                'node_type': node_type,
                'content': content,
                'accumulated_content': content,
                'node_is_finish': node_is_finish,
                'source': source,
            })
        else:
            events.append({
                'type': 'answer',
                'node_id': node_id,
                'content': content,
            })
        return events

    def wrap_message_event(
        self,
        node_id: str,
        node_data: Dict[str, Any],
        content: str,
    ) -> List[Dict[str, Any]]:
        emit, is_intermediate = self.should_emit_message_answer(node_data, content)
        if not emit:
            return []
        if is_intermediate:
            self.record_intermediate_message(content)
            return self.wrap_answer(
                node_id,
                'message',
                content,
                source='intermediate',
                node_is_finish=True,
            )
        return self.wrap_answer(node_id, 'message', content, source='primary')

    def wrap_end_outputs(
        self,
        node_id: str,
        node_data: Dict[str, Any],
        output_text: Optional[str],
        *,
        stream_output: bool = False,
    ) -> List[Dict[str, Any]]:
        if not self.should_emit_end_answer(node_id, node_data, output_text):
            return []
        text = str(output_text or '')
        if stream_output and len(text) > 1:
            events: List[Dict[str, Any]] = []
            accumulated = ''
            chunk_size = max(1, len(text) // 20)
            for i in range(0, len(text), chunk_size):
                piece = text[i:i + chunk_size]
                accumulated += piece
                is_last = i + chunk_size >= len(text)
                if self.enabled:
                    events.append({
                        'type': 'assistant_message',
                        'node_id': node_id,
                        'node_type': 'end',
                        'content': piece,
                        'accumulated_content': accumulated,
                        'node_is_finish': is_last,
                        'source': 'primary',
                    })
                else:
                    events.append({
                        'type': 'answer',
                        'node_id': node_id,
                        'content': piece,
                    })
            self.record_answer(node_id, 'end', text)
            return events
        return self.wrap_answer(node_id, 'end', text, source='primary')

    def build_complete_event(
        self,
        *,
        run_id: str,
        status: str,
        run_outputs: Dict[str, Any],
        elapsed_time: int,
        total_tokens: int,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            'type': 'complete',
            'run_id': run_id,
            'status': status,
            'outputs': run_outputs,
            'elapsed_time': elapsed_time,
            'total_tokens': total_tokens,
        }
        if self.enabled:
            payload['chat_mode'] = True
            payload['display_output'] = None
            streamed = self.session.streamed_content
            if not streamed:
                output_val = run_outputs.get('output')
                if isinstance(output_val, str) and output_val.strip():
                    streamed = output_val
            if streamed:
                payload['streamed_content'] = streamed
        else:
            payload['chat_mode'] = False
            if isinstance(run_outputs.get('output'), str):
                payload['display_output'] = run_outputs.get('output')
        return payload

    def detect_conflicts(self) -> List[str]:
        """静态冲突检测，供编辑器保存前警告"""
        warnings: List[str] = []
        for node in self.node_map.values():
            if node.get('type') != 'llm':
                continue
            llm_data = node.get('data') or {}
            if not get_llm_stream_to_chat(llm_data):
                continue
            llm_id = node['id']
            output_var = (llm_data.get('output_variable') or 'llm_response').strip()
            for end_id in _collect_reachable_end_nodes(llm_id, self.adj, self.node_map):
                end_node = self.node_map.get(end_id) or {}
                end_data = end_node.get('data') or {}
                mode = get_end_chat_output_mode(end_data)
                template = (end_data.get('output') or '').strip()
                if not template:
                    continue
                if mode == 'emit' and template_references_variable(template, llm_id, output_var):
                    warnings.append(
                        f'LLM 节点 {llm_id} 与结束节点 {end_id} 同时配置对话输出，'
                        f'运行时将按结束节点优先或自动去重'
                    )
                elif mode == 'auto' and template_references_variable(template, llm_id, output_var):
                    warnings.append(
                        f'LLM 节点 {llm_id} 与结束节点 {end_id} 在自动模式下可能重复输出，'
                        f'建议结束节点设为「仅保存结果」'
                    )
        return warnings
