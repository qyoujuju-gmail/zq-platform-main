import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from ai_platform.nodes.base import NodeContext
from ai_platform.nodes.builtin.http_node import HttpNode
from ai_platform.nodes.utils.http_request import (
    apply_auth,
    build_output_variables,
    execute_http_request,
    normalize_auth_config,
    normalize_kv_items,
    parse_curl_command,
    parse_json_body,
)


def test_normalize_kv_items_from_array():
    items = [
        {'key': 'a', 'value': '1', 'enabled': True},
        {'key': 'b', 'value': '2', 'enabled': False},
        {'key': '', 'value': '3'},
    ]
    assert normalize_kv_items(items) == {'a': '1'}


def test_normalize_kv_items_from_dict():
    assert normalize_kv_items({'X-Test': 'ok'}) == {'X-Test': 'ok'}


def test_parse_json_body_from_string():
    assert parse_json_body('{"id": 1}') == {'id': 1}


def test_normalize_auth_config_legacy_bearer():
    auth_type, auth_config = normalize_auth_config(
        {'auth_type': 'bearer', 'auth_value': 'token-123'}
    )
    assert auth_type == 'bearer'
    assert auth_config['token'] == 'token-123'


def test_normalize_auth_config_legacy_api_key():
    auth_type, auth_config = normalize_auth_config(
        {
            'auth_type': 'api_key',
            'auth_key': 'X-API-Key',
            'auth_value': 'secret',
        }
    )
    assert auth_type == 'api_key'
    assert auth_config['key_name'] == 'X-API-Key'
    assert auth_config['key_value'] == 'secret'
    assert auth_config['key_position'] == 'header'


def test_apply_auth_bearer():
    headers, params = apply_auth({}, {}, 'bearer', {'token': 'abc'}, lambda x: x)
    assert headers['Authorization'] == 'Bearer abc'
    assert params == {}


def test_apply_auth_basic():
    headers, params = apply_auth(
        {}, {}, 'basic_auth', {'username': 'user', 'password': 'pass'}, lambda x: x
    )
    assert headers['Authorization'].startswith('Basic ')
    assert params == {}


def test_apply_auth_api_key_query():
    headers, params = apply_auth(
        {},
        {},
        'api_key',
        {'key_name': 'api_key', 'key_value': 'secret', 'key_position': 'query'},
        lambda x: x,
    )
    assert params == {'api_key': 'secret'}
    assert headers == {}


def test_build_output_variables():
    outputs = build_output_variables('http_response', {'ok': True}, 200, {'x': '1'}, True)
    assert outputs['http_response'] == {'ok': True}
    assert outputs['http_response_status'] == 200
    assert outputs['http_response_headers'] == {'x': '1'}
    assert outputs['http_response_ok'] is True


def test_parse_curl_command_basic():
    parsed = parse_curl_command(
        "curl -X POST 'https://api.example.com/users' "
        "-H 'Authorization: Bearer test-token' "
        "-d '{\"name\":\"demo\"}'"
    )
    assert parsed['method'] == 'POST'
    assert parsed['url'] == 'https://api.example.com/users'
    assert parsed['auth_type'] == 'bearer'
    assert parsed['auth_config']['token'] == 'test-token'
    assert parsed['body_type'] == 'json'


def test_execute_http_request_success_json():
    mock_response = MagicMock()
    mock_response.is_success = True
    mock_response.status_code = 200
    mock_response.headers = {'content-type': 'application/json'}
    mock_response.json.return_value = {'id': 1}

    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=mock_response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    config = {
        'method': 'POST',
        'url': 'https://api.example.com',
        'headers': [{'key': 'X-Test', 'value': '1', 'enabled': True}],
        'params': [{'key': 'q', 'value': 'search', 'enabled': True}],
        'body_type': 'json',
        'body': '{"name":"demo"}',
        'auth_type': 'bearer',
        'auth_config': {'token': 'token-abc'},
        'output_variable': 'http_response',
    }

    async def _run():
        with patch('httpx.AsyncClient', return_value=mock_client):
            return await execute_http_request(config, lambda x: x)

    result = asyncio.run(_run())

    assert result['success'] is True
    assert result['output'] == {'id': 1}
    assert result['output_variables']['http_response_status'] == 200
    assert result['output_variables']['http_response_ok'] is True
    assert result['metadata']['request']['method'] == 'POST'


def test_execute_http_request_continue_on_http_error():
    mock_response = MagicMock()
    mock_response.is_success = False
    mock_response.status_code = 500
    mock_response.headers = {}
    mock_response.json.side_effect = ValueError('not json')
    mock_response.text = 'internal error'

    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=mock_response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    config = {
        'method': 'GET',
        'url': 'https://api.example.com/fail',
        'error_handling': 'continue',
        'output_variable': 'http_response',
    }

    async def _run():
        with patch('httpx.AsyncClient', return_value=mock_client):
            return await execute_http_request(config, lambda x: x)

    result = asyncio.run(_run())

    assert result['success'] is True
    assert result['output_variables']['http_response_ok'] is False
    assert result['output']['status_code'] == 500


def test_execute_http_request_stop_on_http_error():
    mock_response = MagicMock()
    mock_response.is_success = False
    mock_response.status_code = 404
    mock_response.headers = {}
    mock_response.json.return_value = {'message': 'not found'}

    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=mock_response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    config = {
        'method': 'GET',
        'url': 'https://api.example.com/missing',
        'error_handling': 'stop',
        'output_variable': 'http_response',
    }

    async def _run():
        with patch('httpx.AsyncClient', return_value=mock_client):
            return await execute_http_request(config, lambda x: x)

    result = asyncio.run(_run())

    assert result['success'] is False
    assert result['error'] == 'HTTP 404'


def test_execute_http_request_empty_url():
    async def _run():
        return await execute_http_request({'method': 'GET', 'url': '  '}, lambda x: x)

    result = asyncio.run(_run())
    assert result['success'] is False
    assert 'URL' in (result.get('error') or '')


def test_build_form_data_uses_multipart_files():
    from ai_platform.nodes.utils.http_request import build_request_body

    body_kwargs = build_request_body(
        [{'key': 'name', 'value': 'demo', 'enabled': True}],
        'form-data',
        '',
        lambda x: x,
    )
    assert 'files' in body_kwargs
    assert body_kwargs['files']['name'] == (None, 'demo')


def test_build_json_body_rejects_invalid_json_without_template():
    from ai_platform.nodes.utils.http_request import build_request_body

    body_kwargs = build_request_body('{invalid', 'json', '', lambda x: x)
    assert body_kwargs.get('_error')


def test_build_json_body_allows_template_variables():
    from ai_platform.nodes.utils.http_request import build_request_body

    body_kwargs = build_request_body(
        '{"id": "{{user_id}}"}',
        'json',
        '',
        lambda x: x.replace('{{user_id}}', '42'),
    )
    assert body_kwargs.get('json') == {'id': '42'}


def test_build_json_body_whole_template_variable():
    from ai_platform.nodes.utils.http_request import build_request_body

    body_kwargs = build_request_body(
        '{{payload}}',
        'json',
        '',
        lambda x: x.replace('{{payload}}', '{"name":"demo"}'),
    )
    assert body_kwargs.get('json') == {'name': 'demo'}


def test_execute_http_request_raise_for_status_http_error():
    import httpx

    mock_response = MagicMock()
    mock_response.is_success = False
    mock_response.status_code = 404
    mock_response.headers = {}
    mock_response.json.return_value = {'message': 'not found'}
    mock_response.text = '{"message": "not found"}'
    mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
        'Not Found',
        request=MagicMock(),
        response=mock_response,
    )

    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=mock_response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    config = {
        'method': 'GET',
        'url': 'https://api.example.com/missing',
        'error_handling': 'stop',
        'raise_for_status': True,
        'output_variable': 'http_response',
    }

    async def _run():
        with patch('httpx.AsyncClient', return_value=mock_client):
            return await execute_http_request(config, lambda x: x)

    result = asyncio.run(_run())

    assert result['success'] is False
    assert result['error'] == 'HTTP 404'
    assert result['output_variables']['http_response_status'] == 404


def test_http_node_execute_async_with_mock():
    mock_response = MagicMock()
    mock_response.is_success = True
    mock_response.status_code = 200
    mock_response.headers = {}
    mock_response.json.return_value = {'hello': 'world'}

    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=mock_response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    node = HttpNode(
        {
            'method': 'GET',
            'url': 'https://api.example.com/hello',
            'headers': [{'key': 'Accept', 'value': 'application/json'}],
            'body': '',
            'body_type': 'none',
        }
    )
    context = NodeContext()

    async def _run():
        with patch('httpx.AsyncClient', return_value=mock_client):
            return await node.execute_async(context)

    result = asyncio.run(_run())

    assert result.success is True
    assert result.output == {'hello': 'world'}
    assert result.output_variables['http_response_ok'] is True


def test_http_node_test_request_unresolved_variable_becomes_empty():
    async def _run():
        return await HttpNode.test_request(
            {
                'method': 'GET',
                'url': 'https://api.example.com/{{missing}}',
                'body_type': 'none',
            },
            {},
        )

    async def _run_mocked():
        mock_response = MagicMock()
        mock_response.is_success = True
        mock_response.status_code = 200
        mock_response.headers = {}
        mock_response.json.return_value = {'ok': True}

        mock_client = AsyncMock()
        mock_client.request = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch('httpx.AsyncClient', return_value=mock_client):
            return await _run()

    result = asyncio.run(_run_mocked())
    assert result['metadata']['request']['url'] == 'https://api.example.com/'


def test_http_node_test_request_resolves_variables():
    async def _run():
        mock_response = MagicMock()
        mock_response.is_success = True
        mock_response.status_code = 200
        mock_response.headers = {}
        mock_response.json.return_value = {'value': 'resolved'}

        mock_client = AsyncMock()
        mock_client.request = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch('httpx.AsyncClient', return_value=mock_client):
            return await HttpNode.test_request(
                {
                    'method': 'GET',
                    'url': 'https://api.example.com/{{user_id}}',
                    'body_type': 'none',
                },
                {'user_id': '42'},
            )

    result = asyncio.run(_run())
    assert result['success'] is True
    assert result['metadata']['request']['url'] == 'https://api.example.com/42'
