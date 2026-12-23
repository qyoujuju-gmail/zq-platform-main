"""
消息推送节点

在 AI 工作流中向指定用户发送多渠道通知（站内信、邮件、钉钉等）
"""
import ast
import json
import logging
import re
from typing import Any, Dict, List

from ..base import BaseNode, NodeContext, NodeResult
from ..registry import NodeRegistry

logger = logging.getLogger(__name__)

_SYSTEM_VARIABLE_KEYS = frozenset({
    'user_input',
    'application_id',
    'application_code',
    'form_code',
    'form_data_id',
    'instance_id',
    'instance_no',
    'title',
    'initiator_id',
})

_VAR_REF_PATTERN = re.compile(r'^\{\{\s*(.+?)\s*\}\}$')


def _build_form_data(variables: Dict[str, Any]) -> Dict[str, Any]:
    form_data = variables.get('form')
    if isinstance(form_data, dict):
        return form_data
    return {
        key: value
        for key, value in variables.items()
        if key not in _SYSTEM_VARIABLE_KEYS
    }


def _normalize_user_ids(value: Any) -> List[str]:
    """将变量值规范化为用户 ID 列表，支持单个字符串或列表。"""
    if value is None or isinstance(value, bool):
        return []

    if isinstance(value, list):
        result: List[str] = []
        seen = set()
        for item in value:
            for uid in _normalize_user_ids(item):
                if uid not in seen:
                    seen.add(uid)
                    result.append(uid)
        return result

    if isinstance(value, tuple):
        return _normalize_user_ids(list(value))

    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        if text.startswith('['):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, list):
                    return _normalize_user_ids(parsed)
            except (json.JSONDecodeError, TypeError):
                pass
            try:
                parsed = ast.literal_eval(text)
                if isinstance(parsed, list):
                    return _normalize_user_ids(parsed)
            except (SyntaxError, ValueError):
                pass
        if ',' in text and not text.startswith('{'):
            parts = [part.strip() for part in re.split(r'[,，]', text) if part.strip()]
            if len(parts) > 1:
                return _normalize_user_ids(parts)
        return [text]

    text = str(value).strip()
    return [text] if text else []


def _resolve_recipient_ids_from_variable(
    context: NodeContext,
    config: Dict[str, Any],
) -> List[str]:
    """从工作流变量解析收件人，支持单个用户 ID 字符串或用户 ID 列表。"""
    variable_expr = (config.get('recipientVariable') or '').strip()

    # 兼容旧配置：form_field + recipientFields
    if not variable_expr and config.get('recipientType') == 'form_field':
        fields = config.get('recipientFields') or []
        if not fields and config.get('recipientField'):
            fields = [config.get('recipientField')]
        form_data = _build_form_data(context.variables)
        result: List[str] = []
        seen = set()
        for field in fields:
            for uid in _normalize_user_ids(form_data.get(field)):
                if uid not in seen:
                    seen.add(uid)
                    result.append(uid)
        return result

    if not variable_expr:
        return []

    raw_value = context.get_variable_raw(variable_expr)
    if raw_value is not None:
        normalized = _normalize_user_ids(raw_value)
        if normalized:
            return normalized

    if '{{' in variable_expr:
        resolved = context.resolve_template(variable_expr)
        if resolved and resolved != variable_expr:
            normalized = _normalize_user_ids(resolved)
            if normalized:
                return normalized

    plain_name = variable_expr
    match = _VAR_REF_PATTERN.match(variable_expr)
    if match:
        plain_name = match.group(1).strip()

    template_resolved = context.resolve_template(f'{{{{{plain_name}}}}}')
    if template_resolved and template_resolved != f'{{{{{plain_name}}}}}':
        return _normalize_user_ids(template_resolved)

    return []


async def _resolve_recipient_ids(
    context: NodeContext,
    config: Dict[str, Any],
    db: Any,
) -> List[str]:
    recipient_type = config.get('recipientType', 'user')
    if recipient_type in ('variable', 'form_field'):
        return _resolve_recipient_ids_from_variable(context, config)

    # 社区版已移除业务工作流审批人解析，仅支持直接指定用户或变量
    recipients = (
        config.get('recipients')
        or config.get('assignees')
        or config.get('assignee')
        or config.get('userIds')
        or []
    )
    if isinstance(recipients, str) and recipients.strip():
        return [recipients.strip()]
    if isinstance(recipients, list):
        return [str(x) for x in recipients if x]
    return []


@NodeRegistry.register
class MessagePushNode(BaseNode):
    """消息推送节点"""

    node_type = 'message_push'
    node_name = '消息推送'
    node_category = 'tool'
    node_icon = 'bell'
    node_description = '向指定用户推送多渠道通知'

    inputs = [
        {
            'name': 'title',
            'type': 'string',
            'description': '通知标题',
        },
        {
            'name': 'content',
            'type': 'string',
            'description': '通知内容',
        },
    ]

    outputs = [
        {
            'name': 'message_push_result',
            'type': 'object',
            'description': '推送结果',
        },
    ]

    def execute(self, context: NodeContext) -> NodeResult:
        return NodeResult(
            success=False,
            error='消息推送节点必须异步执行',
        )

    async def execute_async(self, context: NodeContext) -> NodeResult:
        db = context.db_session
        if not db:
            return NodeResult(success=False, error='数据库会话不可用')

        try:
            from core.message.service import NotifyService

            recipient_ids: List[str] = await _resolve_recipient_ids(
                context,
                self.config,
                db,
            )

            if not recipient_ids:
                return NodeResult(
                    success=False,
                    error='未解析到通知收件人',
                )

            title = context.resolve_template(self.config.get('title', ''))
            content = context.resolve_template(self.config.get('content', ''))
            channels = self.config.get('channels') or ['site']
            msg_type = self.config.get('msg_type', 'system')
            link_type = context.resolve_template(self.config.get('link_type', '') or '')
            link_id = context.resolve_template(self.config.get('link_id', '') or '')
            output_variable = self.config.get('output_variable', 'message_push_result')

            notify_context = {
                'initiator': '',
                'title': context.variables.get('title', ''),
                'instance_no': context.variables.get('instance_no', ''),
                'node_name': self.config.get('label', ''),
                'form': _build_form_data(context.variables),
            }

            channel_results = await NotifyService.send(
                db=db,
                recipient_ids=recipient_ids,
                title=title,
                content=content,
                channels=channels,
                msg_type=msg_type,
                context=notify_context,
                link_type=link_type,
                link_id=link_id,
                sender_id=context.user_id or None,
            )

            result_payload = {
                'recipient_ids': recipient_ids,
                'channel_results': channel_results,
            }
            success = any(channel_results.values())

            return NodeResult(
                success=success,
                output=result_payload,
                output_variables={output_variable: result_payload},
                metadata={'channel_results': channel_results},
                error='' if success else '所有通知渠道发送失败',
            )
        except Exception as exc:
            logger.exception('消息推送节点执行失败: %s', exc)
            return NodeResult(success=False, error=str(exc))
