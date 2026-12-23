#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""数据源 API 请求体构建与错误信息测试"""
from core.data_source.service import DataSourceService


def test_build_api_body_form_data_uses_multipart_files():
    kwargs = DataSourceService._build_api_body_kwargs(
        'form-data',
        {'name': 'demo', 'token': '{app_code}'},
        {'app_code': 'abc123'},
    )
    assert 'files' in kwargs
    assert kwargs['files']['name'] == (None, 'demo')
    assert kwargs['files']['token'] == (None, 'abc123')


def test_build_api_body_raw_supports_string_body():
    kwargs = DataSourceService._build_api_body_kwargs(
        'raw',
        'company={name}',
        {'name': '测试公司'},
    )
    assert kwargs['content'] == 'company=测试公司'.encode('utf-8')


def test_build_api_body_json_replaces_placeholders():
    kwargs = DataSourceService._build_api_body_kwargs(
        'json',
        {'com': '{company_name}'},
        {'company_name': '示例公司'},
    )
    assert kwargs['json'] == {'com': '示例公司'}


class _FakeResponse:
    def __init__(self, status_code: int, reason_phrase: str, text: str = '', headers=None):
        self.status_code = status_code
        self.reason_phrase = reason_phrase
        self.text = text
        self.headers = headers or {}


def test_format_http_error_uses_header_when_body_empty():
    resp = _FakeResponse(
        400,
        'Bad Request',
        '',
        {'x-ca-error-message': "Parameter `com` is required"},
    )
    message = DataSourceService._format_http_error(resp)
    assert 'Parameter `com` is required' in message


def test_apply_auth_api_key_to_query():
    headers = {}
    query_params = {}
    DataSourceService._apply_auth(
        headers,
        'api_key',
        {
            'key_name': 'Authorization',
            'key_value': 'APPCODE demo',
            'key_position': 'query',
        },
        {},
        query_params,
    )
    assert headers == {}
    assert query_params['Authorization'] == 'APPCODE demo'
