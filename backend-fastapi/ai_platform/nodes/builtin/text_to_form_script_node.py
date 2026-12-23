"""
Text-to-FormScript 节点

根据自然语言对话生成/修改表单各场景 JS 脚本（字段、按钮、生命周期、列表钩子、自定义区块）
"""
import json
import logging
import re
import time
from typing import Any, AsyncGenerator, Dict, List, Optional

from ai_platform.form_script_ai_guides import get_scenario_guide
from ai_platform.utils.script_ai_stream_utils import (
    CHANNEL_SEPARATION_GUIDE,
    build_current_file_user_message,
    build_patch_edit_guide,
    build_script_stream_display_content,
    extract_partial_stream_display_for_script_edit,
    extract_script_code_from_stream_buffer,
    sanitize_script_ai_conversation_history,
    sanitize_speech_channel,
)
from ai_platform.utils.script_patch_utils import normalize_edit_mode, resolve_script_edit

from ..base import BaseNode, NodeContext, NodeResult
from ..registry import NodeRegistry

logger = logging.getLogger(__name__)

VALID_SCENARIOS = frozenset({
    'field_custom',
    'button_action',
    'form_lifecycle',
    'list_button_hook',
    'custom_block',
    'custom_page',
})

_CODE_INTENT_PATTERNS = [
    re.compile(
        r'(生成|创建|编写|写一个|写个|帮我写|帮我生成|帮我做|实现|修改|更新|替换|追加|添加|删除)',
        re.IGNORECASE,
    ),
    re.compile(
        r'(计算|汇总|统计|展示|显示|渲染|校验|拦截|阻止).{0,24}(脚本|字段|按钮|钩子|区块|区域|面板)?',
        re.IGNORECASE,
    ),
    re.compile(r'^(请|帮我)?(生成|创建|编写|实现)', re.IGNORECASE),
    re.compile(r'\b(generate|create|write|implement|modify|add|update)\b', re.IGNORECASE),
]

_CHAT_INTENT_PATTERNS = [
    re.compile(r'^(你|您)?(能|会|可以)(做|干|帮)?什么', re.IGNORECASE),
    re.compile(r'^(你|您)是谁', re.IGNORECASE),
    re.compile(r'^(如何|怎么|怎样)(使用|用|操作)', re.IGNORECASE),
    re.compile(r'^(介绍|说明|解释)(一下)?', re.IGNORECASE),
    re.compile(r'^什么(是|叫)', re.IGNORECASE),
    re.compile(r'(有什么|有哪些)(功能|能力|变量|API)', re.IGNORECASE),
    re.compile(r'^(help|what can you|who are you|how do i use|how to use)\b', re.IGNORECASE),
]

INTENT_CLASSIFICATION_GUIDE = """
## 意图识别（必须遵守）
每次回复必须先判断用户意图，设置 intent 字段：
- **chat**：用户仅在咨询、提问、了解功能，不要求生成或修改脚本。
  此时 intent=chat，script_code 必须为空，仅在 thought 中用自然语言回答。
- **code**：用户明确要求生成、修改、重写或补充脚本。
  此时 intent=code，按 edit_mode 输出修改（局部 replace 或整份 write）。

禁止在 chat 意图下输出示例脚本来「演示能力」；用户未要求写代码时，不要写入编辑器。
"""

TEXT_TO_FORM_SCRIPT_TOOL = {
    'name': 'generate_form_script',
    'description': '识别用户意图并生成回复；intent=code 时按 edit_mode 局部替换或整份写入',
    'parameters': {
        'type': 'object',
        'properties': {
            'intent': {
                'type': 'string',
                'enum': ['chat', 'code'],
                'description': 'chat=纯问答咨询；code=生成或修改脚本',
            },
            'thought': {
                'type': 'string',
                'description': '对用户的自然语言说明，禁止代码；chat 时为完整回答，code 时一两句即可',
            },
            'edit_mode': {
                'type': 'string',
                'enum': ['replace', 'write'],
                'description': 'code 时必填：replace=局部替换；write=整份写入',
            },
            'replacements': {
                'type': 'array',
                'description': 'edit_mode=replace 时必填，按顺序应用的唯一精确替换',
                'items': {
                    'type': 'object',
                    'properties': {
                        'old_string': {
                            'type': 'string',
                            'description': '当前脚本中唯一出现的原文',
                        },
                        'new_string': {
                            'type': 'string',
                            'description': '替换后的文本',
                        },
                    },
                    'required': ['old_string', 'new_string'],
                },
            },
            'script_code': {
                'type': 'string',
                'description': (
                    'edit_mode=write 时必填纯 JS 代码；'
                    'edit_mode=replace 时留空（可附兜底全文）；intent=chat 时留空'
                ),
            },
        },
        'required': ['intent', 'thought'],
    },
}

JSON_OUTPUT_INSTRUCTION = (
    '请严格输出 JSON 对象，格式：'
    '{"intent":"chat|code","thought":"...","edit_mode":"replace|write",'
    '"replacements":[{"old_string":"...","new_string":"..."}],'
    '"script_code":"..."}。'
    'intent=chat 时 edit_mode/replacements/script_code 均留空，thought 仅自然语言；'
    'intent=code 且局部修改时 edit_mode=replace 并输出 replacements，script_code 与 thought 中不要写代码；'
    'intent=code 且从零生成或重写时 edit_mode=write 并输出完整 script_code；'
    'replace 的 old_string 必须在当前脚本中唯一；'
    '不要 Markdown 代码块。'
)


def detect_form_script_user_intent(user_description: str) -> str:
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


def normalize_form_script_intent(raw: Any) -> Optional[str]:
    if raw is None:
        return None
    value = str(raw).strip().lower()
    if value in ('chat', 'code'):
        return value
    return None


def resolve_form_script_response_intent(
    user_description: str,
    llm_result: Dict[str, Any],
    *,
    script_scenario: str,
    is_valid_script,
) -> str:
    rule_intent = detect_form_script_user_intent(user_description)
    if rule_intent == 'chat':
        return 'chat'
    if rule_intent == 'code':
        return 'code'

    llm_intent = normalize_form_script_intent(llm_result.get('intent'))
    if script_scenario in ('custom_block', 'custom_page'):
        script_content = str(llm_result.get('script_document', '') or '').strip()
    else:
        script_content = extract_script_code_from_text(
            str(llm_result.get('script_code', '') or '').strip(),
        )
    replacements = llm_result.get('replacements') or []
    edit_mode = normalize_edit_mode(llm_result.get('edit_mode'))

    if edit_mode == 'replace' and replacements:
        return 'code'

    if llm_intent == 'chat':
        return 'chat'
    if llm_intent == 'code':
        if script_content and is_valid_script(script_content):
            return 'code'
        return 'chat'

    if script_content and is_valid_script(script_content):
        return 'code'
    return 'chat'


def build_form_script_intent_hint(user_description: str) -> str:
    rule_intent = detect_form_script_user_intent(user_description)
    if rule_intent == 'chat':
        return (
            '【本轮意图判定：chat】用户似乎在咨询或提问，请 intent=chat，'
            'script_code 留空，仅用 thought 自然语言回答。'
        )
    if rule_intent == 'code':
        return (
            '【本轮意图判定：code】用户要求生成或修改脚本，请 intent=code；'
            '局部改动用 edit_mode=replace + replacements，从零/重写用 edit_mode=write + script_code。'
        )
    return (
        '【本轮意图判定：unknown】请先判断用户是要咨询（chat）还是要写/改脚本（code），'
        '再设置 intent；咨询时不要输出脚本。'
    )


def extract_script_code_from_text(text: str) -> str:
    from ai_platform.utils.script_ai_stream_utils import strip_markdown_code_fences

    return strip_markdown_code_fences(str(text or ''))


def is_valid_js_script_code(code: str) -> bool:
    if not code or not code.strip():
        return False
    lowered = code.lower()
    forbidden_markers = (
        '<template>',
        '<script mounted',
        '<script updated',
        '<script unmounted',
        '<fd-field',
    )
    if any(marker in lowered for marker in forbidden_markers):
        return False
    if re.search(r'\bv-(?:if|for|model|show|bind|on)\b', lowered):
        return False

    stripped = code.strip()
    # Common short form-script returns (often without trailing semicolon)
    if re.match(r'^(return\s+(true|false|null|undefined|\$[a-zA-Z_][\w.]*)\s*;?\s*)$', stripped):
        return True

    js_signal = re.search(
        r'(function\b|const\b|let\b|var\b|return\b|await\b|=>|\$[a-zA-Z]|model\.|console\.|if\s*\(|for\s*\(|while\s*\()',
        stripped,
    )
    if not js_signal:
        return False
    # Require code-like punctuation so prose that merely mentions keywords is rejected
    return bool(re.search(r'[=;{}()]', stripped))


@NodeRegistry.register
class TextToFormScriptNode(BaseNode):
    """自然语言对话生成/修改表单各场景脚本"""

    node_type = 'text_to_form_script'
    node_name = 'Text-to-FormScript'
    node_category = 'form'
    node_icon = 'code'
    node_description = '根据对话生成或修改表单脚本'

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
            logger.exception('TextToFormScriptNode 执行失败: %s', exc)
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

            script_scenario = parsed['script_scenario']
            if script_scenario in ('custom_block', 'custom_page'):
                async for event in self._stream_custom_block(context, parsed):
                    yield event
                return

            user_description = parsed['user_description']
            model_id = parsed['model_id']
            conversation_history = parsed['conversation_history']
            current_script = parsed['current_script']
            form_fields = parsed['form_fields']
            scenario_context = parsed['scenario_context']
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

            fields_context = self._build_fields_context(form_fields)
            messages = self._build_chat_messages(
                script_scenario=script_scenario,
                user_description=user_description,
                conversation_history=conversation_history,
                current_script=current_script,
                fields_context=fields_context,
                scenario_context=scenario_context,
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
                        tools=[TEXT_TO_FORM_SCRIPT_TOOL],
                        tool_choice='required',
                        **thinking_kwargs,
                    )
                    if response.tool_calls:
                        tool_call = response.tool_calls[0]
                        if tool_call.name == 'generate_form_script':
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
                        'TextToFormScriptNode - Function Calling 失败: %s',
                        fc_error,
                    )

            if not llm_result:
                fallback_messages = self._build_chat_messages(
                    script_scenario=script_scenario,
                    user_description=user_description,
                    conversation_history=conversation_history,
                    current_script=current_script,
                    fields_context=fields_context,
                    scenario_context=scenario_context,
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
                            code_key='script_code',
                            thought_key='thought',
                            language='javascript',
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
            fallback_code = extract_script_code_from_text(
                str(llm_result.get('script_code', '') or '').strip(),
            )
            if fallback_code and not is_valid_js_script_code(fallback_code):
                fallback_code = ''
            if not fallback_code and content_buffer.strip():
                recovered = extract_script_code_from_stream_buffer(content_buffer)
                if recovered and is_valid_js_script_code(recovered):
                    fallback_code = recovered
            if fallback_code:
                llm_result_for_intent['script_code'] = fallback_code
                if not normalize_form_script_intent(llm_result.get('intent')):
                    llm_result_for_intent['intent'] = 'code'
            else:
                llm_result_for_intent['script_code'] = ''

            intent = resolve_form_script_response_intent(
                user_description,
                llm_result_for_intent,
                script_scenario=script_scenario,
                is_valid_script=is_valid_js_script_code,
            )

            if not thought:
                thought = (
                    '已按需求更新脚本。'
                    if intent == 'code'
                    else sanitize_speech_channel(reasoning_content)
                )

            edit_mode: Optional[str] = None
            replacements: List[Dict[str, str]] = []
            script_code = ''

            if intent == 'code':
                edit_result = resolve_script_edit(
                    current_script,
                    llm_result_for_intent,
                    intent='code',
                    document_key='script_code',
                )
                if not edit_result.ok:
                    intent = 'chat'
                    patch_error = edit_result.error or '脚本修改应用失败，请重试'
                    thought = f'{thought}\n\n（{patch_error}）' if thought else patch_error
                    stream_display = thought
                else:
                    script_code = edit_result.document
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
                            script_code,
                            'javascript',
                        )
            else:
                stream_display = thought

            if stream_display:
                yield {'type': 'content', 'content': stream_display}

            if intent == 'chat':
                yield {
                    'type': 'complete',
                    'intent': 'chat',
                    'thought': thought or '请问有什么可以帮您的？如需生成脚本，请描述具体需求。',
                    'reasoning': reasoning_content,
                    'script_code': '',
                    'script_document': '',
                    'edit_mode': None,
                    'replacements': [],
                }
                return

            if not script_code:
                yield {
                    'type': 'complete',
                    'intent': 'chat',
                    'thought': thought or '未能生成有效脚本，请补充具体需求描述。',
                    'reasoning': reasoning_content,
                    'script_code': '',
                    'script_document': '',
                    'edit_mode': None,
                    'replacements': [],
                }
                return

            if not is_valid_js_script_code(script_code):
                yield {
                    'type': 'complete',
                    'intent': 'chat',
                    'thought': (
                        thought
                        or '生成的脚本格式无效，禁止 HTML/Vue 文档标记，请输出纯 JavaScript'
                    ),
                    'reasoning': reasoning_content,
                    'script_code': '',
                    'script_document': '',
                    'edit_mode': None,
                    'replacements': [],
                }
                return

            yield {
                'type': 'complete',
                'intent': 'code',
                'thought': thought,
                'reasoning': reasoning_content,
                'script_code': script_code,
                'script_document': '',
                'edit_mode': edit_mode,
                'replacements': replacements,
            }
        except Exception as exc:
            logger.exception('TextToFormScriptNode 流式执行失败: %s', exc)
            yield {'type': 'error', 'message': f'节点执行失败: {str(exc)}'}

    async def _stream_custom_block(
        self,
        context: NodeContext,
        parsed: Dict[str, Any],
    ) -> AsyncGenerator[Dict[str, Any], None]:
        from ai_platform.nodes.builtin.text_to_custom_block_script_node import (
            TextToCustomBlockScriptNode,
        )

        node = TextToCustomBlockScriptNode()
        node.config = {
            'user_description': parsed['user_description'],
            'model_id': parsed['model_id'],
            'conversation_history': parsed['conversation_history'],
            'current_script': parsed['current_script'],
            'form_fields': parsed['form_fields'],
            'table_configs': parsed['table_configs'],
            'form_name': parsed['scenario_context'].get('form_name', ''),
            'form_code': parsed['scenario_context'].get('form_code', ''),
            'block_label': parsed['scenario_context'].get('block_label', ''),
            'is_custom_page': parsed['script_scenario'] == 'custom_page',
            'page_widgets': parsed['scenario_context'].get('page_widgets') or [],
            'enable_thinking': parsed.get('enable_thinking', True),
        }
        delegate_context = NodeContext(
            workflow_run_id='temp_form_ai_form_script_custom_block',
            node_config=node.config,
            variables={},
            db_session=context.db_session,
        )
        async for event in node.stream_events_async(delegate_context):
            if event.get('type') == 'complete':
                yield {
                    'type': 'complete',
                    'intent': event.get('intent', 'code'),
                    'thought': event.get('thought', ''),
                    'reasoning': event.get('reasoning', ''),
                    'script_code': '',
                    'script_document': event.get('script_document', ''),
                    'edit_mode': event.get('edit_mode'),
                    'replacements': event.get('replacements') or [],
                }
            else:
                yield event

    def _parse_runtime_config(self, context: NodeContext) -> Dict[str, Any]:
        config = context.node_config or {}
        user_description = str(config.get('user_description', '') or '').strip()
        model_id = str(config.get('model_id', '') or '').strip()
        script_scenario = str(config.get('script_scenario', '') or '').strip()

        if not user_description:
            return {'error': '请输入脚本需求描述'}
        if not model_id:
            return {'error': '请选择 AI 模型'}
        if script_scenario not in VALID_SCENARIOS:
            return {'error': f'无效的 script_scenario: {script_scenario}'}

        scenario_context = config.get('context') or {}
        if not isinstance(scenario_context, dict):
            scenario_context = {}

        return {
            'user_description': user_description,
            'model_id': model_id,
            'script_scenario': script_scenario,
            'conversation_history': config.get('conversation_history') or [],
            'current_script': str(config.get('current_script', '') or ''),
            'form_fields': config.get('form_fields') or [],
            'table_configs': config.get('table_configs') or [],
            'scenario_context': scenario_context,
            'enable_thinking': config.get('enable_thinking', True),
        }

    def _build_fields_context(self, form_fields: List[Dict[str, Any]]) -> str:
        if not form_fields:
            return '（暂无字段列表）'
        lines = ['以下是表单可用字段：']
        for field in form_fields:
            label = field.get('label') or field.get('field') or ''
            name = field.get('field') or ''
            ftype = field.get('type') or field.get('componentType') or 'input'
            group = field.get('group') or ''
            insert_code = field.get('insertCode') or f'model.{name}'
            prefix = f'[{group}] ' if group else ''
            lines.append(
                f'- {prefix}{label} → field="{name}" '
                f'(type="{ftype}"，引用 {insert_code})'
            )
        return '\n'.join(lines)

    def _build_scenario_context_text(
        self,
        script_scenario: str,
        scenario_context: Dict[str, Any],
    ) -> str:
        lines = [f'当前场景：{script_scenario}']
        mapping = {
            'current_field': '当前字段',
            'lifecycle_event': '生命周期事件',
            'script_field': '脚本类型',
            'button_script_mode': '按钮脚本模式',
            'button_event': '按钮事件',
            'form_name': '表单名称',
            'form_code': '表单编码',
            'block_label': '区块标签',
            'button_label': '按钮标签',
        }
        for key, label in mapping.items():
            value = scenario_context.get(key)
            if value:
                lines.append(f'- {label}：{value}')
        return '\n'.join(lines)

    def _build_chat_messages(
        self,
        *,
        script_scenario: str,
        user_description: str,
        conversation_history: List[Dict[str, str]],
        current_script: str,
        fields_context: str,
        scenario_context: Dict[str, Any],
        use_function_calling: bool,
    ) -> List[Dict[str, str]]:
        scenario_guide = get_scenario_guide(script_scenario)
        system_parts = [
            f'你是表单设计器中的 {script_scenario} 脚本助手。',
            INTENT_CLASSIFICATION_GUIDE,
            CHANNEL_SEPARATION_GUIDE,
            build_patch_edit_guide(code_field='script_code', file_label='current_script'),
            scenario_guide,
            build_form_script_intent_hint(user_description),
            self._build_scenario_context_text(script_scenario, scenario_context),
            '## 表单字段',
            fields_context,
        ]
        if (
            script_scenario == 'button_action'
            and str(scenario_context.get('button_script_mode', '')).strip() == 'callback'
        ):
            system_parts.append(
                '【场景提示】当前为数据源回调脚本，必须围绕 $result 处理数据源返回数据。'
            )
        if (
            script_scenario == 'form_lifecycle'
            and str(scenario_context.get('script_field', '')).strip() == 'callbackScript'
        ):
            system_parts.append(
                '【场景提示】当前为生命周期数据源回调脚本，必须围绕 $result 处理返回数据。'
            )
        if (
            script_scenario == 'list_button_hook'
            and str(scenario_context.get('script_field', '')).strip() == 'callbackScript'
        ):
            system_parts.append(
                '【场景提示】当前为列表按钮数据源回调脚本，必须围绕 $result 处理返回数据。'
            )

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
                current_script,
                file_label='current_script',
                empty_hint='请 edit_mode=write，从零生成完整脚本。',
            ),
        })
        return messages

    def _parse_llm_response(self, text: str) -> Optional[Dict[str, Any]]:
        if not text or not str(text).strip():
            return None

        raw = str(text).strip()
        candidates = [raw]

        fence = re.search(
            r'```(?:json|javascript|js|html)?\s*([\s\S]*?)```',
            raw,
            re.IGNORECASE,
        )
        if fence:
            candidates.insert(0, fence.group(1).strip())

        brace = re.search(r'\{[\s\S]*\}', raw)
        if brace:
            candidates.append(brace.group(0).strip())

        for candidate in candidates:
            try:
                data = json.loads(candidate)
                if isinstance(data, dict) and (
                    'thought' in data
                    or 'intent' in data
                    or data.get('script_code') is not None
                ):
                    return data
            except json.JSONDecodeError:
                continue

        if raw and not raw.startswith('{'):
            code = extract_script_code_from_text(raw)
            if code and is_valid_js_script_code(code):
                return {'intent': 'code', 'thought': '', 'script_code': code}
            return {'intent': 'chat', 'thought': raw, 'script_code': ''}

        return None
