"""
HTTP 请求节点工具：配置归一化、认证、请求构建与响应解析。
"""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import re
import time
from typing import Any, Callable, Dict, Optional, Tuple

logger = logging.getLogger(__name__)

SENSITIVE_HEADER_KEYS = frozenset(
    {'authorization', 'x-api-key', 'api-key', 'cookie', 'set-cookie'}
)


def normalize_kv_items(items: Any) -> Dict[str, str]:
    """兼容 dict 与 [{key, value, enabled?}] 格式。"""
    if not items:
        return {}
    if isinstance(items, dict):
        return {str(k): str(v) for k, v in items.items() if k}
    if isinstance(items, list):
        result: Dict[str, str] = {}
        for item in items:
            if not isinstance(item, dict):
                continue
            if item.get('enabled') is False:
                continue
            key = str(item.get('key') or '').strip()
            if not key:
                continue
            result[key] = str(item.get('value') or '')
        return result
    return {}


def _resolve_template_value(value: Any, resolve_fn: Callable[[str], str]) -> Any:
    if isinstance(value, str):
        return resolve_fn(value)
    if isinstance(value, dict):
        return {k: _resolve_template_value(v, resolve_fn) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve_template_value(item, resolve_fn) for item in value]
    return value


def resolve_kv_items(items: Any, resolve_fn: Callable[[str], str]) -> Dict[str, str]:
    normalized = normalize_kv_items(items)
    return {k: resolve_fn(str(v)) for k, v in normalized.items()}


def normalize_auth_config(config: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """归一化认证配置，兼容旧版顶层 auth_key/auth_value 字段。"""
    auth_type = (config.get('auth_type') or 'none').strip()
    auth_config = dict(config.get('auth_config') or {})

    # 旧版 bearer
    if auth_type == 'bearer' and not auth_config.get('token'):
        legacy = config.get('auth_value') or ''
        if legacy:
            auth_config['token'] = legacy

    # 旧版 api_key
    if auth_type == 'api_key':
        if not auth_config.get('key_name') and config.get('auth_key'):
            auth_config['key_name'] = config.get('auth_key')
        if not auth_config.get('key_value') and config.get('auth_value'):
            auth_config['key_value'] = config.get('auth_value')
        auth_config.setdefault('key_position', 'header')

    return auth_type, auth_config


def apply_auth(
    headers: Dict[str, str],
    params: Dict[str, str],
    auth_type: str,
    auth_config: Dict[str, Any],
    resolve_fn: Callable[[str], str],
) -> Tuple[Dict[str, str], Dict[str, str]]:
    """应用认证到 headers / params。"""
    headers = dict(headers)
    params = dict(params)

    if auth_type in ('', 'none'):
        return headers, params

    if auth_type == 'bearer':
        token = resolve_fn(str(auth_config.get('token') or ''))
        if token:
            headers['Authorization'] = f'Bearer {token}'
        return headers, params

    if auth_type == 'basic_auth':
        username = resolve_fn(str(auth_config.get('username') or ''))
        password = resolve_fn(str(auth_config.get('password') or ''))
        if username:
            encoded = base64.b64encode(f'{username}:{password}'.encode()).decode()
            headers['Authorization'] = f'Basic {encoded}'
        return headers, params

    if auth_type == 'api_key':
        key_name = str(auth_config.get('key_name') or '').strip()
        key_value = resolve_fn(str(auth_config.get('key_value') or ''))
        key_position = auth_config.get('key_position') or 'header'
        if key_name and key_value:
            if key_position == 'query':
                params[key_name] = key_value
            else:
                headers[key_name] = key_value
        return headers, params

    return headers, params


def parse_json_body(body: Any) -> Any:
    """解析 JSON body（字符串或对象）。"""
    if body is None or body == '':
        return None
    if isinstance(body, (dict, list)):
        return body
    if isinstance(body, str):
        stripped = body.strip()
        if not stripped:
            return None
        try:
            return json.loads(stripped)
        except json.JSONDecodeError:
            return stripped
    return body


def _coerce_resolved_json_value(resolved: Any) -> Tuple[Any, Optional[str]]:
    """模板解析后若整体仍是 JSON 字符串，尝试转为对象。"""
    if not isinstance(resolved, str):
        return resolved, None
    stripped = resolved.strip()
    if not stripped:
        return None, None
    try:
        return json.loads(stripped), None
    except json.JSONDecodeError:
        return None, f'请求体不是合法的 JSON: {stripped[:120]}'


def build_request_body(
    body: Any,
    body_type: str,
    raw_content_type: str,
    resolve_fn: Callable[[str], str],
) -> Dict[str, Any]:
    """
    根据 body_type 构建 httpx 请求参数片段。
    返回可能包含 json / data / content / files 的字典。
    """
    body_type = (body_type or 'json').strip()
    if body_type == 'none':
        return {}

    if body_type == 'json':
        parsed = parse_json_body(body)
        if isinstance(body, str) and body.strip():
            stripped = body.strip()
            # 含模板变量时延后到解析后校验
            if '{{' not in stripped and '}}' not in stripped:
                try:
                    json.loads(stripped)
                except json.JSONDecodeError:
                    return {
                        '_error': f'请求体不是合法的 JSON: {stripped[:120]}',
                    }
        resolved = _resolve_template_value(parsed, resolve_fn)
        if resolved is None:
            return {}
        if isinstance(resolved, str):
            resolved, coerce_error = _coerce_resolved_json_value(resolved)
            if coerce_error:
                return {'_error': coerce_error}
        return {'json': resolved}

    if body_type == 'raw':
        if isinstance(body, str):
            content = resolve_fn(body)
        else:
            content = resolve_fn(json.dumps(body, ensure_ascii=False))
        kwargs: Dict[str, Any] = {'content': content}
        if raw_content_type:
            kwargs.setdefault('_extra_headers', {})
            kwargs['_extra_headers']['Content-Type'] = raw_content_type
        return kwargs

    if body_type == 'x-www-form-urlencoded':
        kv = normalize_kv_items(body if isinstance(body, list) else body)
        resolved = {k: resolve_fn(v) for k, v in kv.items()}
        return {'data': resolved} if resolved else {}

    if body_type == 'form-data':
        kv = normalize_kv_items(body if isinstance(body, list) else body)
        resolved = {k: resolve_fn(v) for k, v in kv.items()}
        if not resolved:
            return {}
        # httpx multipart: (None, value) 表示普通表单字段
        return {'files': {k: (None, v) for k, v in resolved.items()}}

    # 默认按 json 处理
    resolved = _resolve_template_value(parse_json_body(body), resolve_fn)
    if resolved is None:
        return {}
    return {'json': resolved}


def parse_response_body(response: Any) -> Any:
    try:
        return response.json()
    except Exception:
        return response.text


def build_output_variables(
    output_variable: str,
    response_data: Any,
    status_code: int,
    response_headers: Dict[str, str],
    is_ok: bool,
) -> Dict[str, Any]:
    name = (output_variable or 'http_response').strip() or 'http_response'
    return {
        name: response_data,
        f'{name}_status': status_code,
        f'{name}_headers': response_headers,
        f'{name}_ok': is_ok,
    }


def mask_sensitive_headers(
    headers: Dict[str, str],
    auth_type: str = '',
    auth_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    masked: Dict[str, str] = {}
    sensitive_keys = set(SENSITIVE_HEADER_KEYS)
    if auth_type == 'api_key' and auth_config:
        key_name = str(auth_config.get('key_name') or '').strip()
        if key_name:
            sensitive_keys.add(key_name.lower())

    for key, value in headers.items():
        if key.lower() in sensitive_keys:
            masked[key] = '***'
        else:
            masked[key] = value
    return masked


def build_request_preview(
    method: str,
    url: str,
    headers: Dict[str, str],
    params: Dict[str, str],
    body_kwargs: Dict[str, Any],
    body_type: str,
    auth_type: str = '',
    auth_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    preview_body: Any = None
    if 'json' in body_kwargs:
        preview_body = body_kwargs['json']
    elif 'data' in body_kwargs:
        preview_body = body_kwargs['data']
    elif 'files' in body_kwargs:
        preview_body = {
            key: value[1] if isinstance(value, tuple) and len(value) > 1 else value
            for key, value in body_kwargs['files'].items()
        }
    elif 'content' in body_kwargs:
        preview_body = body_kwargs['content']

    preview_headers = dict(headers)
    extra_headers = body_kwargs.get('_extra_headers') or {}
    preview_headers.update(extra_headers)

    masked_params = dict(params)
    if auth_type == 'api_key' and auth_config and auth_config.get('key_position') == 'query':
        key_name = str(auth_config.get('key_name') or '').strip()
        if key_name and key_name in masked_params:
            masked_params[key_name] = '***'

    return {
        'method': method,
        'url': url,
        'headers': mask_sensitive_headers(preview_headers, auth_type, auth_config),
        'params': masked_params,
        'body_type': body_type,
        'body': preview_body,
    }


async def execute_http_request(
    config: Dict[str, Any],
    resolve_fn: Callable[[str], str],
    *,
    client_factory: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    执行 HTTP 请求，返回统一结果字典。
    供 HttpNode 与测试 API 复用。
    """
    import httpx

    method = (config.get('method') or 'GET').upper()
    url = resolve_fn(str(config.get('url') or '')).strip()
    if not url:
        return {
            'success': False,
            'error': 'URL 不能为空',
            'elapsed_time': 0,
            'metadata': {'error': 'URL 不能为空'},
        }

    body_type = config.get('body_type')
    if not body_type:
        body_type = 'none' if method in ('GET', 'DELETE', 'HEAD') else 'json'
    raw_content_type = str(config.get('raw_content_type') or 'text/plain')
    timeout = float(config.get('timeout') or 30)
    connect_timeout = config.get('connect_timeout')
    read_timeout = config.get('read_timeout')
    retry_count = int(config.get('retry_count') or 0)
    retry_interval_ms = int(config.get('retry_interval_ms') or 1000)
    error_handling = config.get('error_handling') or 'stop'
    raise_for_status = bool(config.get('raise_for_status'))
    verify_ssl = config.get('verify_ssl', True)
    follow_redirects = config.get('follow_redirects', True)
    output_variable = (config.get('output_variable') or 'http_response').strip() or 'http_response'

    headers = resolve_kv_items(config.get('headers'), resolve_fn)
    params = resolve_kv_items(config.get('params'), resolve_fn)

    auth_type, auth_config = normalize_auth_config(config)
    headers, params = apply_auth(headers, params, auth_type, auth_config, resolve_fn)

    if method in ('GET', 'DELETE', 'HEAD'):
        body_kwargs: Dict[str, Any] = {}
    else:
        body_kwargs = build_request_body(
            config.get('body'),
            body_type,
            raw_content_type,
            resolve_fn,
        )
    if body_kwargs.get('_error'):
        return {
            'success': False,
            'error': body_kwargs['_error'],
            'elapsed_time': 0,
            'metadata': {'error': body_kwargs['_error']},
        }
    extra_headers = body_kwargs.pop('_extra_headers', None) or {}
    headers.update(extra_headers)

    request_preview = build_request_preview(
        method, url, headers, params, body_kwargs, body_type, auth_type, auth_config,
    )

    if connect_timeout is not None or read_timeout is not None:
        timeout_config = httpx.Timeout(
            timeout=timeout,
            connect=float(connect_timeout) if connect_timeout is not None else timeout,
            read=float(read_timeout) if read_timeout is not None else timeout,
        )
    else:
        timeout_config = timeout

    start_time = time.time()
    last_error: Optional[str] = None
    response = None

    async def _do_request(client: httpx.AsyncClient) -> httpx.Response:
        request_kwargs: Dict[str, Any] = {
            'method': method,
            'url': url,
            'headers': headers,
            'params': params,
        }
        request_kwargs.update(body_kwargs)
        return await client.request(**request_kwargs)

    for attempt in range(retry_count + 1):
        try:
            if client_factory is not None:
                client = client_factory()
                response = await _do_request(client)
            else:
                async with httpx.AsyncClient(
                    verify=verify_ssl,
                    follow_redirects=follow_redirects,
                    timeout=timeout_config,
                ) as client:
                    response = await _do_request(client)

            if raise_for_status:
                response.raise_for_status()
            break
        except httpx.HTTPStatusError as exc:
            response = exc.response
            last_error = str(exc)
            break
        except Exception as exc:
            last_error = str(exc)
            logger.warning('HTTP 请求失败 (attempt %s/%s): %s', attempt + 1, retry_count + 1, exc)
            if attempt < retry_count:
                await asyncio.sleep(retry_interval_ms / 1000.0)
            else:
                elapsed_time = int((time.time() - start_time) * 1000)
                if error_handling == 'continue':
                    error_payload = {
                        'ok': False,
                        'status_code': None,
                        'body': None,
                        'error': last_error,
                    }
                    return {
                        'success': True,
                        'output': error_payload,
                        'output_variables': build_output_variables(
                            output_variable,
                            error_payload,
                            0,
                            {},
                            False,
                        ),
                        'elapsed_time': elapsed_time,
                        'metadata': {
                            'request': request_preview,
                            'response': {'error': last_error},
                            'error': last_error,
                        },
                    }
                return {
                    'success': False,
                    'error': last_error,
                    'elapsed_time': elapsed_time,
                    'metadata': {'request': request_preview, 'error': last_error},
                }

    elapsed_time = int((time.time() - start_time) * 1000)
    response_data = parse_response_body(response)
    response_headers = dict(response.headers)
    is_ok = response.is_success

    if not is_ok and error_handling == 'continue':
        error_payload = {
            'ok': False,
            'status_code': response.status_code,
            'body': response_data,
            'error': f'HTTP {response.status_code}',
        }
        return {
            'success': True,
            'output': error_payload,
            'output_variables': build_output_variables(
                output_variable,
                error_payload,
                response.status_code,
                response_headers,
                False,
            ),
            'elapsed_time': elapsed_time,
            'metadata': {
                'request': request_preview,
                'response': {
                    'status_code': response.status_code,
                    'headers': response_headers,
                    'content_type': response.headers.get('content-type'),
                    'elapsed_ms': elapsed_time,
                },
            },
        }

    return {
        'success': is_ok or error_handling == 'continue',
        'output': response_data,
        'output_variables': build_output_variables(
            output_variable,
            response_data,
            response.status_code,
            response_headers,
            is_ok,
        ),
        'elapsed_time': elapsed_time,
        'metadata': {
            'request': request_preview,
            'response': {
                'status_code': response.status_code,
                'headers': response_headers,
                'content_type': response.headers.get('content-type'),
                'elapsed_ms': elapsed_time,
            },
        },
        'error': None if is_ok else f'HTTP {response.status_code}',
    }


def parse_curl_command(curl_text: str) -> Dict[str, Any]:
    """从 cURL 命令解析基础 HTTP 配置（简化实现）。"""
    text = (curl_text or '').strip()
    if not text:
        return {}

    config: Dict[str, Any] = {
        'method': 'GET',
        'url': '',
        'headers': [],
        'params': [],
        'body': '',
        'body_type': 'none',
        'auth_type': 'none',
        'auth_config': {},
    }

    method_match = re.search(r"-X\s+(['\"]?)(GET|POST|PUT|DELETE|PATCH)\1", text, re.I)
    if method_match:
        config['method'] = method_match.group(2).upper()

    url_match = re.search(r"curl\s+(?:[^'\"]+\s+)?(['\"])(https?://[^'\"]+)\1", text, re.I)
    if not url_match:
        url_match = re.search(r"(https?://[^\s'\"\\]+)", text)
        config['url'] = url_match.group(1) if url_match else ''
    else:
        config['url'] = url_match.group(2)

    for header_match in re.finditer(r"-H\s+(['\"])([^'\"]+)\1", text):
        header_line = header_match.group(2)
        if ':' in header_line:
            key, value = header_line.split(':', 1)
            key = key.strip()
            value = value.strip()
            if key.lower() == 'authorization' and value.lower().startswith('bearer '):
                config['auth_type'] = 'bearer'
                config['auth_config'] = {'token': value[7:].strip()}
            else:
                config['headers'].append({'key': key, 'value': value, 'enabled': True})

    data_match = re.search(r"(?:--data-raw|--data|-d)\s+(['\"])([\s\S]*?)\1", text)
    if data_match:
        body = data_match.group(2)
        config['body'] = body
        config['body_type'] = 'json'
        if config['method'] == 'GET':
            config['method'] = 'POST'

    return config
