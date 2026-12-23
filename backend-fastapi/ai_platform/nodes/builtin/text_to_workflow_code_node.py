"""
Text-to-WorkflowCode 节点

根据自然语言对话生成/修改工作流 Python 代码节点脚本
"""
import json
import logging
import re
import time
from typing import Any, AsyncGenerator, Dict, List, Optional

from ai_platform.utils.script_ai_stream_utils import (
    CHANNEL_SEPARATION_GUIDE,
    build_current_file_user_message,
    build_patch_edit_guide,
    build_script_stream_display_content,
    extract_named_code_from_stream_buffer,
    extract_partial_stream_display_for_script_edit,
    sanitize_script_ai_conversation_history,
    sanitize_speech_channel,
)
from ai_platform.utils.script_patch_utils import normalize_edit_mode, resolve_script_edit
from ai_platform.workflow_code_ai_guides import (
    INTENT_CLASSIFICATION_GUIDE,
    JSON_OUTPUT_INSTRUCTION,
    TEXT_TO_WORKFLOW_CODE_TOOL,
    WORKFLOW_CODE_SANDBOX_GUIDE,
)
from ai_platform.workflow_python_code_validation import is_valid_workflow_python_code

from ..base import BaseNode, NodeContext, NodeResult
from ..registry import NodeRegistry

logger = logging.getLogger(__name__)

_CODE_INTENT_PATTERNS = [
    re.compile(
        r'(生成|创建|编写|写一个|写个|帮我写|帮我生成|实现|修改|更新|替换|追加|添加|优化|重构)',
        re.IGNORECASE,
    ),
    re.compile(
        r'(计算|汇总|统计|解析|转换|处理).{0,24}(代码|脚本|python|逻辑)?',
        re.IGNORECASE,
    ),
    re.compile(r'^(请|帮我)?(生成|创建|编写|实现)', re.IGNORECASE),
    re.compile(r'\b(generate|create|write|implement|modify|add|update|refactor)\b', re.IGNORECASE),
]

_CHAT_INTENT_PATTERNS = [
    re.compile(r'^(你|您)?(能|会|可以)(做|干|帮)?什么', re.IGNORECASE),
    re.compile(r'^(你|您)是谁', re.IGNORECASE),
    re.compile(r'^(如何|怎么|怎样)(使用|用|操作)', re.IGNORECASE),
    re.compile(r'^(介绍|说明|解释)(一下)?', re.IGNORECASE),
    re.compile(r'^什么(是|叫)', re.IGNORECASE),
    re.compile(r'(有什么|有哪些)(功能|能力|变量|模块)', re.IGNORECASE),
    re.compile(r'^(help|what can you|who are you|how do i use|how to use)\b', re.IGNORECASE),
]


def detect_workflow_code_user_intent(user_description: str) -> str:
    text = (user_description or '').strip()
    if not text:
        return 'unknown'

    for pattern in _CODE_INTENT_PATTERNS:
        if pattern.search(text):
            return 'code'

    for pattern in _CHAT_INTENT_PATTERNS:
        if pattern.search(text):
            return 'chat'

    return 'unknown'


def normalize_workflow_code_intent(raw: Any) -> Optional[str]:
    if raw is None:
        return None
    value = str(raw).strip().lower()
    if value in ('chat', 'code'):
        return value
    return None


def extract_python_code_from_text(text: str) -> str:
    if not text or not str(text).strip():
        return ''
    raw = str(text).strip()
    fence = re.search(r'```(?:python|py)?\s*([\s\S]*?)```', raw, re.IGNORECASE)
    if fence:
        return fence.group(1).strip()
    return raw


def resolve_workflow_code_response_intent(
    user_description: str,
    llm_result: Dict[str, Any],
) -> str:
    rule_intent = detect_workflow_code_user_intent(user_description)
    if rule_intent == 'chat':
        return 'chat'
    if rule_intent == 'code':
        return 'code'

    llm_intent = normalize_workflow_code_intent(llm_result.get('intent'))
    code_content = extract_python_code_from_text(str(llm_result.get('code', '') or '').strip())
    replacements = llm_result.get('replacements') or []
    edit_mode = normalize_edit_mode(llm_result.get('edit_mode'))

    if edit_mode == 'replace' and replacements:
        return 'code'

    if llm_intent == 'chat':
        return 'chat'
    if llm_intent == 'code':
        if code_content and is_valid_workflow_python_code(code_content):
            return 'code'
        return 'chat'

    if code_content and is_valid_workflow_python_code(code_content):
        return 'code'
    return 'chat'


def build_workflow_code_intent_hint(user_description: str) -> str:
    rule_intent = detect_workflow_code_user_intent(user_description)
    if rule_intent == 'chat':
        return (
            '【本轮意图判定：chat】用户似乎在咨询或提问，请 intent=chat，'
            'code 留空，仅用 thought 自然语言回答。'
        )
    if rule_intent == 'code':
        return (
            '【本轮意图判定：code】用户要求生成或修改 Python 代码，请 intent=code；'
            '局部改动用 edit_mode=replace + replacements，从零/重写用 edit_mode=write + code。'
        )
    return (
        '【本轮意图判定：unknown】请先判断用户是要咨询（chat）还是要写/改代码（code），'
        '再设置 intent；咨询时不要输出代码。'
    )


@NodeRegistry.register
class TextToWorkflowCodeNode(BaseNode):
    """自然语言对话生成/修改工作流 Python 代码"""

    node_type = 'text_to_workflow_code'
    node_name = 'Text-to-WorkflowCode'
    node_category = 'logic'
    node_icon = 'code'
    node_description = '根据对话生成或修改工作流 Python 代码'

    def execute(self, context: NodeContext) -> NodeResult:
        import asyncio

        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, self.execute_async(context))
                return future.result()
        return loop.run_until_complete(self.execute_async(context))

    async def execute_async(self, context: NodeContext) -> NodeResult:
        start_time = time.time()
        try:
            async for event in self.stream_events_async(context):
                if event.get('type') == 'complete':
                    payload = {key: value for key, value in event.items() if key != 'type'}
                    return NodeResult(
                        success=True,
                        output=payload,
                        elapsed_time=int((time.time() - start_time) * 1000),
                    )
                if event.get('type') == 'error':
                    return NodeResult(
                        success=False,
                        error=event.get('message', '生成失败'),
                        elapsed_time=int((time.time() - start_time) * 1000),
                    )
            return NodeResult(success=False, error='未收到生成结果')
        except Exception as exc:
            logger.exception('TextToWorkflowCodeNode 执行失败: %s', exc)
            return NodeResult(success=False, error=f'节点执行失败: {str(exc)}')

    async def stream_events_async(
        self,
        context: NodeContext,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        try:
            parsed = self._parse_runtime_config(context)
            if parsed.get('error'):
                yield {'type': 'error', 'message': parsed['error']}
                return

            user_description = parsed['user_description']
            model_id = parsed['model_id']
            conversation_history = parsed['conversation_history']
            current_code = parsed['current_code']
            inputs = parsed['inputs']
            output_variable = parsed['output_variable']
            upstream_variables = parsed['upstream_variables']
            enable_thinking = bool(parsed.get('enable_thinking', True))

            from ai_platform.services.llm_service import LLMService
            from ai_platform.utils.llm_attachment_utils import (
                build_thinking_request_kwargs,
                resolve_model_capabilities,
                should_use_function_calling,
            )

            llm_service = LLMService(context.db_session)
            model_caps = await resolve_model_capabilities(context.db_session, model_id)
            use_function_calling = should_use_function_calling(model_caps)
            thinking_kwargs = build_thinking_request_kwargs(
                model_caps.get('provider_type', ''),
                enable_thinking=enable_thinking,
            )

            context_text = self._build_context_text(
                inputs=inputs,
                output_variable=output_variable,
                upstream_variables=upstream_variables,
            )
            messages = self._build_chat_messages(
                user_description=user_description,
                conversation_history=conversation_history,
                current_code=current_code,
                context_text=context_text,
                use_function_calling=use_function_calling,
            )

            reasoning_content = ''
            content_buffer = ''
            llm_result = None
            raw_response = ''

            if use_function_calling:
                try:
                    response = await llm_service.chat_async(
                        model_id=model_id,
                        messages=messages,
                        temperature=0.2,
                        max_tokens=4096,
                        tools=[TEXT_TO_WORKFLOW_CODE_TOOL],
                        tool_choice='required',
                        **thinking_kwargs,
                    )
                    if response.tool_calls:
                        tool_call = response.tool_calls[0]
                        if tool_call.name == 'generate_workflow_code':
                            arguments = tool_call.arguments
                            if isinstance(arguments, str):
                                try:
                                    llm_result = json.loads(arguments)
                                except json.JSONDecodeError:
                                    llm_result = None
                            else:
                                llm_result = arguments
                except Exception as fc_error:
                    logger.warning(
                        'TextToWorkflowCodeNode - Function Calling 失败: %s',
                        fc_error,
                    )

            if not llm_result:
                fallback_messages = self._build_chat_messages(
                    user_description=user_description,
                    conversation_history=conversation_history,
                    current_code=current_code,
                    context_text=context_text,
                    use_function_calling=False,
                )
                content_buffer = ''
                async for chunk in llm_service.chat_stream(
                    model_id=model_id,
                    messages=fallback_messages,
                    temperature=0.2,
                    max_tokens=4096,
                    **thinking_kwargs,
                ):
                    if enable_thinking and chunk.reasoning_content:
                        reasoning_content += chunk.reasoning_content
                        yield {'type': 'thought', 'content': reasoning_content}
                    if chunk.content:
                        content_buffer += chunk.content
                        display = extract_partial_stream_display_for_script_edit(
                            content_buffer,
                            code_key='code',
                            thought_key='thought',
                            language='python',
                        )
                        if display:
                            yield {'type': 'content', 'content': display}

                raw_response = content_buffer
                llm_result = self._parse_llm_response(content_buffer)
            elif not raw_response:
                raw_response = json.dumps(llm_result or {}, ensure_ascii=False)

            if not llm_result:
                yield {
                    'type': 'error',
                    'message': 'LLM 响应解析失败，请重试',
                    'raw_response': raw_response,
                }
                return

            thought = sanitize_speech_channel(
                str(llm_result.get('thought', '') or '').strip(),
            )

            llm_result_for_intent = dict(llm_result)
            fallback_code = extract_python_code_from_text(
                str(llm_result.get('code', '') or '').strip(),
            )
            if fallback_code and not is_valid_workflow_python_code(fallback_code):
                fallback_code = ''
            if not fallback_code and content_buffer.strip():
                recovered = extract_named_code_from_stream_buffer(content_buffer, 'code')
                if recovered:
                    recovered = extract_python_code_from_text(recovered)
                if recovered and is_valid_workflow_python_code(recovered):
                    fallback_code = recovered
            if fallback_code:
                llm_result_for_intent['code'] = fallback_code
                if not normalize_workflow_code_intent(llm_result.get('intent')):
                    llm_result_for_intent['intent'] = 'code'
            else:
                llm_result_for_intent['code'] = ''

            intent = resolve_workflow_code_response_intent(
                user_description,
                llm_result_for_intent,
            )

            if not thought:
                thought = (
                    '已按需求更新代码。'
                    if intent == 'code'
                    else sanitize_speech_channel(reasoning_content)
                )

            edit_mode: Optional[str] = None
            replacements: List[Dict[str, str]] = []
            code = ''

            if intent == 'code':
                edit_result = resolve_script_edit(
                    current_code,
                    llm_result_for_intent,
                    intent='code',
                    document_key='code',
                )
                if not edit_result.ok:
                    intent = 'chat'
                    patch_error = edit_result.error or '代码修改应用失败，请重试'
                    thought = f'{thought}\n\n（{patch_error}）' if thought else patch_error
                    stream_display = thought
                else:
                    code = extract_python_code_from_text(edit_result.document)
                    edit_mode = edit_result.edit_mode
                    replacements = edit_result.replacements

                    if edit_result.edit_mode == 'replace':
                        patch_count = len(replacements)
                        stream_display = '\n\n'.join(
                            part
                            for part in (
                                thought,
                                f'已应用 {patch_count} 处局部修改。',
                            )
                            if part
                        )
                    else:
                        stream_display = build_script_stream_display_content(
                            thought,
                            code,
                            'python',
                        )
            else:
                stream_display = thought

            if stream_display:
                yield {'type': 'content', 'content': stream_display}

            if intent == 'chat':
                yield {
                    'type': 'complete',
                    'intent': 'chat',
                    'thought': thought or '请问有什么可以帮您的？如需生成代码，请描述具体需求。',
                    'reasoning': reasoning_content,
                    'code': '',
                    'edit_mode': None,
                    'replacements': [],
                }
                return

            if not code:
                yield {
                    'type': 'complete',
                    'intent': 'chat',
                    'thought': thought or '未能生成有效代码，请补充具体需求描述。',
                    'reasoning': reasoning_content,
                    'code': '',
                    'edit_mode': None,
                    'replacements': [],
                }
                return

            if not is_valid_workflow_python_code(code):
                yield {
                    'type': 'complete',
                    'intent': 'chat',
                    'thought': thought or '生成的代码包含沙箱禁止的操作，请调整需求后重试',
                    'reasoning': reasoning_content,
                    'code': '',
                    'edit_mode': None,
                    'replacements': [],
                }
                return

            yield {
                'type': 'complete',
                'intent': 'code',
                'thought': thought,
                'reasoning': reasoning_content,
                'code': code,
                'edit_mode': edit_mode,
                'replacements': replacements,
            }
        except Exception as exc:
            logger.exception('TextToWorkflowCodeNode 流式执行失败: %s', exc)
            yield {'type': 'error', 'message': f'节点执行失败: {str(exc)}'}

    def _parse_runtime_config(self, context: NodeContext) -> Dict[str, Any]:
        config = context.node_config or {}
        user_description = str(config.get('user_description', '') or '').strip()
        model_id = str(config.get('model_id', '') or '').strip()

        if not user_description:
            return {'error': '请输入代码需求描述'}
        if not model_id:
            return {'error': '请选择 AI 模型'}

        return {
            'user_description': user_description,
            'model_id': model_id,
            'conversation_history': config.get('conversation_history') or [],
            'current_code': str(config.get('current_code', '') or ''),
            'inputs': config.get('inputs') or [],
            'output_variable': str(config.get('output_variable', 'result') or 'result'),
            'upstream_variables': config.get('upstream_variables') or [],
            'enable_thinking': config.get('enable_thinking', True),
        }

    def _build_context_text(
        self,
        *,
        inputs: List[Dict[str, Any]],
        output_variable: str,
        upstream_variables: List[Dict[str, Any]],
    ) -> str:
        lines = [f'输出变量名（写入工作流上下文）：{output_variable}']

        if inputs:
            lines.append('## 已配置的输入变量（在代码中使用 inputs.get("变量名") 读取）')
            for item in inputs[:50]:
                if not isinstance(item, dict):
                    continue
                name = str(item.get('variable', '') or '').strip()
                if not name:
                    continue
                default_value = str(item.get('default_value', '') or '')
                lines.append(f'- {name}（默认值: {default_value or "无"}）')
        else:
            lines.append('## 已配置的输入变量\n（暂无）')

        if upstream_variables:
            lines.append('## 上游节点可用变量（在代码中使用 upstream(node_id, key) 读取）')
            for item in upstream_variables[:80]:
                if not isinstance(item, dict):
                    continue
                key = str(item.get('key', '') or '').strip()
                if not key:
                    continue
                node_id = str(item.get('node_id', '') or '').strip()
                node_label = str(item.get('node_label', '') or item.get('label', '') or '')
                var_label = str(item.get('label', '') or key)
                if node_id:
                    lines.append(
                        f'- upstream("{node_id}", "{key}")  '
                        f'# {var_label}，节点: {node_label or node_id}'
                    )
                else:
                    lines.append(
                        f'- upstream("<节点ID>", "{key}")  '
                        f'# {var_label}，节点: {node_label or "未知"}'
                    )
        else:
            lines.append('## 上游节点可用变量\n（暂无或未连接上游节点）')

        return '\n'.join(lines)

    def _build_chat_messages(
        self,
        *,
        user_description: str,
        conversation_history: List[Dict[str, str]],
        current_code: str,
        context_text: str,
        use_function_calling: bool,
    ) -> List[Dict[str, str]]:
        system_parts = [
            '你是工作流设计器中的 Python 代码执行节点助手。',
            INTENT_CLASSIFICATION_GUIDE,
            CHANNEL_SEPARATION_GUIDE,
            build_patch_edit_guide(code_field='code', file_label='current_code'),
            WORKFLOW_CODE_SANDBOX_GUIDE,
            build_workflow_code_intent_hint(user_description),
            context_text,
        ]

        if not use_function_calling:
            system_parts.append(JSON_OUTPUT_INSTRUCTION)

        messages: List[Dict[str, str]] = [
            {'role': 'system', 'content': '\n'.join(system_parts)},
        ]

        for item in sanitize_script_ai_conversation_history(conversation_history):
            role = item.get('role')
            content = str(item.get('content', '') or '').strip()
            if role in ('user', 'assistant') and content:
                messages.append({'role': role, 'content': content})

        messages.append({
            'role': 'user',
            'content': build_current_file_user_message(
                user_description,
                current_code,
                file_label='current_code',
                empty_hint='请 edit_mode=write，从零生成完整 Python 代码。',
            ),
        })
        return messages

    def _parse_llm_response(self, text: str) -> Optional[Dict[str, Any]]:
        if not text or not str(text).strip():
            return None

        raw = str(text).strip()
        candidates = [raw]

        fence = re.search(r'```(?:json)?\s*([\s\S]*?)```', raw, re.IGNORECASE)
        if fence:
            candidates.insert(0, fence.group(1).strip())

        brace = re.search(r'\{[\s\S]*\}', raw)
        if brace:
            candidates.append(brace.group(0).strip())

        for candidate in candidates:
            try:
                data = json.loads(candidate)
                if isinstance(data, dict) and (
                    'thought' in data or 'intent' in data or data.get('code') is not None
                ):
                    return data
            except json.JSONDecodeError:
                continue

        if raw and not raw.startswith('{'):
            code = extract_python_code_from_text(raw)
            if code and is_valid_workflow_python_code(code):
                return {'intent': 'code', 'thought': '', 'code': code}
            return {'intent': 'chat', 'thought': raw, 'code': ''}

        return None
