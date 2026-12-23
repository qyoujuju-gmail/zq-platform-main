"""
代码执行节点
"""
import concurrent.futures
import logging
import time
from typing import Any, Dict

from ai_platform.code_node_runtime import build_code_node_main_inputs
from ai_platform.workflow_python_code_validation import validate_workflow_python_code

from ..base import BaseNode, NodeContext, NodeResult
from ..registry import NodeRegistry

logger = logging.getLogger(__name__)

MAX_CODE_LOG_LINES = 200
MAX_CODE_LOG_CHARS = 50_000


def _create_safe_print(logs: list[str]):
    """创建沙箱内可用的 print/log，输出写入 logs 列表。"""

    truncated = {'value': False}

    def safe_print(*args, sep=' ', end='\n'):
        if truncated['value']:
            return
        line = sep.join(str(arg) for arg in args) + (end if end is not None else '')
        # 保留空行
        for part in line.splitlines() or ['']:
            if truncated['value']:
                return
            if logs and len(logs) >= MAX_CODE_LOG_LINES:
                truncated['value'] = True
                logs.append('... [日志行数已达上限，后续输出已忽略]')
                return
            current_len = sum(len(item) + 1 for item in logs)
            if current_len + len(part) > MAX_CODE_LOG_CHARS:
                truncated['value'] = True
                logs.append('... [日志输出已截断]')
                return
            logs.append(part)

    return safe_print


def _create_upstream_lookup(initial_variables: Dict[str, Any]):
    """创建 upstream(node_id, key) 读取指定上游节点输出。"""

    lookup_source: Dict[str, Any] = {'map': dict(initial_variables or {})}

    def upstream(node_id: str, key: str, source: Any = None) -> Any:
        data = source if isinstance(source, dict) else lookup_source['map']
        if not isinstance(data, dict):
            return None

        node_id_text = str(node_id or '').strip()
        key_text = str(key or '').strip()
        if not node_id_text or not key_text:
            return None

        node_outputs = data.get(f'_node_{node_id_text}')
        if isinstance(node_outputs, dict) and key_text in node_outputs:
            return node_outputs.get(key_text)
        return data.get(key_text)

    def set_lookup_map(data: Dict[str, Any]) -> None:
        lookup_source['map'] = data

    return upstream, set_lookup_map


@NodeRegistry.register
class CodeNode(BaseNode):
    """
    代码执行节点
    
    执行 Python 代码片段
    """
    
    node_type = 'code'
    node_name = '代码'
    node_category = 'logic'
    node_icon = 'code'
    node_description = '执行 Python 代码片段'
    
    inputs = [
        {
            'name': 'inputs',
            'type': 'object',
            'description': '输入变量',
        },
    ]
    
    outputs = [
        {
            'name': 'result',
            'type': 'any',
            'description': '执行结果',
        },
    ]
    
    # 安全的内置函数白名单
    SAFE_BUILTINS = {
        'abs', 'all', 'any', 'bool', 'dict', 'enumerate', 'filter',
        'float', 'int', 'isinstance', 'len', 'list', 'map', 'max', 'min',
        'range', 'round', 'set', 'sorted', 'str', 'sum', 'tuple', 'type',
        'zip', 'True', 'False', 'None',
        'Exception', 'BaseException', 'ValueError', 'TypeError', 'KeyError',
        'IndexError', 'AttributeError', 'LookupError', 'RuntimeError',
        'hasattr',
    }
    
    def execute(self, context: NodeContext) -> NodeResult:
        """执行代码（线程池隔离，防止死循环卡死主流程）"""
        timeout = self._resolve_timeout(self.config.get('timeout', 30))
        return self._run_with_timeout(context, timeout)

    @classmethod
    def test_execute(
        cls,
        config: Dict[str, Any],
        mock_variables: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        """编辑器内测试代码节点配置，不写入 workflow run。"""
        node = cls(config or {})
        variables = dict(mock_variables or {})
        user_input = variables.get('user_input', '')
        context = NodeContext(
            variables=variables,
            user_input=str(user_input or ''),
        )
        timeout = node._resolve_timeout(config.get('timeout', 30))
        result = node._run_with_timeout(context, timeout)
        metadata = result.metadata or {}
        return {
            'success': result.success,
            'output': result.output,
            'output_variables': result.output_variables,
            'elapsed_time': result.elapsed_time,
            'error': result.error,
            'logs': metadata.get('logs') or [],
        }

    @staticmethod
    def _resolve_timeout(timeout: Any) -> int:
        try:
            value = int(timeout)
        except (TypeError, ValueError):
            value = 30
        return max(1, min(value, 300))

    def _run_with_timeout(self, context: NodeContext, timeout: int) -> NodeResult:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            future = executor.submit(self._execute_sync, context)
            try:
                return future.result(timeout=timeout)
            except concurrent.futures.TimeoutError:
                future.cancel()
                return NodeResult(
                    success=False,
                    error=f'代码执行超时（{timeout}秒），请检查是否存在死循环',
                    elapsed_time=timeout * 1000,
                )

    def _execute_sync(self, context: NodeContext) -> NodeResult:
        """同步执行代码（在子线程中运行）"""
        start_time = time.time()
        logs: list[str] = []
        safe_print = _create_safe_print(logs)
        upstream, set_upstream_lookup = _create_upstream_lookup(context.variables)

        try:
            code = self.config.get('code', '')
            input_variables = self.config.get('inputs', []) or self.config.get('input_variables', [])
            output_variable = self.config.get('output_variable', 'result')
            
            if not code:
                return NodeResult(
                    success=False,
                    error='代码不能为空',
                )

            validation_error = validate_workflow_python_code(code)
            if validation_error:
                return NodeResult(
                    success=False,
                    error=validation_error,
                )
            
            safe_builtins = {
                k: getattr(__builtins__, k) if hasattr(__builtins__, k) else __builtins__[k]
                for k in self.SAFE_BUILTINS
                if hasattr(__builtins__, k) or k in __builtins__
            }

            def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
                top_level = str(name or '').split('.')[0]
                if top_level not in ('json', 're', 'math'):
                    raise ImportError(f"不允许导入模块: {name}")
                return __import__(name, globals, locals, fromlist, level)

            safe_builtins['__import__'] = _safe_import

            safe_globals = {
                '__builtins__': safe_builtins,
            }
            
            import json
            import re
            import math
            safe_globals['json'] = json
            safe_globals['re'] = re
            safe_globals['math'] = math
            safe_globals['print'] = safe_print
            safe_globals['log'] = safe_print
            safe_globals['upstream'] = upstream

            exec_namespace: Dict[str, Any] = dict(safe_globals)
            for var_config in input_variables:
                if isinstance(var_config, dict):
                    var_name = str(var_config.get('variable', '') or '').strip()
                    default_value = var_config.get('default_value', None)
                    if var_name:
                        value = context.get_variable(var_name)
                        if value is not None:
                            exec_namespace[var_name] = value
                        elif default_value is not None and str(default_value) != '':
                            exec_namespace[var_name] = context.resolve_template(str(default_value))
                        else:
                            exec_namespace[var_name] = None
                elif isinstance(var_config, str):
                    var_name = var_config.strip()
                    if var_name:
                        exec_namespace[var_name] = context.get_variable(var_name)
            
            exec_namespace['user_input'] = context.user_input
            exec_namespace['variables'] = context.variables.copy()
            
            exec(code, exec_namespace)
            
            if 'main' in exec_namespace and callable(exec_namespace['main']):
                inputs_dict = build_code_node_main_inputs(
                    context_variables=context.variables,
                    user_input=context.user_input,
                    input_variables=input_variables,
                    exec_namespace=exec_namespace,
                )
                set_upstream_lookup(inputs_dict)
                main_result = exec_namespace['main'](inputs_dict)
                if isinstance(main_result, dict):
                    result = main_result.get('result', main_result)
                else:
                    result = main_result
            else:
                result = exec_namespace.get('result', None)
            
            elapsed_time = int((time.time() - start_time) * 1000)
            
            return NodeResult(
                success=True,
                output=result,
                output_variables={output_variable: result},
                elapsed_time=elapsed_time,
                metadata={'logs': logs},
            )

        except Exception as e:
            logger.exception(f'代码节点执行失败: {e}')
            elapsed_time = int((time.time() - start_time) * 1000)
            return NodeResult(
                success=False,
                error=str(e),
                elapsed_time=elapsed_time,
                metadata={'logs': logs},
            )
    
    @classmethod
    def get_config_schema(cls) -> Dict[str, Any]:
        """获取配置 Schema"""
        return {
            'type': 'object',
            'properties': {
                'code': {
                    'type': 'string',
                    'title': '代码',
                    'description': 'Python 代码，推荐使用 def main(inputs) 并 return {"result": ...}',
                    'format': 'code',
                    'default': 'def main(inputs):\n    return {"result": inputs.get("user_input")}',
                },
                'inputs': {
                    'type': 'array',
                    'title': '输入变量',
                    'items': {
                        'type': 'object',
                        'properties': {
                            'variable': {'type': 'string'},
                            'default_value': {'type': 'string'},
                        },
                    },
                    'description': '传入代码的变量名及默认值',
                },
                'input_variables': {
                    'type': 'array',
                    'title': '输入变量（兼容旧配置）',
                    'items': {'type': 'string'},
                    'description': '需要传入代码的变量名列表',
                },
                'output_variable': {
                    'type': 'string',
                    'title': '输出变量名',
                    'default': 'result',
                },
                'timeout': {
                    'type': 'integer',
                    'title': '超时时间（秒）',
                    'default': 30,
                    'minimum': 1,
                    'maximum': 300,
                },
            },
            'required': ['code'],
        }
