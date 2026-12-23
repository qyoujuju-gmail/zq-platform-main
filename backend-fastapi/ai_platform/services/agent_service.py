"""
智能体服务
"""
import logging
import time
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.models import (
    Agent, AgentConversation, AgentMessage, LLMModel,
)
from .llm_service import LLMService

logger = logging.getLogger(__name__)


def _update_dialog_flow_content(final_content: str, event: Dict[str, Any]) -> str:
    """从工作流事件中提取对话正文（chat 模式优先 assistant_message / 流式累积）"""
    event_type = event.get('type')

    if event_type == 'assistant_message':
        if event.get('source') == 'primary':
            accumulated = event.get('accumulated_content') or event.get('content') or ''
            if accumulated:
                return accumulated
        return final_content

    if event_type == 'llm_chunk':
        accumulated = event.get('accumulated_content', '')
        if accumulated:
            return accumulated
        return final_content

    if event_type == 'answer':
        content = event.get('content', '')
        if content and not final_content:
            return content
        return final_content

    if event_type == 'node_complete':
        if event.get('node_type') == 'llm':
            outputs = event.get('outputs', {})
            output = outputs.get('output', '')
            if output and not final_content:
                return output
        return final_content

    if event_type == 'complete':
        if event.get('chat_mode'):
            if final_content:
                return final_content
            streamed = event.get('streamed_content')
            if streamed:
                return streamed
            outputs = event.get('outputs') or {}
            output = outputs.get('output')
            if isinstance(output, str) and output.strip():
                return output
        return final_content

    return final_content


class AgentService:
    """
    智能体服务
    
    管理智能体的对话和推理
    """
    
    def __init__(self, db: Optional[AsyncSession] = None):
        self._db = db
        self.llm_service = LLMService(db)
    
    async def chat(
        self,
        agent: Agent,
        conversation: AgentConversation,
        user_message: str,
        application_id: str = None,
        form_code: str = None,
        attachments: List[Dict] = None,
        re_chat: bool = False,
    ):
        """
        与智能体对话（流式）
        
        Args:
            agent: 智能体
            conversation: 对话
            user_message: 用户消息
            application_id: 子应用 ID（用于表单创建等场景）
            form_code: 表单编码（从表单列表调用时传入）
            attachments: 附件列表 [{id, type, name, url, mime_type, size}]
            re_chat: Re-chat 去重，同一问题重问时排除已召回分段
            
        Yields:
            事件流
        """
        if agent.mode == 'autonomous':
            async for event in self._chat_autonomous(
                agent, conversation, user_message, attachments, re_chat=re_chat,
            ):
                yield event
        elif agent.mode == 'dialog_flow':
            async for event in self._chat_dialog_flow(
                agent, conversation, user_message, application_id, form_code, attachments,
                re_chat=re_chat,
            ):
                yield event
        else:
            yield {'type': 'error', 'content': f'不支持的模式: {agent.mode}'}
    
    async def _chat_autonomous(
        self,
        agent: Agent,
        conversation: AgentConversation,
        user_message: str,
        attachments: List[Dict] = None,
        re_chat: bool = False,
    ):
        """
        自主规划模式对话
        
        优先使用原生 Function Calling，如果模型不支持则回退到 ReAct 模式
        
        Yields:
            流式事件
        """
        # 检查模型是否支持 Function Calling
        supports_function_call = await self._check_model_supports_function_call(agent.model_id)

        # 若绑定了工具但模型不支持 FC，直接给出明确错误
        from app.db_dialect import parse_json_value

        raw_ids = getattr(agent, 'mcp_server_ids', None)
        mcp_ids = parse_json_value(raw_ids, []) or []
        if not isinstance(mcp_ids, list):
            mcp_ids = []
        has_mcp = any(str(x).strip() for x in mcp_ids)
        tool_cfg = getattr(agent, 'tool_config', None) or {}
        if isinstance(tool_cfg, str):
            tool_cfg = parse_json_value(tool_cfg, {}) or {}
        has_platform_tools = bool(
            isinstance(tool_cfg, dict) and tool_cfg.get('enable_platform_tools')
        )
        if (has_mcp or has_platform_tools) and not supports_function_call:
            yield {
                'type': 'error',
                'content': '当前模型不支持 Function Calling，无法使用 MCP 工具。请更换支持工具调用的模型。',
            }
            return
        
        if supports_function_call:
            async for event in self._chat_autonomous_function_calling(
                agent, conversation, user_message, attachments, re_chat=re_chat,
            ):
                yield event
        else:
            async for event in self._chat_autonomous_react(
                agent, conversation, user_message, attachments, re_chat=re_chat,
            ):
                yield event
    
    async def _check_model_supports_function_call(self, model_id) -> bool:
        """检查模型是否支持 Function Calling"""
        if not self._db or not model_id:
            return False
        
        result = await self._db.execute(
            select(LLMModel).where(LLMModel.id == model_id, LLMModel.is_deleted == False)
        )
        model = result.scalar_one_or_none()
        return model.supports_function_call if model else False

    @staticmethod
    def _reset_reused_assistant_message(assistant_msg: AgentMessage) -> None:
        """Re-chat 复用助手消息时重置生成态字段（保留 reasoning_steps 供去重）"""
        assistant_msg.content = ''
        assistant_msg.status = 'pending'
        assistant_msg.error_message = ''
        assistant_msg.feedback = ''
        assistant_msg.feedback_content = ''
        assistant_msg.prompt_tokens = 0
        assistant_msg.completion_tokens = 0
        assistant_msg.total_tokens = 0
        assistant_msg.elapsed_time = 0
    
    async def _chat_autonomous_function_calling(
        self,
        agent: Agent,
        conversation: AgentConversation,
        user_message: str,
        attachments: List[Dict] = None,
        re_chat: bool = False,
    ):
        """
        自主规划模式对话（支持多模态附件）
        
        Yields:
            流式事件
        """
        from ai_platform.providers.base import LLMMessage
        
        start_time = time.time()
        
        if not self._db:
            yield {'type': 'error', 'content': '数据库会话未初始化'}
            return

        from ai_platform.knowledge.services.rechat_service import find_rechat_target_messages
        from sqlalchemy.orm.attributes import flag_modified

        rechat_user_msg = None
        rechat_assistant_msg = None
        if re_chat:
            rechat_user_msg, rechat_assistant_msg = await find_rechat_target_messages(
                self._db,
                str(conversation.id),
                user_message,
            )
            if not (rechat_user_msg and rechat_assistant_msg):
                logger.warning(
                    'Re-chat 未找到可复用的用户/助手消息，将创建新消息: conversation=%s',
                    conversation.id,
                )
        
        # 创建用户消息（包含附件）
        # 附件格式: [{file_id, type, name, mime_type, size}]
        stored_attachments = []
        if attachments:
            for att in attachments:
                stored_attachments.append({
                    'file_id': att.get('file_id'),
                    'type': att.get('type', 'file'),
                    'name': att.get('name', ''),
                    'mime_type': att.get('mime_type', ''),
                    'size': att.get('size', 0),
                })

        if re_chat and rechat_user_msg and rechat_assistant_msg:
            user_msg = rechat_user_msg
            assistant_msg = rechat_assistant_msg
            self._reset_reused_assistant_message(assistant_msg)
            await self._db.flush()
        else:
            user_msg = AgentMessage(
                conversation_id=conversation.id,
                role='user',
                content=user_message,
                attachments=stored_attachments,
                status='completed',
            )
            self._db.add(user_msg)
            await self._db.flush()

            # 创建助手消息（pending 状态）
            assistant_msg = AgentMessage(
                conversation_id=conversation.id,
                role='assistant',
                content='',
                status='pending',
            )
            self._db.add(assistant_msg)
            await self._db.flush()
        
        yield {
            'type': 'start',
            'conversation_id': str(conversation.id),
            'message_id': str(assistant_msg.id),
        }
        
        try:
            # 构建系统提示词
            system_prompt = self._build_system_prompt_simple(agent)
            
            # 标注直接回复检查（高相似度时跳过 LLM，直接返回标注答案）
            annotation_reply = await self._check_annotation_direct_reply(
                agent,
                user_message,
                conversation=conversation,
                re_chat=re_chat,
            )
            if annotation_reply:
                final_answer = annotation_reply['answer']
                elapsed_time = int((time.time() - start_time) * 1000)
                assistant_msg.content = final_answer
                assistant_msg.status = 'completed'
                assistant_msg.elapsed_time = elapsed_time

                annotation_reasoning_step = None
                if annotation_reply.get('segment_id'):
                    from ai_platform.knowledge.services.rechat_service import build_retrieval_reasoning_step
                    annotation_reasoning_step = build_retrieval_reasoning_step(
                        user_message,
                        [{
                            'segment_id': annotation_reply.get('segment_id'),
                            'paragraph_id': None,
                            'document_id': annotation_reply.get('document_id'),
                            'document_name': '[Q&A]',
                            'knowledge_base_id': annotation_reply.get('knowledge_base_id'),
                            'knowledge_base_name': annotation_reply.get('knowledge_base_name', ''),
                            'content': annotation_reply.get('answer', ''),
                            'score': annotation_reply.get('score', 0),
                            'match_source': 'annotation',
                            'metadata': {'type': 'annotation'},
                        }],
                    )
                    assistant_msg.reasoning_steps = assistant_msg.reasoning_steps or []
                    assistant_msg.reasoning_steps.append(annotation_reasoning_step)
                    flag_modified(assistant_msg, 'reasoning_steps')
                
                yield {
                    'type': 'annotation_reply',
                    'content': f"标注直接回复 (相似度: {annotation_reply['score']:.2f})",
                    'query': user_message,
                    'results': annotation_reasoning_step.get('results') if annotation_reasoning_step else [],
                    'result_count': len(annotation_reasoning_step.get('results', [])) if annotation_reasoning_step else 0,
                }
                yield {
                    'type': 'answer',
                    'content': final_answer,
                }
                
                if re_chat and rechat_assistant_msg:
                    conversation.message_count = conversation.message_count or 0
                    agent.message_count = agent.message_count or 0
                else:
                    conversation.message_count = (conversation.message_count or 0) + 2
                    agent.message_count = (agent.message_count or 0) + 2
                if conversation.message_count == 2 and (not conversation.title or conversation.title == "新建对话"):
                    self._generate_title(conversation, user_message)
                await self._db.commit()
                
                yield {
                    'type': 'complete',
                    'message_id': str(assistant_msg.id),
                    'conversation_id': str(conversation.id),
                    'tokens_used': 0,
                    'elapsed_time': elapsed_time,
                }
                return
            
            # 知识库检索增强（RAG）
            knowledge_context = await self._retrieve_knowledge_context(
                agent,
                user_message,
                conversation=conversation,
                re_chat=re_chat,
            )
            if knowledge_context:
                system_prompt = self._inject_knowledge_context(system_prompt, knowledge_context)
                assistant_msg.reasoning_steps = assistant_msg.reasoning_steps or []
                assistant_msg.reasoning_steps.append(knowledge_context['reasoning_step'])
                flag_modified(assistant_msg, 'reasoning_steps')
                reasoning_step = knowledge_context['reasoning_step']
                yield {
                    'type': 'knowledge_retrieval',
                    'content': knowledge_context['summary'],
                    'result_count': knowledge_context['result_count'],
                    'query': reasoning_step.get('query', user_message),
                    'results': reasoning_step.get('results', []),
                }
            
            # 获取对话历史
            history = await self._get_conversation_history(conversation, limit=10)
            
            # 构建当前用户消息内容（支持多模态）
            user_content = LLMMessage.create_multimodal_content(user_message, attachments)
            if re_chat and rechat_user_msg and rechat_assistant_msg:
                from ai_platform.knowledge.services.rechat_service import trim_history_for_rechat
                history = trim_history_for_rechat(history, user_message, user_content)
            else:
                history.append({'role': 'user', 'content': user_content})
            
            # 构建消息
            messages = [{'role': 'system', 'content': system_prompt}] + history
            
            # 组装 Agent 工具（外部 MCP + 可选平台工具）
            from ai_platform.services.agent_tool_service import AgentToolService
            from ai_platform.mcp.protocol import McpToolError
            import json as _json
            import asyncio
            import uuid as _uuid

            tool_service = AgentToolService(self._db)
            tool_specs = await tool_service.build_tool_specs(agent)
            llm_tools = AgentToolService.to_llm_tools(tool_specs) if tool_specs else None
            
            # 检查是否启用流式输出
            enable_streaming = getattr(agent, 'enable_streaming', True)
            max_iterations = max(1, int(agent.max_iterations or 10))
            
            total_tokens = 0
            final_answer = ''
            tool_call_records: List[Dict[str, Any]] = []
            reasoning_steps = list(assistant_msg.reasoning_steps or [])

            # 已配置工具但当前拉不到任何可用工具时，给出可观察提示
            from ai_platform.mcp.agent_tools import normalize_tool_config as _ntc
            from app.db_dialect import parse_json_value as _parse_json

            _raw_ids = getattr(agent, 'mcp_server_ids', None)
            _mcp_ids = _parse_json(_raw_ids, []) or []
            if not isinstance(_mcp_ids, list):
                _mcp_ids = []
            _has_mcp = any(str(x).strip() for x in _mcp_ids)
            _has_platform = bool(
                _ntc(getattr(agent, 'tool_config', None)).get('enable_platform_tools')
            )
            if (_has_mcp or _has_platform) and not tool_specs:
                tip = (
                    '已配置 MCP/平台工具，但当前无可用工具'
                    '（外部服务不可达、未启用或白名单为空）'
                )
                reasoning_steps.append({
                    'type': 'action',
                    'content': tip,
                    'status': 'completed',
                })
                yield {
                    'type': 'action',
                    'content': tip,
                    'tool': 'mcp',
                }

            if llm_tools:
                # 多轮 Tool Calling
                for _round in range(max_iterations):
                    accumulated_content = ''
                    pending_tool_calls = None
                    round_tokens = 0

                    stream_kwargs = dict(
                        model_id=str(agent.model_id),
                        messages=messages,
                        temperature=agent.temperature or 0.7,
                        max_tokens=agent.max_tokens or 2048,
                        tools=llm_tools,
                        tool_choice='auto',
                    )
                    if enable_streaming:
                        async for chunk in self.llm_service.chat_stream(**stream_kwargs):
                            if chunk.content:
                                accumulated_content += chunk.content
                                yield {
                                    'type': 'llm_chunk',
                                    'content': chunk.content,
                                    'accumulated_content': accumulated_content,
                                }
                                await asyncio.sleep(0)
                            if chunk.tool_calls:
                                pending_tool_calls = chunk.tool_calls
                            if chunk.total_tokens:
                                round_tokens = chunk.total_tokens
                    else:
                        response = await self.llm_service.chat_async(**stream_kwargs)
                        accumulated_content = response.content or ''
                        pending_tool_calls = getattr(response, 'tool_calls', None)
                        round_tokens = response.total_tokens or 0
                        if accumulated_content and not pending_tool_calls:
                            yield {
                                'type': 'answer',
                                'content': accumulated_content,
                            }

                    if round_tokens:
                        total_tokens += round_tokens

                    if pending_tool_calls:
                        # 规范化 tool_calls，保证 id / name / arguments 完整后再写入消息
                        normalized_calls: List[Dict[str, Any]] = []
                        for tc in pending_tool_calls:
                            tc_name = getattr(tc, 'name', None) or (
                                tc.get('name') if isinstance(tc, dict) else ''
                            )
                            tc_id = getattr(tc, 'id', None) or (
                                tc.get('id') if isinstance(tc, dict) else ''
                            )
                            tc_args = getattr(tc, 'arguments', None)
                            if isinstance(tc, dict):
                                fn = tc.get('function') if isinstance(tc.get('function'), dict) else {}
                                tc_name = tc_name or fn.get('name') or ''
                                if tc_args is None:
                                    tc_args = tc.get('arguments')
                                if tc_args is None:
                                    tc_args = fn.get('arguments')
                            if isinstance(tc_args, str):
                                try:
                                    tc_args = _json.loads(tc_args) if tc_args else {}
                                except Exception:  # noqa: BLE001
                                    tc_args = {'raw': tc_args}
                            if not isinstance(tc_args, dict):
                                tc_args = {}
                            if not tc_name:
                                continue
                            if not tc_id:
                                tc_id = f"call_{_uuid.uuid4().hex[:24]}"
                            normalized_calls.append({
                                'id': tc_id,
                                'name': tc_name,
                                'arguments': tc_args,
                            })

                        if not normalized_calls:
                            final_answer = accumulated_content
                            break

                        messages.append({
                            'role': 'assistant',
                            'content': accumulated_content or '',
                            'tool_calls': [
                                {
                                    'id': c['id'],
                                    'type': 'function',
                                    'function': {
                                        'name': c['name'],
                                        'arguments': _json.dumps(
                                            c['arguments'], ensure_ascii=False
                                        ),
                                    },
                                }
                                for c in normalized_calls
                            ],
                        })
                        for call in normalized_calls:
                            tc_name = call['name']
                            tc_id = call['id']
                            tc_args = call['arguments']

                            yield {
                                'type': 'tool_start',
                                'content': tc_name,
                                'tool': tc_name,
                                'arguments': tc_args,
                                'tool_call_id': tc_id,
                            }
                            try:
                                result = await tool_service.execute(
                                    tc_name, tc_args, agent
                                )
                            except McpToolError as exc:
                                result = {
                                    'ok': False,
                                    'error': exc.code,
                                    'message': exc.message,
                                }
                            except Exception as exc:  # noqa: BLE001
                                logger.exception('Agent tool execute failed: %s', tc_name)
                                result = {'ok': False, 'error': str(exc)}

                            step = {
                                'type': 'tool_call',
                                'content': tc_name,
                                'tool': tc_name,
                                'params': tc_args,
                                'arguments': tc_args,
                                'result': result,
                                'status': 'completed',
                            }
                            reasoning_steps.append(step)
                            tool_call_records.append({
                                'id': tc_id,
                                'name': tc_name,
                                'arguments': tc_args,
                                'result': result,
                            })
                            yield {
                                'type': 'tool_result',
                                'content': tc_name,
                                'tool': tc_name,
                                'tool_call_id': tc_id,
                                'result': result,
                            }
                            messages.append({
                                'role': 'tool',
                                'tool_call_id': tc_id,
                                'name': tc_name,
                                'content': _json.dumps(result, ensure_ascii=False, default=str),
                            })
                        continue

                    final_answer = accumulated_content
                    break
                else:
                    if not final_answer:
                        final_answer = '已达到工具调用轮次上限，请换种方式提问。'
                        yield {'type': 'answer', 'content': final_answer}
            elif enable_streaming:
                # 无工具：保持原有纯 LLM + RAG 流式
                accumulated_content = ''
                async for chunk in self.llm_service.chat_stream(
                    model_id=str(agent.model_id),
                    messages=messages,
                    temperature=agent.temperature or 0.7,
                    max_tokens=agent.max_tokens or 2048,
                ):
                    if chunk.content:
                        accumulated_content += chunk.content
                        yield {
                            'type': 'llm_chunk',
                            'content': chunk.content,
                            'accumulated_content': accumulated_content,
                        }
                    
                    if chunk.is_finished:
                        total_tokens = chunk.total_tokens
                        final_answer = accumulated_content
            else:
                response = await self.llm_service.chat_async(
                    model_id=str(agent.model_id),
                    messages=messages,
                    temperature=agent.temperature or 0.7,
                    max_tokens=agent.max_tokens or 2048,
                )
                
                total_tokens = response.total_tokens
                final_answer = response.content
                
                yield {
                    'type': 'answer',
                    'content': final_answer,
                }
            
            # 更新助手消息
            elapsed_time = int((time.time() - start_time) * 1000)
            assistant_msg.content = final_answer
            assistant_msg.status = 'completed'
            assistant_msg.total_tokens = total_tokens
            assistant_msg.elapsed_time = elapsed_time
            if reasoning_steps:
                assistant_msg.reasoning_steps = reasoning_steps
                flag_modified(assistant_msg, 'reasoning_steps')
            if tool_call_records:
                assistant_msg.tool_calls = tool_call_records
                flag_modified(assistant_msg, 'tool_calls')
            self._attach_citation_metadata(assistant_msg, final_answer)
            
            # 更新对话统计
            if re_chat and rechat_assistant_msg:
                conversation.message_count = conversation.message_count or 0
                conversation.total_tokens = (conversation.total_tokens or 0) + total_tokens
            else:
                conversation.message_count = (conversation.message_count or 0) + 2
                conversation.total_tokens = (conversation.total_tokens or 0) + total_tokens
            
            # 自动生成标题（第一次对话时，且标题为默认值）
            if conversation.message_count == 2 and (not conversation.title or conversation.title == "新建对话"):
                self._generate_title(conversation, user_message)
            
            # 更新智能体统计
            if re_chat and rechat_assistant_msg:
                agent.message_count = agent.message_count or 0
            else:
                agent.message_count = (agent.message_count or 0) + 2
            agent.total_tokens = (agent.total_tokens or 0) + total_tokens
            
            await self._db.commit()
            
            yield {
                'type': 'complete',
                'message_id': str(assistant_msg.id),
                'conversation_id': str(conversation.id),
                'tokens_used': total_tokens,
                'elapsed_time': elapsed_time,
                'reasoning_steps': assistant_msg.reasoning_steps,
            }
            
        except Exception as e:
            logger.exception(f'Agent chat error: {e}')
            assistant_msg.status = 'failed'
            assistant_msg.error_message = str(e)
            await self._db.commit()
            yield {
                'type': 'error',
                'content': str(e),
            }
    
    async def _chat_autonomous_react(
        self,
        agent: Agent,
        conversation: AgentConversation,
        user_message: str,
        attachments: List[Dict] = None,
        re_chat: bool = False,
    ):
        """
        ReAct 模式（简化版，不使用工具，直接复用 function calling 逻辑）
        
        Yields:
            流式事件
        """
        # 直接复用简化后的 function calling 逻辑
        async for event in self._chat_autonomous_function_calling(
            agent, conversation, user_message, attachments, re_chat=re_chat,
        ):
            yield event
    
    async def _chat_dialog_flow(
        self,
        agent: Agent,
        conversation: AgentConversation,
        user_message: str,
        application_id: str = None,
        form_code: str = None,
        attachments: List[Dict] = None,
        re_chat: bool = False,
    ):
        """
        对话流模式对话
        
        直接复用工作流服务的执行逻辑，透传工作流事件
        
        Args:
            agent: 智能体
            conversation: 对话
            user_message: 用户消息
            application_id: 子应用 ID（用于表单创建等场景）
            form_code: 表单编码（从表单列表调用时传入）
            attachments: 附件列表
            
        Yields:
            流式事件
        """
        start_time = time.time()
        
        if not self._db:
            yield {'type': 'error', 'content': '数据库会话未初始化'}
            return

        from ai_platform.knowledge.services.rechat_service import (
            build_reasoning_steps_from_workflow_logs,
            find_rechat_target_messages,
        )
        from ai_platform.models.workflow import AIWorkflowRun
        from sqlalchemy.orm.attributes import flag_modified

        rechat_user_msg = None
        rechat_assistant_msg = None
        if re_chat:
            rechat_user_msg, rechat_assistant_msg = await find_rechat_target_messages(
                self._db,
                str(conversation.id),
                user_message,
            )
            if not (rechat_user_msg and rechat_assistant_msg):
                logger.warning(
                    'Re-chat 未找到可复用的用户/助手消息，将创建新消息: conversation=%s',
                    conversation.id,
                )
        
        # 创建用户消息（包含附件）
        # 附件格式: [{file_id, type, name, mime_type, size}]
        stored_attachments = []
        if attachments:
            for att in attachments:
                stored_attachments.append({
                    'file_id': att.get('file_id'),
                    'type': att.get('type', 'file'),
                    'name': att.get('name', ''),
                    'mime_type': att.get('mime_type', ''),
                    'size': att.get('size', 0),
                })

        if re_chat and rechat_user_msg and rechat_assistant_msg:
            user_msg = rechat_user_msg
            assistant_msg = rechat_assistant_msg
            self._reset_reused_assistant_message(assistant_msg)
            await self._db.flush()
        else:
            user_msg = AgentMessage(
                conversation_id=conversation.id,
                role='user',
                content=user_message,
                attachments=stored_attachments,
                status='completed',
            )
            self._db.add(user_msg)
            await self._db.flush()
            
            # 创建助手消息
            assistant_msg = AgentMessage(
                conversation_id=conversation.id,
                role='assistant',
                content='',
                status='pending',
            )
            self._db.add(assistant_msg)
            await self._db.flush()
        
        yield {
            'type': 'start',
            'conversation_id': str(conversation.id),
            'message_id': str(assistant_msg.id),
        }
        
        try:
            from ai_platform.services.workflow_service import AIWorkflowService
            
            workflow_service = AIWorkflowService(self._db)
            
            # Re-chat 必须启动新工作流，不能恢复旧 run
            workflow_run_id = None
            if re_chat:
                if conversation.extra_data and conversation.extra_data.get('workflow_run_id'):
                    extra_data = dict(conversation.extra_data)
                    extra_data.pop('workflow_run_id', None)
                    conversation.extra_data = extra_data
                    flag_modified(conversation, 'extra_data')
            elif conversation.extra_data:
                workflow_run_id = conversation.extra_data.get('workflow_run_id')
            
            final_content = ''
            is_waiting = False
            total_tokens = 0
            current_run_id = workflow_run_id
            
            # 获取对话历史（如果启用了记忆功能）
            conversation_history = []
            if agent.enable_memory:
                conversation_history = await self._get_conversation_history(
                    conversation, 
                    limit=agent.memory_window or 10
                )
                if re_chat and rechat_user_msg and rechat_assistant_msg:
                    from ai_platform.knowledge.services.rechat_service import trim_history_for_rechat
                    conversation_history = trim_history_for_rechat(
                        conversation_history,
                        user_message,
                        user_message,
                    )
            
            if workflow_run_id and not re_chat:
                # 恢复工作流执行 - 使用异步方法
                # 将附件内容（文件解析内容或图片OCR）整合到 user_input 中
                enhanced_user_input = user_message
                if attachments:
                    attachment_texts = []
                    for att in attachments:
                        text_content = att.get('text_content', '')
                        if text_content:
                            file_name = att.get('name', 'unknown')
                            attachment_texts.append(f"\n[附件: {file_name}]\n{text_content}")
                    
                    if attachment_texts:
                        enhanced_user_input = user_message + '\n' + '\n'.join(attachment_texts)
                
                async for event in workflow_service.resume_workflow_stream_async(
                    run_id=workflow_run_id,
                    user_input=enhanced_user_input,
                    conversation_history=conversation_history,
                ):
                    event_type = event.get('type')
                    
                    final_content = _update_dialog_flow_content(final_content, event)
                    if event_type == 'waiting_input':
                        is_waiting = True
                    elif event_type == 'complete':
                        total_tokens = event.get('total_tokens', 0)
                    
                    yield event
            else:
                # 新对话，启动工作流 - 使用异步方法
                if not agent.workflow_id:
                    yield {'type': 'error', 'content': '智能体未配置工作流'}
                    return
                
                # 构建工作流输入变量
                # 将附件内容（文件解析内容或图片OCR）整合到 user_input 中
                enhanced_user_input = user_message
                if attachments:
                    attachment_texts = []
                    for att in attachments:
                        text_content = att.get('text_content', '')
                        if text_content:
                            file_name = att.get('name', 'unknown')
                            attachment_texts.append(f"\n[附件: {file_name}]\n{text_content}")
                    
                    if attachment_texts:
                        enhanced_user_input = user_message + '\n' + '\n'.join(attachment_texts)
                
                workflow_inputs = {'user_input': enhanced_user_input}
                if re_chat:
                    workflow_inputs['re_chat'] = True
                if application_id:
                    workflow_inputs['application_id'] = application_id
                if form_code:
                    workflow_inputs['form_code'] = form_code
                
                # 调试日志
                import logging
                logger = logging.getLogger(__name__)
                logger.info(f"[AgentService] form_code parameter: {form_code}")
                logger.info(f"[AgentService] workflow_inputs: {workflow_inputs}")
                
                async for event in workflow_service.run_workflow_stream_async(
                    workflow_id=str(agent.workflow_id),
                    inputs=workflow_inputs,
                    conversation_id=str(conversation.id),
                    conversation_history=conversation_history,
                    trigger_type='agent',
                ):
                    event_type = event.get('type')
                    
                    if event_type == 'start':
                        current_run_id = event.get('run_id')
                    final_content = _update_dialog_flow_content(final_content, event)
                    if event_type == 'waiting_input':
                        is_waiting = True
                        # 保存工作流运行 ID 到对话元数据
                        if current_run_id:
                            extra_data = dict(conversation.extra_data or {})
                            extra_data['workflow_run_id'] = current_run_id
                            conversation.extra_data = extra_data
                            flag_modified(conversation, 'extra_data')
                    elif event_type == 'complete':
                        total_tokens = event.get('total_tokens', 0)
                    
                    yield event
            
            # 更新助手消息
            elapsed_time = int((time.time() - start_time) * 1000)
            
            if final_content:
                assistant_msg.content = final_content
            
            assistant_msg.status = 'completed'
            assistant_msg.elapsed_time = elapsed_time
            assistant_msg.total_tokens = total_tokens

            if current_run_id:
                run_result = await self._db.execute(
                    select(AIWorkflowRun).where(AIWorkflowRun.id == current_run_id)
                )
                workflow_run = run_result.scalar_one_or_none()
                if workflow_run:
                    reasoning_steps = build_reasoning_steps_from_workflow_logs(
                        workflow_run.execution_log,
                    )
                    if reasoning_steps:
                        if re_chat and rechat_assistant_msg:
                            existing_steps = assistant_msg.reasoning_steps or []
                            assistant_msg.reasoning_steps = [*existing_steps, *reasoning_steps]
                        else:
                            assistant_msg.reasoning_steps = reasoning_steps
                        flag_modified(assistant_msg, 'reasoning_steps')

                    # 持久化 Word 生成附件，刷新历史后仍可预览/下载
                    word_attachments = self._extract_word_generate_attachments(
                        workflow_run.execution_log,
                    )
                    if word_attachments:
                        assistant_msg.attachments = word_attachments
                        flag_modified(assistant_msg, 'attachments')
                        if not (assistant_msg.content or '').strip():
                            assistant_msg.content = '已生成 Word 文档，点击附件可预览或下载。'

            if final_content:
                self._attach_citation_metadata(assistant_msg, final_content)
            
            # 更新对话统计
            if re_chat and rechat_assistant_msg:
                conversation.message_count = conversation.message_count or 0
                conversation.total_tokens = (conversation.total_tokens or 0) + total_tokens
            else:
                conversation.message_count = (conversation.message_count or 0) + 2
                conversation.total_tokens = (conversation.total_tokens or 0) + total_tokens
            
            # 自动生成标题（第一次对话时，且标题为默认值）
            if conversation.message_count == 2 and (not conversation.title or conversation.title == "新建对话"):
                self._generate_title(conversation, user_message)
            
            # 如果工作流完成（非等待状态），清除对话元数据
            if not is_waiting and conversation.extra_data and conversation.extra_data.get('workflow_run_id'):
                extra_data = dict(conversation.extra_data)
                extra_data.pop('workflow_run_id', None)
                conversation.extra_data = extra_data
                flag_modified(conversation, 'extra_data')
            
            await self._db.commit()
            
            complete_event: Dict[str, Any] = {
                'type': 'complete',
                'message_id': str(assistant_msg.id),
                'conversation_id': str(conversation.id),
                'elapsed_time': elapsed_time,
                'tokens_used': total_tokens,
                'reasoning_steps': assistant_msg.reasoning_steps,
                'chat_mode': True,
            }
            if assistant_msg.attachments:
                complete_event['attachments'] = assistant_msg.attachments
            yield complete_event
            
        except Exception as e:
            logger.exception(f'Dialog flow error: {e}')
            assistant_msg.status = 'failed'
            assistant_msg.error_message = str(e)
            await self._db.commit()
            yield {
                'type': 'error',
                'content': str(e),
            }
    
    @staticmethod
    def _extract_word_generate_attachments(
        execution_log: Optional[List[Dict[str, Any]]],
    ) -> List[Dict[str, Any]]:
        """从工作流执行日志提取 Word 生成节点产出的附件"""
        attachments: List[Dict[str, Any]] = []
        seen: set = set()
        for log in execution_log or []:
            if log.get('node_type') != 'word_generate':
                continue
            if log.get('status') in ('failed', 'error'):
                continue
            output = log.get('output') or {}
            if not isinstance(output, dict):
                continue
            file_id = str(output.get('file_id') or '').strip()
            if not file_id or file_id in seen:
                continue
            seen.add(file_id)
            attachments.append({
                'file_id': file_id,
                'type': 'file',
                'name': output.get('file_name') or 'document.docx',
                'mime_type': output.get('mime_type') or (
                    'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
                ),
                'size': output.get('file_size') or 0,
                'url': output.get('file_url') or '',
            })
        return attachments

    def _build_system_prompt_simple(self, agent: Agent) -> str:
        """构建简化的系统提示词"""
        # 基础提示词
        base_prompt = agent.system_prompt
        
        # 如果没有系统提示词，从人设生成
        if not base_prompt and agent.persona:
            base_prompt = self._generate_prompt_from_persona(agent.persona)
        
        if not base_prompt:
            base_prompt = "你是一个智能助手，可以帮助用户完成各种任务。回答要简洁明了，使用中文。"
        
        return base_prompt
    
    def _generate_prompt_from_persona(self, persona: Dict[str, Any]) -> str:
        """从人设配置生成提示词"""
        parts = []
        
        if persona.get('role'):
            parts.append(persona['role'])
        
        if persona.get('personality'):
            personalities = persona['personality']
            if isinstance(personalities, list):
                parts.append(f"你的性格特点是：{', '.join(personalities)}。")
        
        if persona.get('skills'):
            skills = persona['skills']
            if isinstance(skills, list):
                parts.append(f"你擅长：{', '.join(skills)}。")
        
        if persona.get('background'):
            parts.append(persona['background'])
        
        if persona.get('constraints'):
            constraints = persona['constraints']
            if isinstance(constraints, list):
                parts.append("注意事项：\n" + "\n".join(f"- {c}" for c in constraints))
        
        return "\n\n".join(parts)
    
    async def _get_conversation_history(
        self,
        conversation: AgentConversation,
        limit: int = 10,
    ) -> List[Dict[str, str]]:
        """获取对话历史"""
        if not self._db:
            return []
        
        result = await self._db.execute(
            select(AgentMessage).where(
                AgentMessage.conversation_id == conversation.id,
                AgentMessage.is_deleted == False,
                AgentMessage.role.in_(['user', 'assistant']),
                AgentMessage.status == 'completed'
            ).order_by(AgentMessage.sys_create_datetime.desc()).limit(limit)
        )
        messages = result.scalars().all()
        
        history = []
        for msg in reversed(list(messages)):
            content = msg.content or ''
            if msg.role == 'assistant':
                from ai_platform.knowledge.services.rechat_service import (
                    strip_citation_markers_from_content,
                )
                content = strip_citation_markers_from_content(content)
            history.append({
                'role': msg.role,
                'content': content,
            })
        
        return history
    
    def _generate_title(self, conversation, first_message: str):
        """自动生成对话标题"""
        # 简单截取前 20 个字符作为标题
        title = first_message[:20]
        if len(first_message) > 20:
            title += '...'
        conversation.title = title

    async def _check_annotation_direct_reply(
        self,
        agent: Agent,
        query: str,
        conversation: Optional[AgentConversation] = None,
        re_chat: bool = False,
    ) -> Optional[Dict[str, Any]]:
        """
        检查标注直接回复（Dify 风格）
        
        当启用标注回复且匹配到高相似度标注时，直接返回标注答案，跳过 LLM 调用。
        
        Returns:
            {'answer': str, 'score': float, 'question': str} 或 None
        """
        knowledge_base_ids = getattr(agent, 'knowledge_base_ids', None) or []
        if not knowledge_base_ids or not self._db:
            return None

        knowledge_config = getattr(agent, 'knowledge_config', None) or {}
        annotation_reply_enabled = knowledge_config.get('annotation_reply_enabled', False)
        if not annotation_reply_enabled:
            return None

        annotation_threshold = knowledge_config.get('annotation_threshold', 0.9)

        try:
            from ai_platform.knowledge.services.retrieval_service import RetrievalService
            from ai_platform.knowledge.models import KnowledgeBase
            from sqlalchemy import select

            # 获取第一个知识库的 embedding 配置
            kb_result = await self._db.execute(
                select(KnowledgeBase).where(
                    KnowledgeBase.id.in_(knowledge_base_ids),
                    KnowledgeBase.is_deleted == False,
                )
            )
            first_kb = kb_result.scalars().first()
            if not first_kb or not first_kb.embedding_model_id:
                return None

            service = RetrievalService(self._db)
            annotation_results = await service._match_annotations(
                query=query,
                knowledge_base_ids=knowledge_base_ids,
                embedding_model_id=first_kb.embedding_model_id,
                score_threshold=annotation_threshold,
                dimensions=first_kb.embedding_dimensions,
                max_results=1,
            )

            if re_chat and conversation:
                from ai_platform.knowledge.services.rechat_service import (
                    collect_exclude_ids_from_conversation,
                    filter_retrieval_results,
                )
                exclude_segment_ids, exclude_paragraph_ids = await collect_exclude_ids_from_conversation(
                    self._db,
                    str(conversation.id),
                    query,
                )
                annotation_results = filter_retrieval_results(
                    annotation_results,
                    exclude_segment_ids=exclude_segment_ids,
                    exclude_paragraph_ids=exclude_paragraph_ids,
                )

            if annotation_results:
                best = annotation_results[0]
                metadata = getattr(best, 'metadata', {}) or {}
                logger.info(
                    f'标注直接回复命中: score={best.score}, '
                    f'question={metadata.get("question", "")}, answer={best.content[:50]}'
                )

                # 记录检索日志
                try:
                    from ai_platform.knowledge.models import KnowledgeRetrievalLog
                    log = KnowledgeRetrievalLog(
                        query=query,
                        knowledge_base_ids=knowledge_base_ids,
                        retrieval_mode='annotation',
                        top_k=1,
                        score_threshold=annotation_threshold,
                        result_count=1,
                        results=[{'segment_id': best.segment_id, 'score': best.score, 'kb_id': best.knowledge_base_id}],
                        rerank_applied='false',
                        elapsed_time=0,
                        source='agent_annotation',
                    )
                    self._db.add(log)
                    await self._db.flush()
                except Exception as e:
                    logger.warning(f'记录标注回复日志失败: {e}')

                return {
                    'answer': best.content,
                    'score': best.score,
                    'question': metadata.get('question', ''),
                    'segment_id': best.segment_id,
                    'document_id': best.document_id,
                    'knowledge_base_id': best.knowledge_base_id,
                    'knowledge_base_name': getattr(best, 'knowledge_base_name', ''),
                }

        except Exception as e:
            logger.warning(f'标注直接回复检查失败: {e}')

        return None

    async def _retrieve_knowledge_context(
        self,
        agent: Agent,
        query: str,
        conversation: Optional[AgentConversation] = None,
        re_chat: bool = False,
    ) -> Optional[Dict[str, Any]]:
        """
        检索知识库上下文（RAG）
        
        Args:
            agent: 智能体（包含 knowledge_base_ids 和 knowledge_config）
            query: 用户查询文本
            conversation: 当前对话（Re-chat 去重时使用）
            re_chat: 是否排除同会话同问题已召回分段
            
        Returns:
            知识库上下文字典，无结果时返回 None
        """
        knowledge_base_ids = getattr(agent, 'knowledge_base_ids', None) or []
        if not knowledge_base_ids or not self._db:
            logger.info(f'RAG 跳过: knowledge_base_ids={knowledge_base_ids}, db={bool(self._db)}')
            return None

        knowledge_config = getattr(agent, 'knowledge_config', None) or {}
        logger.info(f'RAG 开始: kb_ids={knowledge_base_ids}, config={knowledge_config}, query={query[:100]}, re_chat={re_chat}')
        top_k = knowledge_config.get('top_k', 5)
        score_threshold = knowledge_config.get('score_threshold', 0.5)
        retrieval_mode = knowledge_config.get('retrieval_mode', None)
        rerank_enabled = knowledge_config.get('rerank_enabled', None)
        rerank_model_id = knowledge_config.get('rerank_model_id', None)

        exclude_segment_ids: List[str] = []
        exclude_paragraph_ids: List[str] = []
        if re_chat and conversation:
            from ai_platform.knowledge.services.rechat_service import collect_exclude_ids_from_conversation
            exclude_segment_ids, exclude_paragraph_ids = await collect_exclude_ids_from_conversation(
                self._db,
                str(conversation.id),
                query,
            )
            if not exclude_segment_ids and not exclude_paragraph_ids:
                logger.info('Re-chat 去重: 未找到可排除的历史召回')
            else:
                logger.info(
                    f'Re-chat 去重: exclude_segments={len(exclude_segment_ids)}, '
                    f'exclude_paragraphs={len(exclude_paragraph_ids)}'
                )

        try:
            from ai_platform.knowledge.services.retrieval_service import RetrievalService

            start_time = time.time()
            service = RetrievalService(self._db)
            results = await service.retrieve(
                query=query,
                knowledge_base_ids=knowledge_base_ids,
                top_k=top_k,
                score_threshold=score_threshold,
                retrieval_mode=retrieval_mode,
                rerank_enabled=rerank_enabled,
                rerank_model_id=rerank_model_id,
                exclude_segment_ids=exclude_segment_ids or None,
                exclude_paragraph_ids=exclude_paragraph_ids or None,
            )

            elapsed = int((time.time() - start_time) * 1000)

            logger.info(f'RAG 检索结果: {len(results)} 条')
            for r in results:
                logger.info(f'  - segment_id={r.segment_id}, score={r.score}, doc={getattr(r, "document_name", "")}, type={getattr(r, "metadata", {}).get("type", "segment")}')

            # 记录检索日志（与召回测试共用同一张日志表）
            try:
                from ai_platform.knowledge.services.rag_context_service import log_retrieval

                await log_retrieval(
                    self._db,
                    query=query,
                    knowledge_base_ids=knowledge_base_ids,
                    results=results,
                    retrieval_mode=retrieval_mode,
                    top_k=top_k,
                    score_threshold=score_threshold,
                    rerank_enabled=rerank_enabled,
                    elapsed_time=elapsed,
                    source='agent',
                )
            except Exception as e:
                logger.warning(f'记录 Agent 检索日志失败: {e}')

            if not results:
                return None

            from ai_platform.knowledge.services.rag_context_service import (
                build_knowledge_context_bundle,
            )

            return build_knowledge_context_bundle(query, results)

        except RuntimeError as e:
            logger.error(f'知识库检索失败: {e}')
            return None
        except Exception as e:
            logger.warning(f'知识库检索失败: {e}')
            return None

    @staticmethod
    def _inject_knowledge_context(
        system_prompt: str,
        knowledge_context: Dict[str, Any],
    ) -> str:
        """将知识库检索结果注入系统提示词"""
        from ai_platform.knowledge.services.rag_context_service import inject_rag_into_prompt

        context_text = knowledge_context.get('context', '')
        return inject_rag_into_prompt(system_prompt, context_text)

    @staticmethod
    def _attach_citation_metadata(assistant_msg, final_answer: str) -> None:
        """记录回复中实际引用的知识库序号"""
        from sqlalchemy.orm.attributes import flag_modified

        from ai_platform.knowledge.services.rag_context_service import attach_citations_to_steps

        updated_steps = attach_citations_to_steps(
            assistant_msg.reasoning_steps,
            final_answer,
        )
        if updated_steps is assistant_msg.reasoning_steps:
            return
        assistant_msg.reasoning_steps = updated_steps
        flag_modified(assistant_msg, 'reasoning_steps')
