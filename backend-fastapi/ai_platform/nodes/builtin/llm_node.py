"""
LLM 调用节点

支持普通文本输出和结构化输出（基于 Function Calling）
"""
import json
import logging
import time
from dataclasses import dataclass
from typing import Any, Dict, Generator, List, Union, AsyncGenerator

from ..base import BaseNode, NodeContext, NodeResult
from ..registry import NodeRegistry

logger = logging.getLogger(__name__)


@dataclass
class LLMStreamChunkEvent:
    """LLM 流式输出事件"""
    content: str = ''  # 增量内容
    is_finished: bool = False  # 是否完成
    accumulated_content: str = ''  # 累积内容
    tokens_used: int = 0  # Token 使用量（完成时才有）


@NodeRegistry.register
class LLMNode(BaseNode):
    """
    LLM 调用节点
    
    调用大语言模型进行对话或生成
    """
    
    node_type = 'llm'
    node_name = 'LLM'
    node_category = 'llm'
    node_icon = 'bot'
    node_description = '调用大语言模型进行对话或生成'
    
    inputs = [
        {
            'name': 'prompt',
            'type': 'string',
            'description': '提示词',
        },
        {
            'name': 'context',
            'type': 'string',
            'description': '上下文（可选）',
        },
    ]
    
    outputs = [
        {
            'name': 'response',
            'type': 'string',
            'description': 'LLM 响应',
        },
        {
            'name': 'tokens',
            'type': 'number',
            'description': '使用的 Token 数',
        },
    ]
    
    def _resolve_context_variable(self, context: NodeContext, variable_name: str) -> Any:
        name = (variable_name or '').strip()
        if not name:
            return None

        value = context.get_variable_raw(name)
        if value is not None:
            return value

        stripped = name
        if stripped.startswith('{{') and stripped.endswith('}}'):
            stripped = stripped[2:-2].strip()
            value = context.get_variable_raw(stripped)
            if value is not None:
                return value

        if '.' in stripped:
            short_name = stripped.split('.')[-1]
            return context.variables.get(short_name)

        return context.variables.get(stripped)

    def _apply_rag_system_prompt(self, context: NodeContext, system_prompt: str) -> str:
        if not self.config.get('auto_inject_rag_instructions', True):
            return system_prompt

        rag_var = (self.config.get('rag_context_variable') or '').strip() or 'knowledge_context'
        context_text = self._resolve_context_variable(context, rag_var)
        if not context_text or not str(context_text).strip():
            return system_prompt

        from ai_platform.knowledge.services.rag_context_service import apply_rag_to_system_prompt

        return apply_rag_to_system_prompt(system_prompt or '', str(context_text))

    def _get_conversation_history_messages(
        self,
        context: NodeContext,
    ) -> List[Dict[str, Any]]:
        history = list(context.conversation_history or [])
        if not self.config.get('strip_history_citations', True):
            return history

        from ai_platform.knowledge.services.rechat_service import (
            strip_citation_markers_from_content,
        )

        cleaned: List[Dict[str, Any]] = []
        for message in history:
            if message.get('role') == 'assistant':
                content = message.get('content')
                if isinstance(content, str):
                    cleaned.append({
                        **message,
                        'content': strip_citation_markers_from_content(content),
                    })
                else:
                    cleaned.append(message)
            else:
                cleaned.append(message)
        return cleaned

    def execute(self, context: NodeContext) -> NodeResult:
        """执行 LLM 调用（同步方法，通过运行异步方法实现）"""
        import asyncio
        
        # 在同步方法中运行异步代码
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # 如果已有事件循环在运行，创建新任务
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, self.execute_async(context))
                return future.result()
        else:
            return loop.run_until_complete(self.execute_async(context))
    
    async def execute_async(self, context: NodeContext) -> NodeResult:
        """异步执行 LLM 调用"""
        start_time = time.time()
        
        try:
            from ai_platform.services.llm_service import LLMService
            
            # 获取配置
            model_id = self.config.get('model_id', '')
            system_prompt = self.config.get('system_prompt', '')
            user_prompt = self.config.get('user_prompt', '')
            temperature = self.config.get('temperature', 0.7)
            max_tokens = self.config.get('max_tokens', 2048)
            
            # 结构化输出配置
            output_mode = self.config.get('output_mode', 'text')
            output_schema_source = self.config.get('output_schema_source', 'static')
            output_schema = self.config.get('output_schema', [])
            
            # 如果结构来源是变量，从上下文中获取
            if output_schema_source == 'variable':
                output_schema_variable = self.config.get('output_schema_variable', '')
                if output_schema_variable:
                    # 直接从上下文变量中获取原始值（不使用 resolve_template，因为它会将对象转为字符串）
                    # 支持格式：{{node_id.variable_name}} 或 variable_name
                    # 从 {{node.var}} 中提取最后一个部分作为变量名
                    var_name = output_schema_variable.strip()
                    if var_name.startswith('{{') and var_name.endswith('}}'):
                        var_name = var_name[2:-2].strip()
                    
                    # 如果是 node.variable 格式，提取 variable 部分
                    if '.' in var_name:
                        var_name = var_name.split('.')[-1]
                    
                    # 尝试从上下文变量中获取
                    resolved = context.variables.get(var_name)
                    
                    if resolved is not None:
                        try:
                            import json
                            # 优先检查是否已经是 list 类型（直接从上下文变量获取）
                            if isinstance(resolved, list):
                                output_schema = resolved
                            elif isinstance(resolved, str):
                                # 尝试解析 JSON 字符串
                                output_schema = json.loads(resolved)
                            logger.info(f'LLM 从变量 {var_name} 获取结构化输出配置: {len(output_schema)} 个字段')
                        except (json.JSONDecodeError, TypeError) as e:
                            logger.warning(f'解析结构化输出变量失败: {e}')
                            logger.warning(f'var_name: {var_name}, resolved 类型: {type(resolved)}, 值: {str(resolved)[:200]}')
            
            logger.info(f'LLM execute_async - 原始 user_prompt: {user_prompt[:200] if user_prompt else "无"}')
            logger.info(f'LLM execute_async - 上下文变量: {context.variables}')
            
            # 解析模板变量
            if system_prompt:
                system_prompt = context.resolve_template(system_prompt)
            if user_prompt:
                user_prompt = context.resolve_template(user_prompt)

            system_prompt = self._apply_rag_system_prompt(context, system_prompt)
            
            logger.info(f'LLM execute_async - 解析后 user_prompt: {user_prompt[:200] if user_prompt else "无"}')
            
            # 至少需要配置 system_prompt 或 user_prompt 之一
            if not system_prompt and not user_prompt:
                return NodeResult(
                    success=False,
                    error='请至少配置系统提示词或用户提示词',
                )
            
            # 构建消息
            messages = []
            if system_prompt:
                messages.append({'role': 'system', 'content': system_prompt})
            
            # 添加对话历史
            if self.config.get('use_conversation_history', False):
                messages.extend(self._get_conversation_history_messages(context))
            
            # 只有配置了 user_prompt 才添加用户消息
            if user_prompt:
                messages.append({'role': 'user', 'content': user_prompt})
            
            # 调用 LLM（异步）
            llm_service = LLMService(context.db_session)
            output_var = self.config.get('output_variable', 'llm_response')
            
            # 根据输出模式选择执行方式
            if output_mode == 'structured' and output_schema:
                # 结构化输出模式：使用 Function Calling（异步）
                result = await self._execute_structured_output_async(
                    llm_service, model_id, messages, temperature, max_tokens,
                    output_schema, output_var, start_time,
                    db_session=context.db_session,
                )
                return result
            else:
                # 普通文本输出模式（异步）
                model_caps = await self._resolve_model_caps_async(
                    context.db_session,
                    model_id,
                )
                thinking_kwargs = self._build_thinking_kwargs(
                    model_caps.get('provider_type', ''),
                )
                response = await llm_service.chat_async(
                    model_id=model_id,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    **thinking_kwargs,
                )
                
                elapsed_time = int((time.time() - start_time) * 1000)
                
                return NodeResult(
                    success=True,
                    output=response.content,
                    output_variables={
                        output_var: response.content,
                        f'{output_var}_tokens': response.total_tokens,
                    },
                    tokens_used=response.total_tokens,
                    elapsed_time=elapsed_time,
                    metadata={
                        'model': response.model,
                        'prompt_tokens': response.prompt_tokens,
                        'completion_tokens': response.completion_tokens,
                    },
                )
            
        except Exception as e:
            logger.exception(f'LLM 节点异步执行失败: {e}')
            elapsed_time = int((time.time() - start_time) * 1000)
            return NodeResult(
                success=False,
                error=str(e),
                elapsed_time=elapsed_time,
            )
    
    def execute_stream(self, context: NodeContext) -> Generator[LLMStreamChunkEvent, None, NodeResult]:
        """
        流式执行 LLM 调用
        
        Yields:
            LLMStreamChunkEvent: 流式输出事件
            
        Returns:
            NodeResult: 最终执行结果
        """
        start_time = time.time()
        
        try:
            from ai_platform.services.llm_service import LLMService
            
            # 获取配置
            model_id = self.config.get('model_id', '')
            system_prompt = self.config.get('system_prompt', '')
            user_prompt = self.config.get('user_prompt', '')
            temperature = self.config.get('temperature', 0.7)
            max_tokens = self.config.get('max_tokens', 2048)
            
            # 结构化输出配置
            output_mode = self.config.get('output_mode', 'text')  # text 或 structured
            output_schema_source = self.config.get('output_schema_source', 'static')
            output_schema = self.config.get('output_schema', [])
            
            # 如果结构来源是变量，从上下文中获取
            if output_schema_source == 'variable':
                output_schema_variable = self.config.get('output_schema_variable', '')
                if output_schema_variable:
                    # 直接从上下文变量中获取原始值（不使用 resolve_template，因为它会将对象转为字符串）
                    # 支持格式：{{node_id.variable_name}} 或 variable_name
                    # 从 {{node.var}} 中提取最后一个部分作为变量名
                    var_name = output_schema_variable.strip()
                    if var_name.startswith('{{') and var_name.endswith('}}'):
                        var_name = var_name[2:-2].strip()
                    
                    # 如果是 node.variable 格式，提取 variable 部分
                    if '.' in var_name:
                        var_name = var_name.split('.')[-1]
                    
                    # 尝试从上下文变量中获取
                    resolved = context.variables.get(var_name)
                    
                    if resolved is not None:
                        try:
                            import json
                            # 优先检查是否已经是 list 类型（直接从上下文变量获取）
                            if isinstance(resolved, list):
                                output_schema = resolved
                            elif isinstance(resolved, str):
                                # 尝试解析 JSON 字符串
                                output_schema = json.loads(resolved)
                            logger.info(f'LLM stream 从变量 {var_name} 获取结构化输出配置: {len(output_schema)} 个字段')
                        except (json.JSONDecodeError, TypeError) as e:
                            logger.warning(f'解析结构化输出变量失败: {e}')
                            logger.warning(f'var_name: {var_name}, resolved 类型: {type(resolved)}, 值: {str(resolved)[:200]}')
            
            logger.info(f'LLM stream - 原始 user_prompt: {user_prompt[:200] if user_prompt else "无"}')
            logger.info(f'LLM stream - 上下文变量: {context.variables}')
            
            # 解析模板变量
            if system_prompt:
                system_prompt = context.resolve_template(system_prompt)
            if user_prompt:
                user_prompt = context.resolve_template(user_prompt)

            system_prompt = self._apply_rag_system_prompt(context, system_prompt)
            
            logger.info(f'LLM stream - 解析后 user_prompt: {user_prompt[:200] if user_prompt else "无"}')
            
            # 至少需要配置 system_prompt 或 user_prompt 之一
            if not system_prompt and not user_prompt:
                yield LLMStreamChunkEvent(
                    content='',
                    is_finished=True,
                    accumulated_content='',
                )
                return NodeResult(
                    success=False,
                    error='请至少配置系统提示词或用户提示词',
                )
            
            # 构建消息
            messages = []
            if system_prompt:
                messages.append({'role': 'system', 'content': system_prompt})
            
            # 添加对话历史
            if self.config.get('use_conversation_history', False):
                messages.extend(self._get_conversation_history_messages(context))
            
            # 只有配置了 user_prompt 才添加用户消息
            if user_prompt:
                messages.append({'role': 'user', 'content': user_prompt})
            
            llm_service = LLMService(context.db_session)
            output_var = self.config.get('output_variable', 'llm_response')
            
            # 根据输出模式选择执行方式
            if output_mode == 'structured' and output_schema:
                # 结构化输出模式：使用 Function Calling 流式调用
                result = yield from self._execute_stream_structured_output(
                    llm_service, model_id, messages, temperature, max_tokens,
                    output_schema, output_var, start_time
                )
                return result
            else:
                # 普通文本输出模式
                model_caps = self._resolve_structured_model_caps(llm_service, model_id)
                thinking_kwargs = self._build_thinking_kwargs(
                    model_caps.get('provider_type', ''),
                )
                accumulated_content = ''
                total_tokens = 0
                
                for chunk in llm_service.chat_stream_sync(
                    model_id=model_id,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    **thinking_kwargs,
                ):
                    accumulated_content += chunk.content
                    
                    # 如果是最后一个 chunk，获取 token 信息
                    if chunk.is_finished and chunk.total_tokens > 0:
                        total_tokens = chunk.total_tokens
                    
                    yield LLMStreamChunkEvent(
                        content=chunk.content,
                        is_finished=chunk.is_finished,
                        accumulated_content=accumulated_content,
                        tokens_used=total_tokens,
                    )
                
                elapsed_time = int((time.time() - start_time) * 1000)
                
                return NodeResult(
                    success=True,
                    output=accumulated_content,
                    output_variables={
                        output_var: accumulated_content,
                        f'{output_var}_tokens': total_tokens,
                    },
                    tokens_used=total_tokens,
                    elapsed_time=elapsed_time,
                )
            
        except Exception as e:
            logger.exception(f'LLM 节点流式执行失败: {e}')
            elapsed_time = int((time.time() - start_time) * 1000)
            yield LLMStreamChunkEvent(
                content='',
                is_finished=True,
                accumulated_content='',
            )
            return NodeResult(
                success=False,
                error=str(e),
                elapsed_time=elapsed_time,
            )

    async def execute_stream_async(
        self,
        context: NodeContext,
    ) -> AsyncGenerator[Union[LLMStreamChunkEvent, NodeResult], None]:
        """异步流式执行 LLM 调用（在工作流 async 上下文中使用）"""
        start_time = time.time()

        try:
            from ai_platform.services.llm_service import LLMService

            model_id = self.config.get('model_id', '')
            system_prompt = self.config.get('system_prompt', '')
            user_prompt = self.config.get('user_prompt', '')
            temperature = self.config.get('temperature', 0.7)
            max_tokens = self.config.get('max_tokens', 2048)
            output_mode = self.config.get('output_mode', 'text')
            output_schema_source = self.config.get('output_schema_source', 'static')
            output_schema = self.config.get('output_schema', [])

            if output_schema_source == 'variable':
                output_schema_variable = self.config.get('output_schema_variable', '')
                if output_schema_variable:
                    var_name = output_schema_variable.strip()
                    if var_name.startswith('{{') and var_name.endswith('}}'):
                        var_name = var_name[2:-2].strip()
                    if '.' in var_name:
                        var_name = var_name.split('.')[-1]
                    resolved = context.variables.get(var_name)
                    if resolved is not None:
                        try:
                            if isinstance(resolved, list):
                                output_schema = resolved
                            elif isinstance(resolved, str):
                                output_schema = json.loads(resolved)
                        except (json.JSONDecodeError, TypeError) as e:
                            logger.warning(f'解析结构化输出变量失败: {e}')

            if system_prompt:
                system_prompt = context.resolve_template(system_prompt)
            if user_prompt:
                user_prompt = context.resolve_template(user_prompt)
            system_prompt = self._apply_rag_system_prompt(context, system_prompt)

            if not system_prompt and not user_prompt:
                yield LLMStreamChunkEvent(
                    content='',
                    is_finished=True,
                    accumulated_content='',
                )
                yield NodeResult(
                    success=False,
                    error='请至少配置系统提示词或用户提示词',
                )
                return

            messages = []
            if system_prompt:
                messages.append({'role': 'system', 'content': system_prompt})
            if self.config.get('use_conversation_history', False):
                messages.extend(self._get_conversation_history_messages(context))
            if user_prompt:
                messages.append({'role': 'user', 'content': user_prompt})

            llm_service = LLMService(context.db_session)
            output_var = self.config.get('output_variable', 'llm_response')

            if output_mode == 'structured' and output_schema:
                result = await self._execute_structured_output_async(
                    llm_service, model_id, messages, temperature, max_tokens,
                    output_schema, output_var, start_time,
                    db_session=context.db_session,
                )
                yield LLMStreamChunkEvent(
                    content=result.output or '',
                    is_finished=True,
                    accumulated_content=result.output or '',
                    tokens_used=result.tokens_used,
                )
                yield result
                return

            model_caps = await self._resolve_model_caps_async(
                context.db_session,
                model_id,
            )
            thinking_kwargs = self._build_thinking_kwargs(
                model_caps.get('provider_type', ''),
            )
            accumulated_content = ''
            total_tokens = 0

            async for chunk in llm_service.chat_stream(
                model_id=model_id,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **thinking_kwargs,
            ):
                accumulated_content += chunk.content
                if chunk.is_finished and chunk.total_tokens > 0:
                    total_tokens = chunk.total_tokens

                yield LLMStreamChunkEvent(
                    content=chunk.content,
                    is_finished=chunk.is_finished,
                    accumulated_content=accumulated_content,
                    tokens_used=total_tokens,
                )

            elapsed_time = int((time.time() - start_time) * 1000)
            yield NodeResult(
                success=True,
                output=accumulated_content,
                output_variables={
                    output_var: accumulated_content,
                    f'{output_var}_tokens': total_tokens,
                },
                tokens_used=total_tokens,
                elapsed_time=elapsed_time,
            )

        except Exception as e:
            logger.exception(f'LLM 节点异步流式执行失败: {e}')
            elapsed_time = int((time.time() - start_time) * 1000)
            yield LLMStreamChunkEvent(
                content='',
                is_finished=True,
                accumulated_content='',
            )
            yield NodeResult(
                success=False,
                error=str(e),
                elapsed_time=elapsed_time,
            )
    
    def _build_structured_tools(
        self,
        properties: Dict[str, Any],
        required_fields: List[str],
    ) -> List[Dict[str, Any]]:
        return [{
            'name': 'extract_structured_data',
            'description': '从文本中提取结构化数据并返回 JSON 格式',
            'parameters': {
                'type': 'object',
                'properties': properties,
                'required': required_fields,
            },
        }]

    def _build_structured_json_messages(
        self,
        messages: List[Dict[str, Any]],
        properties: Dict[str, Any],
        required_fields: List[str],
    ) -> List[Dict[str, Any]]:
        schema_hint = json.dumps(
            {
                'type': 'object',
                'properties': properties,
                'required': required_fields,
            },
            ensure_ascii=False,
            indent=2,
        )
        instruction = (
            '\n\n你必须只输出一个 JSON 对象，不要输出 Markdown 代码块、解释或额外文本。'
            f'JSON Schema 如下：\n{schema_hint}'
        )
        updated = [dict(message) for message in messages]
        if updated and updated[0].get('role') == 'system':
            updated[0]['content'] = f'{updated[0].get("content") or ""}{instruction}'
        else:
            updated.insert(0, {'role': 'system', 'content': instruction.strip()})
        return updated

    def _model_caps_from_config(self) -> Dict[str, Any]:
        return {
            'provider_type': str(self.config.get('provider_type') or ''),
            'model_name': str(self.config.get('model_name') or ''),
            'display_name': str(self.config.get('label') or ''),
            'supports_function_call': bool(self.config.get('supports_function_call', False)),
        }

    async def _resolve_model_caps_async(
        self,
        db_session,
        model_id: str,
    ) -> Dict[str, Any]:
        from ai_platform.utils.llm_attachment_utils import resolve_model_capabilities

        caps = self._model_caps_from_config()
        if not db_session or not model_id:
            return caps
        db_caps = await resolve_model_capabilities(db_session, model_id)
        return {**caps, **db_caps}

    def _resolve_structured_model_caps(
        self,
        llm_service,
        model_id: str,
    ) -> Dict[str, Any]:
        """同步路径：仅使用节点配置，避免 AsyncSession 跨事件循环访问。"""
        return self._model_caps_from_config()

    def _get_enable_thinking(self) -> bool:
        return bool(self.config.get('enable_thinking', True))

    def _build_thinking_kwargs(self, provider_type: str) -> Dict[str, Any]:
        from ai_platform.utils.llm_attachment_utils import build_thinking_request_kwargs

        return build_thinking_request_kwargs(
            provider_type,
            enable_thinking=self._get_enable_thinking(),
        )

    def _normalize_extracted_structured_data(self, extracted_data: Any) -> Any:
        if isinstance(extracted_data, dict) and len(extracted_data) == 1 and 'raw' in extracted_data:
            raw_value = extracted_data['raw']
            if isinstance(raw_value, str):
                try:
                    return json.loads(raw_value)
                except json.JSONDecodeError:
                    return raw_value
            return raw_value
        return extracted_data

    def _build_structured_node_result(
        self,
        extracted_data: Any,
        output_var: str,
        total_tokens: int,
        elapsed_time: int,
        *,
        use_function_calling: bool,
        call_method: str,
        model: str = '',
        raw_tool_arguments: Any = None,
    ) -> NodeResult:
        extracted_data = self._normalize_extracted_structured_data(extracted_data)
        json_output = json.dumps(extracted_data, ensure_ascii=False, indent=2)
        output_variables = {
            output_var: json_output,
            f'{output_var}_data': extracted_data,
            f'{output_var}_tokens': total_tokens,
        }
        if raw_tool_arguments is not None:
            output_variables[f'{output_var}_raw'] = raw_tool_arguments
        if isinstance(extracted_data, dict):
            for key, value in extracted_data.items():
                output_variables[f'{output_var}_{key}'] = value
        metadata = {
            'output_mode': 'structured',
            'use_function_calling': use_function_calling,
            'call_method': call_method,
        }
        if model:
            metadata['model'] = model
        return NodeResult(
            success=True,
            output=json_output,
            output_variables=output_variables,
            tokens_used=total_tokens,
            elapsed_time=elapsed_time,
            metadata=metadata,
        )

    def _execute_stream_structured_output(
        self,
        llm_service,
        model_id: str,
        messages: List[Dict],
        temperature: float,
        max_tokens: int,
        output_schema: List[Dict],
        output_var: str,
        start_time: float,
    ) -> Generator[LLMStreamChunkEvent, None, NodeResult]:
        """
        使用 Function Calling 流式执行结构化输出
        
        Args:
            llm_service: LLM 服务实例
            model_id: 模型 ID
            messages: 消息列表
            temperature: 温度
            max_tokens: 最大 token
            output_schema: 输出字段定义列表（支持多层嵌套）
            output_var: 输出变量名
            start_time: 开始时间
            
        Yields:
            LLMStreamChunkEvent: 流式输出事件
            
        Returns:
            NodeResult: 执行结果
        """
        # 使用递归方法构建多层嵌套的 JSON Schema
        properties, required_fields = self._build_schema_properties(output_schema)
        
        if not properties:
            yield LLMStreamChunkEvent(
                content='',
                is_finished=True,
                accumulated_content='',
            )
            return NodeResult(
                success=False,
                error='结构化输出模式需要至少定义一个输出字段',
                elapsed_time=int((time.time() - start_time) * 1000),
            )
        
        tools = self._build_structured_tools(properties, required_fields)
        from ai_platform.utils.llm_attachment_utils import (
            is_tool_choice_unsupported_error,
            should_use_function_calling,
        )

        model_caps = self._resolve_structured_model_caps(llm_service, model_id)
        use_fc = should_use_function_calling(model_caps) if model_caps else True
        thinking_kwargs = self._build_thinking_kwargs(
            model_caps.get('provider_type', ''),
        )

        accumulated_content = ''
        total_tokens = 0
        tool_call_arguments = ''
        extracted_data = None
        fc_failed = False

        if use_fc:
            try:
                for chunk in llm_service.chat_stream_sync(
                    model_id=model_id,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    tools=tools,
                    tool_choice='required',
                    **thinking_kwargs,
                ):
                    if chunk.tool_calls:
                        for tc in chunk.tool_calls:
                            if tc.arguments:
                                if isinstance(tc.arguments, dict):
                                    extracted_data = tc.arguments
                                    accumulated_content = json.dumps(
                                        tc.arguments,
                                        ensure_ascii=False,
                                    )
                                else:
                                    tool_call_arguments += str(tc.arguments)
                                    accumulated_content = tool_call_arguments
                    elif chunk.tool_call_delta:
                        if chunk.tool_call_delta.get('arguments'):
                            args = chunk.tool_call_delta['arguments']
                            if isinstance(args, str):
                                tool_call_arguments += args
                            else:
                                tool_call_arguments += json.dumps(
                                    args,
                                    ensure_ascii=False,
                                )
                            accumulated_content = tool_call_arguments
                    elif chunk.content:
                        accumulated_content += chunk.content

                    if chunk.is_finished and chunk.total_tokens > 0:
                        total_tokens = chunk.total_tokens

                    yield LLMStreamChunkEvent(
                        content=chunk.content or '',
                        is_finished=chunk.is_finished,
                        accumulated_content=accumulated_content,
                        tokens_used=total_tokens,
                    )
            except Exception as exc:
                if not is_tool_choice_unsupported_error(exc):
                    raise
                fc_failed = True
                logger.warning(
                    '结构化流式 Function Calling 与 thinking 模式冲突，回退 JSON 模式: %s',
                    exc,
                )

            if not fc_failed:
                elapsed_time = int((time.time() - start_time) * 1000)
                if extracted_data is not None:
                    return self._build_structured_node_result(
                        extracted_data,
                        output_var,
                        total_tokens,
                        elapsed_time,
                        use_function_calling=True,
                        call_method='Function Calling Stream (tool_choice=required)',
                    )
                if tool_call_arguments:
                    try:
                        parsed_data = json.loads(tool_call_arguments)
                        return self._build_structured_node_result(
                            parsed_data,
                            output_var,
                            total_tokens,
                            elapsed_time,
                            use_function_calling=True,
                            call_method='Function Calling Stream (parsed from string)',
                        )
                    except json.JSONDecodeError as exc:
                        logger.warning('Function Calling 参数解析失败: %s', exc)
                        return self._parse_json_from_text(
                            accumulated_content,
                            output_var,
                            total_tokens,
                            elapsed_time,
                        )
                if accumulated_content:
                    return self._parse_json_from_text(
                        accumulated_content,
                        output_var,
                        total_tokens,
                        elapsed_time,
                    )

        json_messages = self._build_structured_json_messages(
            messages,
            properties,
            required_fields,
        )
        accumulated_content = ''
        total_tokens = 0
        for chunk in llm_service.chat_stream_sync(
            model_id=model_id,
            messages=json_messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **thinking_kwargs,
        ):
            accumulated_content += chunk.content
            if chunk.is_finished and chunk.total_tokens > 0:
                total_tokens = chunk.total_tokens
            yield LLMStreamChunkEvent(
                content=chunk.content,
                is_finished=chunk.is_finished,
                accumulated_content=accumulated_content,
                tokens_used=total_tokens,
            )

        elapsed_time = int((time.time() - start_time) * 1000)
        return self._parse_json_from_text(
            accumulated_content,
            output_var,
            total_tokens,
            elapsed_time,
        )
    
    def _execute_structured_output(
        self,
        llm_service,
        model_id: str,
        messages: List[Dict],
        temperature: float,
        max_tokens: int,
        output_schema: List[Dict],
        output_var: str,
        start_time: float,
    ) -> NodeResult:
        """
        使用 Function Calling 执行结构化输出
        
        Args:
            llm_service: LLM 服务实例
            model_id: 模型 ID
            messages: 消息列表
            temperature: 温度
            max_tokens: 最大 token
            output_schema: 输出字段定义列表（支持多层嵌套）
            output_var: 输出变量名
            start_time: 开始时间
            
        Returns:
            NodeResult: 执行结果
        """
        # 使用递归方法构建多层嵌套的 JSON Schema
        properties, required_fields = self._build_schema_properties(output_schema)
        
        if not properties:
            return NodeResult(
                success=False,
                error='结构化输出模式需要至少定义一个输出字段',
                elapsed_time=int((time.time() - start_time) * 1000),
            )
        
        tools = self._build_structured_tools(properties, required_fields)
        from ai_platform.utils.llm_attachment_utils import (
            is_tool_choice_unsupported_error,
            should_use_function_calling,
        )

        model_caps = self._resolve_structured_model_caps(llm_service, model_id)
        use_fc = should_use_function_calling(model_caps) if model_caps else True
        thinking_kwargs = self._build_thinking_kwargs(
            model_caps.get('provider_type', ''),
        )

        if use_fc:
            try:
                async def _call_fc():
                    return await llm_service.chat_async(
                        model_id=model_id,
                        messages=messages,
                        temperature=temperature,
                        max_tokens=max_tokens,
                        tools=tools,
                        tool_choice='required',
                        **thinking_kwargs,
                    )

                response = llm_service._run_async(_call_fc())
                elapsed_time = int((time.time() - start_time) * 1000)
                if response.has_tool_calls and response.tool_calls:
                    return self._build_structured_node_result(
                        response.tool_calls[0].arguments,
                        output_var,
                        response.total_tokens,
                        elapsed_time,
                        use_function_calling=True,
                        call_method='Function Calling (tool_choice=required)',
                        model=response.model,
                        raw_tool_arguments=response.tool_calls[0].arguments,
                    )
                logger.warning('Function Calling 未返回 tool_calls，尝试解析文本响应')
                return self._parse_json_from_text(
                    response.content,
                    output_var,
                    response.total_tokens,
                    elapsed_time,
                )
            except Exception as exc:
                if not is_tool_choice_unsupported_error(exc):
                    raise
                logger.warning(
                    '结构化输出 Function Calling 与 thinking 模式冲突，回退 JSON 模式: %s',
                    exc,
                )

        json_messages = self._build_structured_json_messages(
            messages,
            properties,
            required_fields,
        )
        async def _call_json():
            return await llm_service.chat_async(
                model_id=model_id,
                messages=json_messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **thinking_kwargs,
            )

        response = llm_service._run_async(_call_json())
        elapsed_time = int((time.time() - start_time) * 1000)
        return self._parse_json_from_text(
            response.content,
            output_var,
            response.total_tokens,
            elapsed_time,
        )
    
    def _build_schema_properties(self, output_schema: List[Dict]) -> tuple:
        """
        递归构建多层嵌套的 JSON Schema properties
        
        Args:
            output_schema: 输出字段定义列表，支持嵌套结构
            
        Returns:
            tuple: (properties dict, required fields list)
        """
        properties = {}
        required_fields = []
        
        type_mapping = {
            'string': 'string',
            'number': 'number',
            'integer': 'integer',
            'boolean': 'boolean',
            'array': 'array',
            'object': 'object',
        }
        
        for field in output_schema:
            field_name = field.get('name', '')
            field_type = field.get('type', 'string')
            field_desc = field.get('description', '')
            field_required = field.get('required', False)
            
            if not field_name:
                continue
            
            prop = {
                'type': type_mapping.get(field_type, 'string'),
            }
            
            if field_desc:
                prop['description'] = field_desc
            
            # 处理 object 类型的嵌套属性
            if field_type == 'object' and field.get('properties'):
                nested_props, nested_required = self._build_schema_properties(field['properties'])
                prop['properties'] = nested_props
                if nested_required:
                    prop['required'] = nested_required
            
            # 处理 array 类型的元素定义
            # 支持两种格式：items（标准格式）和 children（表单转 LLM 节点使用的格式）
            array_items = field.get('items') or field.get('children')
            if field_type == 'array' and array_items:
                # 如果 children 是列表（表单字段列表），转换为 object 的 properties
                if isinstance(array_items, list):
                    # 表单转 LLM 节点格式：children 是字段列表
                    nested_props, nested_required = self._build_schema_properties(array_items)
                    prop['items'] = {
                        'type': 'object',
                        'properties': nested_props,
                    }
                    if nested_required:
                        prop['items']['required'] = nested_required
                elif isinstance(array_items, dict):
                    # 标准格式：items 是单个对象定义
                    items_type = array_items.get('type', 'string')
                    
                    if items_type == 'object' and array_items.get('properties'):
                        # 数组元素是对象类型
                        nested_props, nested_required = self._build_schema_properties(array_items['properties'])
                        prop['items'] = {
                            'type': 'object',
                            'properties': nested_props,
                        }
                        if nested_required:
                            prop['items']['required'] = nested_required
                    else:
                        # 数组元素是基本类型
                        prop['items'] = {
                            'type': type_mapping.get(items_type, 'string'),
                        }
            
            properties[field_name] = prop
            
            if field_required:
                required_fields.append(field_name)
        
        # 调试日志
        import json
        logger.info(f'_build_schema_properties 结果: properties={json.dumps(properties, ensure_ascii=False)}, required={required_fields}')
        
        return properties, required_fields
    
    def _parse_json_from_text(
        self,
        content: str,
        output_var: str,
        total_tokens: int,
        elapsed_time: int,
    ) -> NodeResult:
        """从文本中解析 JSON（回退方案）"""
        try:
            # 尝试提取 JSON
            text = content.strip()
            
            # 处理 markdown 代码块
            if '```' in text:
                import re
                json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', text)
                if json_match:
                    text = json_match.group(1).strip()
            
            # 尝试找到 JSON 对象
            start_idx = text.find('{')
            end_idx = text.rfind('}')
            if start_idx != -1 and end_idx != -1:
                text = text[start_idx:end_idx + 1]
            
            extracted_data = json.loads(text)
            json_output = json.dumps(extracted_data, ensure_ascii=False, indent=2)
            
            output_variables = {
                output_var: json_output,
                f'{output_var}_data': extracted_data,
                f'{output_var}_tokens': total_tokens,
            }
            
            for key, value in extracted_data.items():
                output_variables[f'{output_var}_{key}'] = value
            
            logger.info(f'LLM 结构化输出成功 (文本解析), tokens: {total_tokens}')
            return NodeResult(
                success=True,
                output=json_output,
                output_variables=output_variables,
                tokens_used=total_tokens,
                elapsed_time=elapsed_time,
                metadata={
                    'output_mode': 'structured',
                    'use_function_calling': False,
                    'call_method': 'Text Parsing (JSON extraction from response)',
                },
            )
            
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f'JSON 解析失败: {e}, content: {content[:200]}')
            return NodeResult(
                success=False,
                error=f'无法从 LLM 响应中解析 JSON: {str(e)}',
                output=content,
                output_variables={
                    output_var: content,
                    f'{output_var}_tokens': total_tokens,
                },
                tokens_used=total_tokens,
                elapsed_time=elapsed_time,
            )
    
    async def _execute_structured_output_async(
        self,
        llm_service,
        model_id: str,
        messages: List[Dict],
        temperature: float,
        max_tokens: int,
        output_schema: List[Dict],
        output_var: str,
        start_time: float,
        db_session=None,
    ) -> NodeResult:
        """异步结构化输出：优先 Function Calling，thinking 不兼容时回退 JSON。"""
        from ai_platform.utils.llm_attachment_utils import (
            is_tool_choice_unsupported_error,
            resolve_model_capabilities,
            should_use_function_calling,
        )

        properties, required_fields = self._build_schema_properties(output_schema)
        if not properties:
            return NodeResult(
                success=False,
                error='结构化输出模式需要至少定义一个输出字段',
                elapsed_time=int((time.time() - start_time) * 1000),
            )

        tools = self._build_structured_tools(properties, required_fields)
        model_caps = {}
        if db_session and model_id:
            model_caps = await resolve_model_capabilities(db_session, model_id)
        elif getattr(llm_service, '_db', None) and model_id:
            model_caps = await resolve_model_capabilities(llm_service._db, model_id)

        use_fc = should_use_function_calling(model_caps) if model_caps else True
        thinking_kwargs = self._build_thinking_kwargs(
            model_caps.get('provider_type', ''),
        )

        if use_fc:
            try:
                response = await llm_service.chat_async(
                    model_id=model_id,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    tools=tools,
                    tool_choice='required',
                    **thinking_kwargs,
                )
                elapsed_time = int((time.time() - start_time) * 1000)
                if response.has_tool_calls and response.tool_calls:
                    logger.info(
                        'LLM 结构化输出成功 (Function Calling), tokens: %s',
                        response.total_tokens,
                    )
                    return self._build_structured_node_result(
                        response.tool_calls[0].arguments,
                        output_var,
                        response.total_tokens,
                        elapsed_time,
                        use_function_calling=True,
                        call_method='Function Calling (tool_choice=required)',
                        model=response.model,
                        raw_tool_arguments=response.tool_calls[0].arguments,
                    )
                logger.warning('Function Calling 未返回 tool_calls，尝试解析文本响应')
                return self._parse_json_from_text(
                    response.content,
                    output_var,
                    response.total_tokens,
                    elapsed_time,
                )
            except Exception as exc:
                if not is_tool_choice_unsupported_error(exc):
                    raise
                logger.warning(
                    '结构化输出 Function Calling 与 thinking 模式冲突，回退 JSON 模式: %s',
                    exc,
                )

        json_messages = self._build_structured_json_messages(
            messages,
            properties,
            required_fields,
        )
        response = await llm_service.chat_async(
            model_id=model_id,
            messages=json_messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **thinking_kwargs,
        )
        elapsed_time = int((time.time() - start_time) * 1000)
        return self._parse_json_from_text(
            response.content,
            output_var,
            response.total_tokens,
            elapsed_time,
        )
    
    @classmethod
    def get_config_schema(cls) -> Dict[str, Any]:
        """获取配置 Schema"""
        return {
            'type': 'object',
            'properties': {
                'model_id': {
                    'type': 'string',
                    'title': '模型',
                    'description': '选择要使用的 LLM 模型',
                },
                'system_prompt': {
                    'type': 'string',
                    'title': '系统提示词',
                    'description': '设置 AI 的角色和行为',
                    'format': 'textarea',
                },
                'user_prompt': {
                    'type': 'string',
                    'title': '用户提示词',
                    'description': '支持变量引用，如 {{user_input}}',
                    'format': 'textarea',
                },
                'temperature': {
                    'type': 'number',
                    'title': '温度',
                    'description': '控制输出的随机性，0-2',
                    'default': 0.7,
                    'minimum': 0,
                    'maximum': 2,
                },
                'max_tokens': {
                    'type': 'integer',
                    'title': '最大 Token',
                    'description': '限制输出长度',
                    'default': 2048,
                },
                'use_conversation_history': {
                    'type': 'boolean',
                    'title': '使用对话历史',
                    'default': False,
                },
                'rag_context_variable': {
                    'type': 'string',
                    'title': 'RAG 上下文变量',
                    'description': '上游知识库检索节点输出的上下文变量名',
                    'default': 'knowledge_context',
                },
                'auto_inject_rag_instructions': {
                    'type': 'boolean',
                    'title': '自动注入 RAG 引用规范',
                    'description': '开启后自动将参考资料与引用规则追加到系统提示词',
                    'default': True,
                },
                'strip_history_citations': {
                    'type': 'boolean',
                    'title': '历史消息去除引用角标',
                    'description': '避免多轮对话引用编号串台',
                    'default': True,
                },
                'use_streaming': {
                    'type': 'boolean',
                    'title': '流式输出',
                    'description': '启用后将实时输出 LLM 响应',
                    'default': False,
                },
                'enable_thinking': {
                    'type': 'boolean',
                    'title': '思考模式',
                    'description': '开启后模型可进行深度推理；结构化输出与 Function Calling 同时开启时可能不兼容',
                    'default': True,
                },
                'provider_type': {
                    'type': 'string',
                    'title': '模型提供商类型',
                    'description': '选择模型时自动写入，用于思考模式与结构化输出能力判断',
                },
                'supports_function_call': {
                    'type': 'boolean',
                    'title': '支持函数调用',
                    'default': False,
                },
                'output_mode': {
                    'type': 'string',
                    'title': '输出模式',
                    'description': 'text: 普通文本输出; structured: 结构化 JSON 输出（使用 Function Calling）',
                    'enum': ['text', 'structured'],
                    'enumNames': ['文本输出', '结构化输出'],
                    'default': 'text',
                },
                'output_schema': {
                    'type': 'array',
                    'title': '输出字段定义',
                    'description': '结构化输出模式下，定义要提取的字段',
                    'items': {
                        'type': 'object',
                        'properties': {
                            'name': {
                                'type': 'string',
                                'title': '字段名',
                                'description': '英文字段名，如 country, project_name',
                            },
                            'type': {
                                'type': 'string',
                                'title': '类型',
                                'enum': ['string', 'number', 'integer', 'boolean', 'array', 'object'],
                                'default': 'string',
                            },
                            'description': {
                                'type': 'string',
                                'title': '字段描述',
                                'description': '描述该字段的含义，帮助 LLM 理解',
                            },
                            'required': {
                                'type': 'boolean',
                                'title': '必填',
                                'default': False,
                            },
                        },
                        'required': ['name'],
                    },
                },
                'output_variable': {
                    'type': 'string',
                    'title': '输出变量名',
                    'default': 'llm_response',
                },
            },
            'required': ['model_id'],
        }
