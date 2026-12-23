"""消息推送节点单元测试"""
import asyncio
from unittest.mock import AsyncMock, patch

from ai_platform.nodes.base import NodeContext
from ai_platform.nodes.builtin.message_push_node import (
    MessagePushNode,
    _build_form_data,
    _normalize_user_ids,
    _resolve_recipient_ids_from_variable,
)


def test_build_form_data_prefers_form_variable():
    variables = {
        'form': {'approver': 'user-1'},
        'application_id': 'app-1',
        'title': 'test',
    }
    assert _build_form_data(variables) == {'approver': 'user-1'}


def test_build_form_data_fallback_to_non_system_variables():
    variables = {
        'approver': 'user-1',
        'application_id': 'app-1',
        'initiator_id': 'user-2',
    }
    assert _build_form_data(variables) == {'approver': 'user-1'}


def test_normalize_user_ids_supports_string_and_list():
    assert _normalize_user_ids('user-1') == ['user-1']
    assert _normalize_user_ids(['user-1', 'user-2']) == ['user-1', 'user-2']
    assert _normalize_user_ids('["user-1","user-2"]') == ['user-1', 'user-2']


def test_resolve_recipient_ids_from_variable_string():
    context = NodeContext(variables={'approver_id': 'user-1'})
    config = {'recipientType': 'variable', 'recipientVariable': 'approver_id'}
    assert _resolve_recipient_ids_from_variable(context, config) == ['user-1']


def test_resolve_recipient_ids_from_variable_list():
    context = NodeContext(variables={'user_ids': ['user-1', 'user-2']})
    config = {'recipientType': 'variable', 'recipientVariable': '{{user_ids}}'}
    assert _resolve_recipient_ids_from_variable(context, config) == ['user-1', 'user-2']


def test_resolve_recipient_ids_from_node_output():
    context = NodeContext(
        variables={
            '_node_llm-1': {'user_ids': ['user-1', 'user-2']},
        },
    )
    config = {
        'recipientType': 'variable',
        'recipientVariable': '{{llm-1.user_ids}}',
    }
    assert _resolve_recipient_ids_from_variable(context, config) == ['user-1', 'user-2']


def test_normalize_user_ids_supports_comma_separated():
    assert _normalize_user_ids('user-1,user-2') == ['user-1', 'user-2']


def test_execute_async_no_recipients_returns_error():
    node = MessagePushNode(config={
        'recipientType': 'user',
        'recipients': [],
        'title': 'Hello',
        'content': 'World',
    })
    context = NodeContext(
        variables={},
        user_id='user-1',
        db_session=AsyncMock(),
    )

    async def run():
        return await node.execute_async(context)

    result = asyncio.run(run())
    assert result.success is False
    assert '未解析到通知收件人' in result.error


def test_execute_async_success_calls_notify_service():
    node = MessagePushNode(config={
        'recipientType': 'user',
        'recipients': ['user-2'],
        'title': 'Hello {{name}}',
        'content': 'Body',
        'channels': ['site'],
        'output_variable': 'push_result',
    })
    context = NodeContext(
        variables={'name': 'Alice'},
        user_id='user-1',
        db_session=AsyncMock(),
    )

    async def run():
        with patch(
            'core.message.service.NotifyService.send',
            new=AsyncMock(return_value={'site': True}),
        ) as mock_send:
            result = await node.execute_async(context)
            return result, mock_send

    result, mock_send = asyncio.run(run())
    assert result.success is True
    assert result.output_variables['push_result']['recipient_ids'] == ['user-2']
    mock_send.assert_awaited_once()
    call_kwargs = mock_send.await_args.kwargs
    assert call_kwargs['title'] == 'Hello Alice'
    assert call_kwargs['recipient_ids'] == ['user-2']


def test_execute_async_variable_recipient_calls_notify_service():
    node = MessagePushNode(config={
        'recipientType': 'variable',
        'recipientVariable': 'target_users',
        'title': 'Notice',
        'content': 'Body',
        'channels': ['site'],
    })
    context = NodeContext(
        variables={'target_users': ['user-2', 'user-3']},
        user_id='user-1',
        db_session=AsyncMock(),
    )

    async def run():
        with patch(
            'core.message.service.NotifyService.send',
            new=AsyncMock(return_value={'site': True}),
        ) as mock_send:
            result = await node.execute_async(context)
            return result, mock_send

    result, mock_send = asyncio.run(run())
    assert result.success is True
    assert result.output['recipient_ids'] == ['user-2', 'user-3']
    mock_send.assert_awaited_once()
    assert mock_send.await_args.kwargs['recipient_ids'] == ['user-2', 'user-3']
