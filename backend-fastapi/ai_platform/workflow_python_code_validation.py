"""工作流 Python 代码节点沙箱校验（执行前 / AI 生成 / 前端保持一致）"""

from __future__ import annotations

import ast
import re
from typing import Optional

_FORBIDDEN_MARKERS = (
    'import os',
    'import sys',
    'import subprocess',
    'from os',
    'from sys',
    'open(',
    'eval(',
    'exec(',
    'compile(',
)

_ALLOWED_IMPORT_PATTERN = re.compile(r'^import\s+(json|re|math)\b')
_ALLOWED_FROM_IMPORT_PATTERN = re.compile(r'^from\s+(json|re|math)\b')

_FORBIDDEN_DUNDER_ATTRS = frozenset({
    '__class__',
    '__bases__',
    '__subclasses__',
    '__globals__',
    '__code__',
    '__builtins__',
    '__import__',
    '__dict__',
    '__getattribute__',
    '__setattr__',
    '__delattr__',
    '__mro__',
    '__init__',
    '__reduce__',
    '__reduce_ex__',
    '__loader__',
    '__spec__',
})


class _WorkflowCodeSafetyVisitor(ast.NodeVisitor):
    def visit_Attribute(self, node: ast.Attribute) -> None:
        attr = node.attr
        if isinstance(attr, str) and attr.startswith('__') and attr.endswith('__'):
            raise ValueError(f'不允许访问属性: {attr}')
        self.generic_visit(node)


def validate_workflow_python_code(code: str) -> Optional[str]:
    """校验代码是否允许在沙箱中执行，失败时返回错误信息。"""
    if not code or not str(code).strip():
        return '代码不能为空'

    lowered = code.lower()
    for marker in _FORBIDDEN_MARKERS:
        if marker in lowered:
            return f'代码包含禁止的操作: {marker}'

    for line in code.splitlines():
        stripped = line.strip()
        if stripped.startswith('import ') and not _ALLOWED_IMPORT_PATTERN.match(stripped):
            return f'不允许的 import: {stripped}'
        if stripped.startswith('from ') and not _ALLOWED_FROM_IMPORT_PATTERN.match(stripped):
            return f'不允许的 from import: {stripped}'

    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return f'Python 语法错误: {exc.msg}'

    try:
        _WorkflowCodeSafetyVisitor().visit(tree)
    except ValueError as exc:
        return str(exc)

    return None


def is_valid_workflow_python_code(code: str) -> bool:
    return validate_workflow_python_code(code) is None
