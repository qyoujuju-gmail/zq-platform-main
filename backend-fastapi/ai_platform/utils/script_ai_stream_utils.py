"""Utilities for streaming script/SQL AI responses to chat bubbles."""

from __future__ import annotations

import json
import re
from typing import List, Optional

CODE_FENCE_RE = re.compile(r'```[\w-]*\s*\n[\s\S]*?```', re.IGNORECASE)
OPENING_CODE_FENCE_RE = re.compile(r'^```[\w-]*\s*\n?', re.IGNORECASE)
HTML_BLOCK_RE = re.compile(
    r'<(template|style|script)\b[\s\S]*?</\1>',
    re.IGNORECASE,
)
HTML_TAG_RE = re.compile(r'</?(?:template|style|script|fd-field|div|span|p|h[1-6]|ul|li)\b[^>]*>', re.IGNORECASE)
SCRIPT_BLOCK_OPEN_RE = re.compile(
    r'<script\s+(?:slot\s*=\s*["\']?(mounted|updated|unmounted)["\']?|(?:lifecycle\s*=\s*["\']?(mounted|updated|unmounted)["\']?|(mounted|updated|unmounted)))',
    re.IGNORECASE,
)
TEMPLATE_BODY_RE = re.compile(r'<template>\s*([\s\S]*?)</template>', re.IGNORECASE)


def is_valid_custom_block_script_document(doc: str) -> bool:
    trimmed = (doc or '').strip()
    if not trimmed:
        return False
    template_match = TEMPLATE_BODY_RE.search(trimmed)
    if template_match and template_match.group(1).strip():
        return True
    if re.search(r'<template>', trimmed, re.IGNORECASE) or SCRIPT_BLOCK_OPEN_RE.search(trimmed):
        return False
    return False


def strip_markdown_code_fences(raw: str) -> str:
    text = (raw or '').strip()
    if not text:
        return ''

    closed = re.search(r'```[\w-]*\s*\n([\s\S]*?)```', text, re.IGNORECASE)
    if closed and closed.group(1).strip():
        return closed.group(1).strip()

    if OPENING_CODE_FENCE_RE.match(text):
        body = OPENING_CODE_FENCE_RE.sub('', text, count=1).strip()
        return re.sub(r'\n```\s*$', '', body).strip()

    return CODE_FENCE_RE.sub('', text).strip()


def sanitize_speech_channel(content: str, *, max_chars: int = 400) -> str:
    """Keep natural-language speech only: no fences, no HTML/script document."""
    text = (content or '').strip()
    if not text:
        return ''
    text = CODE_FENCE_RE.sub('', text).strip()
    text = re.sub(r'```[\w-]*\s*\n[\s\S]*$', '', text, flags=re.IGNORECASE).strip()
    text = HTML_BLOCK_RE.sub('', text).strip()
    text = HTML_TAG_RE.sub('', text).strip()
    text = re.sub(
        r'\n\n(已自动写入编辑器|已自動寫入編輯器|脚本已写入编辑器。?|Auto-applied to editor\.?|Automatically applied to editor\.?)\s*$',
        '',
        text,
        flags=re.IGNORECASE,
    ).strip()
    text = re.sub(r'\n{3,}', '\n\n', text)
    if '<template>' in text.lower() or '<script' in text.lower():
        return ''
    if max_chars and len(text) > max_chars:
        text = text[:max_chars].rstrip() + '…'
    return text


def sanitize_assistant_history_content(content: str) -> str:
    """Assistant history is speech-only (Cursor-style: no code replay)."""
    return sanitize_speech_channel(content)


def sanitize_script_ai_conversation_history(
    history: Optional[List[dict]],
) -> List[dict]:
    """Sanitize conversation history before sending to LLM."""
    result: List[dict] = []
    for item in history or []:
        role = item.get('role')
        content = str(item.get('content', '') or '').strip()
        if role not in ('user', 'assistant') or not content:
            continue
        if role == 'assistant':
            content = sanitize_assistant_history_content(content)
            if not content:
                continue
        result.append({'role': role, 'content': content})
    return result


def build_script_stream_display_content(
    thought: str = '',
    code: str = '',
    language: str = 'python',
) -> str:
    thought = (thought or '').strip()
    code = (code or '').strip()
    parts: list[str] = []
    if thought:
        parts.append(thought)
    if code:
        parts.append(f'```{language}\n{code}\n```')
    return '\n\n'.join(parts)


def build_json_stream_display_content(raw: str) -> str:
    text = (raw or '').strip()
    if not text:
        return ''
    if '```' in text:
        return text
    return f'```json\n{text}\n```'


def _decode_partial_json_string(value: str) -> str:
    try:
        return json.loads(f'"{value}"')
    except Exception:
        return (
            value.replace('\\n', '\n')
            .replace('\\r', '\r')
            .replace('\\t', '\t')
            .replace('\\"', '"')
            .replace('\\\\', '\\')
        )


def _extract_partial_json_string(raw: str, key: str) -> str:
    pattern = rf'"{re.escape(key)}"\s*:\s*"((?:\\.|[^"\\])*)'
    match = re.search(pattern, raw or '', re.DOTALL)
    if not match:
        return ''
    return _decode_partial_json_string(match.group(1))


def extract_script_document_from_stream_buffer(raw: str) -> str:
    """Recover script_document from streamed JSON/text when final parse misses it."""
    text = (raw or '').strip()
    if not text:
        return ''

    partial = _extract_partial_json_string(text, 'script_document')
    if partial.strip():
        return strip_markdown_code_fences(partial)

    stripped = strip_markdown_code_fences(text)
    if is_valid_custom_block_script_document(stripped):
        return stripped
    return ''


def extract_script_code_from_stream_buffer(raw: str) -> str:
    """Recover script_code from streamed JSON when final parse misses it.

    Only reads the ``script_code`` JSON field — never treat whole buffer as code
    (prose explanations must stay in the speech channel).
    """
    text = (raw or '').strip()
    if not text:
        return ''

    partial = _extract_partial_json_string(text, 'script_code')
    if partial.strip():
        return strip_markdown_code_fences(partial)
    return ''


def extract_named_code_from_stream_buffer(raw: str, code_key: str) -> str:
    """Recover a named code field (sql/code/script_code) from streamed JSON only."""
    text = (raw or '').strip()
    if not text or not code_key:
        return ''
    partial = _extract_partial_json_string(text, code_key)
    if partial.strip():
        return strip_markdown_code_fences(partial)
    return ''


CHANNEL_SEPARATION_GUIDE = """
## 三通道分离（必须遵守，对齐 Cursor / Claude）
每次输出的三个字段职责互斥，禁止混写：

1. **thought（对用户说明）**：仅自然语言。禁止把代码/SQL/Markdown 代码围栏写进 thought。
   - chat：完整回答
   - code：一两句说明改了什么即可
2. **代码动作（唯一代码出口）**：
   - 局部改 → `edit_mode=replace` + `replacements`
   - 从零/重写 → `edit_mode=write` + 完整代码字段
   - 代码只能出现在这两个动作字段，禁止写进 thought
3. **当前文件**：本轮 user 消息中的【当前文件】才是代码真相源。
   禁止根据历史 assistant 消息回忆或重写整份结构。历史里没有代码。

思考过程若开启，走独立 reasoning 通道，不要写进 thought。
"""


def build_patch_edit_guide(*, code_field: str = 'script_code', file_label: str = 'current_script') -> str:
    return f"""
## 修改模式（intent=code 时必须设置 edit_mode）

当前文件在本轮 user 消息的【当前文件 {file_label}】中。不要每轮重写整份内容。

### edit_mode=replace（局部修改，优先）
- 当前文件非空，且仅改小片段时**必须**用 replace
- 输出 replacements 数组（可多条，按顺序应用），每项含 old_string、new_string
- old_string 必须从【当前文件】精确复制且唯一
- `{code_field}` 留空；仅在 replace 可能失败时可附带完整内容作兜底

### edit_mode=write（整份写入）
- 当前文件为空（从零生成）
- 用户明确要求重写/大改结构
- 输出完整 `{code_field}`，replacements 留空

### 禁止
- 禁止为「改一行」等局部需求重写整份文件
- 禁止把代码写进 thought
- chat 时 edit_mode、replacements、`{code_field}` 均留空
""".strip()


def build_current_file_user_message(
    user_description: str,
    current_script: str,
    *,
    file_label: str = 'current_script',
    empty_hint: str = '请 edit_mode=write，从零生成完整内容。',
) -> str:
    """Isolate current file from chat history (Cursor-style workspace attachment)."""
    request = (user_description or '').strip()
    document = (current_script or '').strip()
    label = (file_label or 'current_script').strip() or 'current_script'
    hint = (empty_hint or '请 edit_mode=write，从零生成完整内容。').strip()
    if document:
        return (
            f'【当前文件 {label}】replace 的 old_string 必须从此文件精确复制；'
            '不要根据历史对话里的代码回忆结构。\n'
            f'{document}\n'
            '【当前文件结束】\n\n'
            f'【用户本轮需求】\n{request}'
        )
    return (
        f'【当前文件 {label} 为空】{hint}\n\n'
        f'【用户本轮需求】\n{request}'
    )


def extract_partial_stream_display_for_script_edit(
    raw: str,
    *,
    code_key: str = 'script_document',
    thought_key: str = 'thought',
    language: str = 'html',
) -> str:
    """Stream display: replace mode shows thought + status; write mode shows full code."""
    edit_mode = _extract_partial_json_string(raw, 'edit_mode').strip().lower()
    thought = sanitize_speech_channel(_extract_partial_json_string(raw, thought_key))

    if edit_mode == 'replace':
        replacement_count = raw.count('"old_string"')
        status = (
            f'正在应用 {replacement_count} 处局部修改…'
            if replacement_count
            else '正在生成局部修改…'
        )
        parts = [part for part in (thought, status) if part]
        return '\n\n'.join(parts)

    return extract_partial_stream_fields(
        raw,
        code_key=code_key,
        thought_key=thought_key,
        language=language,
    )


def extract_partial_stream_fields(
    raw: str,
    *,
    code_key: str = 'code',
    thought_key: str = 'thought',
    language: str = 'python',
) -> str:
    thought = sanitize_speech_channel(_extract_partial_json_string(raw, thought_key))
    code = _extract_partial_json_string(raw, code_key)
    if thought or code:
        return build_script_stream_display_content(thought, code, language)
    return build_json_stream_display_content(raw)


def yield_stream_display_from_result(
    result: Optional[dict],
    *,
    code_key: str,
    thought_key: str = 'thought',
    language: str,
) -> Optional[dict]:
    if not result:
        return None
    thought = str(result.get(thought_key, '') or '').strip()
    code = str(result.get(code_key, '') or '').strip()
    content = build_script_stream_display_content(thought, code, language)
    if not content:
        return None
    return {'type': 'content', 'content': content}
