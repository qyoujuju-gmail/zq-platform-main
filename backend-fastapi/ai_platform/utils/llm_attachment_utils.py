"""LLM 对话附件解析工具"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.models.model import LLMModel
from ai_platform.models.provider import LLMProvider
from core.file_manager.service import FileManagerService

logger = logging.getLogger(__name__)

REASONING_MODEL_MARKERS = (
    'reasoner',
    'thinking',
    'deepseek-r1',
    'deepseek r1',
    '/r1',
    '-r1',
    '_r1',
)


def is_reasoning_model(*names: str) -> bool:
    """判断是否为推理/思考类模型（通常不支持 tool_choice=required）。"""
    combined = ' '.join(str(name or '') for name in names).lower()
    if not combined.strip():
        return False
    return any(marker in combined for marker in REASONING_MODEL_MARKERS)


def build_thinking_request_kwargs(
    provider_type: str,
    *,
    enable_thinking: bool = True,
) -> Dict[str, Any]:
    """构建控制 LLM 思考模式的请求参数（OpenAI 兼容 extra_body）。"""
    provider = str(provider_type or '').lower()
    if provider in ('deepseek', 'openai', 'qwen', 'custom', 'siliconflow'):
        return {
            'extra_params': {
                'extra_body': {
                    'thinking': {
                        'type': 'enabled' if enable_thinking else 'disabled',
                    },
                },
            },
        }
    return {}


def should_use_function_calling(
    caps: Dict[str, Any],
    *,
    strict_tool_choice: bool = True,
) -> bool:
    """判断是否应使用 Function Calling 结构化输出。"""
    if not caps.get('supports_function_call'):
        return False

    if is_reasoning_model(
        caps.get('model_name', ''),
        caps.get('display_name', ''),
    ):
        return False

    provider_type = str(caps.get('provider_type') or '').lower()
    # DeepSeek / Qwen 等 thinking 模式通常拒绝 tool_choice=required，直接走 JSON 更稳
    if strict_tool_choice and provider_type in ('deepseek', 'qwen'):
        return False

    return True


def is_tool_choice_unsupported_error(error: Exception) -> bool:
    """检测是否为 thinking 模式与 tool_choice 不兼容导致的错误。"""
    message = str(error).lower()
    return (
        'thinking mode does not support this tool_choice' in message
        or ('tool_choice' in message and 'thinking' in message)
        or ('does not support' in message and 'tool_choice' in message)
    )


async def resolve_model_supports_vision(
    db: AsyncSession,
    model_id: str,
) -> bool:
    caps = await resolve_model_capabilities(db, model_id)
    return caps['supports_vision']


async def resolve_model_capabilities(
    db: AsyncSession,
    model_id: str,
) -> Dict[str, Any]:
    empty_caps = {
        'supports_vision': False,
        'supports_function_call': False,
        'model_name': '',
        'display_name': '',
        'provider_type': '',
    }
    if not model_id:
        return empty_caps

    result = await db.execute(
        select(
            LLMModel.supports_vision,
            LLMModel.supports_function_call,
            LLMModel.model_name,
            LLMModel.display_name,
            LLMProvider.provider_type,
        )
        .join(LLMProvider, LLMModel.provider_id == LLMProvider.id)
        .where(LLMModel.id == model_id),
    )
    row = result.one_or_none()
    if not row:
        return empty_caps

    supports_vision, supports_function_call, model_name, display_name, provider_type = row
    return {
        'supports_vision': bool(supports_vision),
        'supports_function_call': bool(supports_function_call),
        'model_name': str(model_name or ''),
        'display_name': str(display_name or ''),
        'provider_type': str(provider_type or ''),
    }


def validate_image_attachments_readable(
    attachments: Optional[List[Dict[str, Any]]],
) -> Optional[str]:
    """校验图片附件是否可被模型理解。"""
    for att in attachments or []:
        if not isinstance(att, dict):
            continue
        mime_type = att.get('mime_type', '')
        if att.get('type') != 'image' and not str(mime_type).startswith('image/'):
            continue

        if att.get('base64'):
            continue

        text_content = str(att.get('text_content') or '')
        if text_content and 'OCR 识别失败' not in text_content and '无法提取图片' not in text_content:
            continue

        return (
            '当前模型不支持图片理解，且 OCR 未配置或识别失败。'
            '请更换支持视觉的模型，或使用文字描述需求。'
        )

    return None


async def resolve_llm_attachments(
    db: AsyncSession,
    attachments_input: Optional[List[Dict[str, Any]]],
    *,
    model_id: str = '',
    supports_vision: Optional[bool] = None,
) -> List[Dict[str, Any]]:
    """将前端附件输入解析为 LLM 多模态可用的附件数据。"""
    if not attachments_input:
        return []

    if supports_vision is None:
        supports_vision = await resolve_model_supports_vision(db, model_id)

    attachments: List[Dict[str, Any]] = []
    for att in attachments_input:
        if not isinstance(att, dict):
            continue
        file_id = str(att.get('file_id') or '').strip()
        if not file_id:
            continue

        file_obj = await FileManagerService.get_by_id(db, file_id)
        if not file_obj:
            logger.warning('Attachment file not found: %s', file_id)
            continue

        att_type = str(att.get('type') or 'file').strip()
        attachment_data: Dict[str, Any] = {
            'file_id': file_id,
            'type': att_type,
            'name': file_obj.name,
            'url': file_obj.url or '',
            'mime_type': file_obj.mime_type or '',
            'size': file_obj.size or 0,
        }

        mime_type = file_obj.mime_type or ''
        if att_type == 'image' and mime_type.startswith('image/'):
            if supports_vision:
                base64_content = await FileManagerService.get_file_as_base64(db, file_id)
                if base64_content:
                    attachment_data['base64'] = base64_content
            else:
                ocr_text = await FileManagerService.recognize_image_with_ocr(db, file_id)
                if ocr_text:
                    attachment_data['text_content'] = (
                        f'[图片 OCR 识别结果: {file_obj.name}]\n{ocr_text}'
                    )
                else:
                    size_kb = file_obj.size / 1024 if file_obj.size else 0
                    attachment_data['text_content'] = (
                        f'[图片: {file_obj.name}, 类型: {mime_type}, 大小: {size_kb:.1f}KB]\n'
                        '注意：OCR 识别失败，无法提取图片中的文字内容。'
                    )
        elif att_type == 'file':
            text_content = await FileManagerService.get_file_text_content(db, file_id)
            if text_content:
                attachment_data['text_content'] = text_content
            else:
                size_kb = file_obj.size / 1024 if file_obj.size else 0
                attachment_data['text_content'] = (
                    f'[文件: {file_obj.name}, 类型: {mime_type or "unknown"}, '
                    f'大小: {size_kb:.1f}KB]\n注意：未能提取文件文本内容。'
                )

        attachments.append(attachment_data)

    return attachments
