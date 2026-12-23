"""表单 AI 助手意图识别：区分设计修改与一般对话。"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, AsyncGenerator, Dict, List, Optional

from ai_platform.utils.llm_attachment_utils import build_thinking_request_kwargs

logger = logging.getLogger(__name__)

INTENT_DESIGN = 'design'
INTENT_CHAT = 'chat'

SCENARIO_SCHEMA = 'database_schema_design'
SCENARIO_FORM_UI = 'form_ui_design'

_GREETING_ONLY = re.compile(
    r'^(你好|您好|嗨|hi|hello|hey|在吗|在不在|早上好|下午好|晚上好)[!！?？。.~]*$',
    re.IGNORECASE,
)

_OFF_TOPIC = re.compile(
    r'(天气|新闻|笑话|写诗|翻译|讲个故事|你是谁|你叫什么|介绍一下自己|'
    r'能做什么|怎么用|如何使用|帮助说明|写段代码|写程序|python|java|'
    r'股票|比特币|政治|娱乐八卦)',
    re.IGNORECASE,
)

_SCHEMA_DESIGN_HINT = re.compile(
    r'(表|字段|主表|子表|建表|数据库|实体|业务|结构|设计|需求|'
    r'添加|删除|修改|重命名|varchar|decimal|索引|外键|明细|日志|'
    r'column|table|schema|field)',
    re.IGNORECASE,
)

_FORM_UI_DESIGN_HINT = re.compile(
    r'(表单|布局|字段|分组|组件|子表|标签页|tab|输入框|下拉|'
    r'必填|预览|排版|列|栅格|grid|两列|三列|样式|位置|'
    r'form|layout|ui|设计)',
    re.IGNORECASE,
)

_INTENT_CLASSIFY_PROMPT = """你是意图识别器。判断用户当前消息是否属于「设计任务」。

场景：{scenario_label}
用户消息：
{user_message}

上下文：
- 是否有附件：{has_attachments}
- 是否已有设计稿：{has_current_design}

意图定义：
- design：要求新建/修改数据库表结构，或调整表单 UI 布局/组件
- chat：闲聊、无关问答、使用说明、与当前设计无关的技术/生活问题

只输出 JSON，不要其他内容：
{{"intent":"design"}} 或 {{"intent":"chat"}}
"""

_CHAT_REPLY_PROMPTS = {
    SCENARIO_SCHEMA: (
        '你是数据库表结构设计助手。用户当前问题与表结构设计无关。'
        '请用简洁中文直接回答用户，并在结尾友好提醒：如需设计或修改表结构，'
        '请描述业务实体、字段及主从表关系。'
        '禁止输出 JSON，禁止编造或修改表结构。'
    ),
    SCENARIO_FORM_UI: (
        '你是低代码表单 UI 设计助手。用户当前问题与表单布局设计无关。'
        '请用简洁中文直接回答用户，并在结尾友好提醒：如需调整表单，'
        '请说明字段分组、列数、组件类型或子表展示方式。'
        '禁止输出 JSON，禁止编造或修改表单配置。'
    ),
}

_SCENARIO_LABELS = {
    SCENARIO_SCHEMA: '数据库表结构设计',
    SCENARIO_FORM_UI: '表单 UI 布局设计',
}


def _pick_design_pattern(scenario: str) -> re.Pattern:
    if scenario == SCENARIO_FORM_UI:
        return _FORM_UI_DESIGN_HINT
    return _SCHEMA_DESIGN_HINT


def detect_intent_by_rules(
    *,
    user_message: str,
    scenario: str,
    has_attachments: bool = False,
    has_current_design: bool = False,
) -> Optional[str]:
    """规则快速识别，无法判断时返回 None。"""
    text = str(user_message or '').strip()
    if not text:
        return None

    if has_attachments:
        return INTENT_DESIGN

    if _GREETING_ONLY.match(text):
        return INTENT_CHAT

    design_pattern = _pick_design_pattern(scenario)
    has_design_hint = bool(design_pattern.search(text))
    has_off_topic = bool(_OFF_TOPIC.search(text))

    if has_off_topic and not has_design_hint:
        return INTENT_CHAT

    if has_design_hint:
        return INTENT_DESIGN

    # 首条设计请求：较长描述通常是要设计
    if not has_current_design and len(text) >= 8 and not has_off_topic:
        return INTENT_DESIGN

    return None


def _parse_intent_json(raw: str) -> Optional[str]:
    text = str(raw or '').strip()
    if not text:
        return None
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        start = text.find('{')
        end = text.rfind('}')
        if start < 0 or end <= start:
            return None
        try:
            payload = json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return None
    if not isinstance(payload, dict):
        return None
    intent = str(payload.get('intent', '') or '').strip().lower()
    if intent in (INTENT_DESIGN, INTENT_CHAT):
        return intent
    return None


async def classify_form_ai_intent(
    *,
    llm_service: Any,
    model_id: str,
    user_message: str,
    scenario: str,
    conversation_history: Optional[List[Dict[str, str]]] = None,
    has_attachments: bool = False,
    has_current_design: bool = False,
    provider_type: str = '',
    enable_thinking: bool = False,
) -> str:
    """识别用户意图，默认走设计流程（保守）。"""
    ruled = detect_intent_by_rules(
        user_message=user_message,
        scenario=scenario,
        has_attachments=has_attachments,
        has_current_design=has_current_design,
    )
    if ruled:
        return ruled

    thinking_kwargs = build_thinking_request_kwargs(
        provider_type,
        enable_thinking=False,
    )
    prompt = _INTENT_CLASSIFY_PROMPT.format(
        scenario_label=_SCENARIO_LABELS.get(scenario, scenario),
        user_message=user_message,
        has_attachments='是' if has_attachments else '否',
        has_current_design='是' if has_current_design else '否',
    )
    messages = [{'role': 'user', 'content': prompt}]
    if conversation_history:
        recent = conversation_history[-4:]
        context_lines = [
            f"{item.get('role', 'user')}: {item.get('content', '')}"
            for item in recent
            if isinstance(item, dict)
        ]
        if context_lines:
            messages.insert(
                0,
                {
                    'role': 'user',
                    'content': '最近对话：\n' + '\n'.join(context_lines),
                },
            )

    try:
        response = await llm_service.chat_async(
            model_id=model_id,
            messages=messages,
            temperature=0,
            max_tokens=64,
            **thinking_kwargs,
        )
        intent = _parse_intent_json(str(response.content or ''))
        if intent:
            return intent
    except Exception as exc:
        logger.warning('表单 AI 意图识别失败，回退为 design: %s', exc)

    return INTENT_DESIGN


def _build_chat_reply_messages(
    *,
    scenario: str,
    user_message: str,
    conversation_history: Optional[List[Dict[str, str]]] = None,
) -> List[Dict[str, str]]:
    messages: List[Dict[str, str]] = [
        {
            'role': 'system',
            'content': _CHAT_REPLY_PROMPTS.get(scenario, _CHAT_REPLY_PROMPTS[SCENARIO_SCHEMA]),
        },
    ]
    for item in conversation_history or []:
        if not isinstance(item, dict):
            continue
        role = str(item.get('role', '') or '').strip()
        content = str(item.get('content', '') or '').strip()
        if role in ('user', 'assistant') and content:
            messages.append({'role': role, 'content': content})
    messages.append({'role': 'user', 'content': user_message})
    return messages


async def stream_form_ai_chat_reply(
    *,
    llm_service: Any,
    model_id: str,
    user_message: str,
    scenario: str,
    conversation_history: Optional[List[Dict[str, str]]] = None,
    provider_type: str = '',
    enable_thinking: bool = True,
) -> AsyncGenerator[Dict[str, Any], None]:
    """流式返回一般对话回复，不触发结构化设计输出。"""
    thinking_kwargs = build_thinking_request_kwargs(
        provider_type,
        enable_thinking=enable_thinking,
    )
    messages = _build_chat_reply_messages(
        scenario=scenario,
        user_message=user_message,
        conversation_history=conversation_history,
    )

    reasoning_content = ''
    content_buffer = ''
    async for chunk in llm_service.chat_stream(
        model_id=model_id,
        messages=messages,
        temperature=0.5,
        max_tokens=1024,
        **thinking_kwargs,
    ):
        if enable_thinking and chunk.reasoning_content:
            reasoning_content += chunk.reasoning_content
            yield {'type': 'thought', 'content': reasoning_content}
        if chunk.content:
            content_buffer += chunk.content

    reply = content_buffer.strip() or '抱歉，我暂时无法回答这个问题。如需调整设计，请直接描述你的需求。'
    yield {
        'type': 'complete',
        'intent': INTENT_CHAT,
        'reply': reply,
        'reasoning': reasoning_content,
    }
