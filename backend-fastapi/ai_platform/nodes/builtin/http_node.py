"""
HTTP 请求节点
"""
import asyncio
import logging
from typing import Any, Dict

from ..base import BaseNode, NodeContext, NodeResult
from ..registry import NodeRegistry
from ..utils.http_request import execute_http_request

logger = logging.getLogger(__name__)


@NodeRegistry.register
class HttpNode(BaseNode):
    """
    HTTP 请求节点

    发送 HTTP 请求并获取响应
    """

    node_type = 'http'
    node_name = 'HTTP 请求'
    node_category = 'data'
    node_icon = 'globe'
    node_description = '发送 HTTP 请求并获取响应'

    inputs = [
        {
            'name': 'url',
            'type': 'string',
            'description': '请求 URL',
        },
        {
            'name': 'body',
            'type': 'object',
            'description': '请求体',
        },
    ]

    outputs = [
        {
            'name': 'response',
            'type': 'object',
            'description': '响应数据',
        },
        {
            'name': 'status_code',
            'type': 'number',
            'description': '状态码',
        },
        {
            'name': 'headers',
            'type': 'object',
            'description': '响应头',
        },
        {
            'name': 'ok',
            'type': 'boolean',
            'description': '是否 2xx',
        },
    ]

    def execute(self, context: NodeContext) -> NodeResult:
        """同步执行入口（委托 async）。"""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures

                with concurrent.futures.ThreadPoolExecutor() as pool:
                    future = pool.submit(asyncio.run, self.execute_async(context))
                    return future.result()
            return loop.run_until_complete(self.execute_async(context))
        except RuntimeError:
            return asyncio.run(self.execute_async(context))

    async def execute_async(self, context: NodeContext) -> NodeResult:
        """异步执行 HTTP 请求。"""
        try:
            result = await execute_http_request(
                self.config,
                context.resolve_template,
            )
            return NodeResult(
                success=result['success'],
                output=result.get('output'),
                output_variables=result.get('output_variables') or {},
                elapsed_time=result.get('elapsed_time', 0),
                metadata=result.get('metadata') or {},
                error=result.get('error'),
            )
        except Exception as exc:
            logger.exception('HTTP 节点执行失败: %s', exc)
            return NodeResult(success=False, error=str(exc))

    @classmethod
    async def test_request(
        cls,
        config: Dict[str, Any],
        mock_variables: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        """节点测试：使用 mock 变量解析模板。"""
        variables = mock_variables or {}

        def resolve_fn(template: str) -> str:
            import re

            result = template or ''

            def replacer(match: re.Match) -> str:
                expr = match.group(1).strip()
                if expr in variables:
                    val = variables[expr]
                    return str(val) if val is not None else ''
                if '.' in expr:
                    parts = expr.split('.')
                    current: Any = variables.get(parts[0])
                    for part in parts[1:]:
                        if isinstance(current, dict):
                            current = current.get(part)
                        else:
                            current = None
                            break
                    if current is not None:
                        return str(current)
                # 测试模式下未解析变量替换为空，避免非法 URL
                return ''

            pattern = r'\{\{([^}]+)\}\}'
            return re.sub(pattern, replacer, result)

        return await execute_http_request(config, resolve_fn)

    @classmethod
    def get_config_schema(cls) -> Dict[str, Any]:
        """获取配置 Schema"""
        return {
            'type': 'object',
            'properties': {
                'method': {
                    'type': 'string',
                    'title': '请求方法',
                    'enum': ['GET', 'POST', 'PUT', 'DELETE', 'PATCH'],
                    'default': 'GET',
                },
                'url': {
                    'type': 'string',
                    'title': 'URL',
                    'description': '支持变量引用，如 {{api_url}}',
                },
                'headers': {
                    'type': 'array',
                    'title': '请求头',
                },
                'params': {
                    'type': 'array',
                    'title': 'URL 参数',
                },
                'auth_type': {
                    'type': 'string',
                    'enum': ['none', 'bearer', 'basic_auth', 'api_key'],
                    'default': 'none',
                },
                'auth_config': {
                    'type': 'object',
                    'title': '认证配置',
                },
                'body_type': {
                    'type': 'string',
                    'enum': ['none', 'json', 'form-data', 'x-www-form-urlencoded', 'raw'],
                    'default': 'json',
                },
                'body': {
                    'title': '请求体',
                },
                'raw_content_type': {
                    'type': 'string',
                    'default': 'text/plain',
                },
                'timeout': {
                    'type': 'integer',
                    'title': '超时时间（秒）',
                    'default': 30,
                },
                'connect_timeout': {
                    'type': 'number',
                    'title': '连接超时（秒）',
                },
                'read_timeout': {
                    'type': 'number',
                    'title': '读取超时（秒）',
                },
                'retry_count': {
                    'type': 'integer',
                    'default': 0,
                },
                'retry_interval_ms': {
                    'type': 'integer',
                    'default': 1000,
                },
                'error_handling': {
                    'type': 'string',
                    'enum': ['stop', 'continue'],
                    'default': 'stop',
                },
                'raise_for_status': {
                    'type': 'boolean',
                    'default': False,
                },
                'verify_ssl': {
                    'type': 'boolean',
                    'default': True,
                },
                'follow_redirects': {
                    'type': 'boolean',
                    'default': True,
                },
                'output_variable': {
                    'type': 'string',
                    'title': '输出变量名',
                    'default': 'http_response',
                },
            },
            'required': ['url'],
        }
