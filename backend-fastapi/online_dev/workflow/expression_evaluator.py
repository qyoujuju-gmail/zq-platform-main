"""
工作流引擎 — 条件表达式求值器
结构化 DSL: {field, operator, value} + AND/OR 逻辑组合
禁用 eval() 和 simpleeval，所有运算在 Python 内实现。
"""
from typing import Any, Dict, List, Union

# 支持的 11 种 operator
OPERATORS = {
    "eq",          # 等于
    "ne",          # 不等于
    "gt",          # 大于
    "gte",         # 大于等于
    "lt",          # 小于
    "lte",         # 小于等于
    "in",          # 包含在列表中
    "not_in",      # 不在列表中
    "contains",    # 字符串包含
    "starts_with", # 字符串前缀
    "ends_with",   # 字符串后缀
}


def evaluate_condition(condition: Dict[str, Any], context: Dict[str, Any]) -> bool:
    """
    求值单个条件。

    条件格式: {"field": "formData.amount", "operator": "gt", "value": 10000}
    context:  表单数据 dict，如 {"formData": {"amount": 50000}}
    """
    field = condition.get("field", "")
    operator = condition.get("operator", "")
    value = condition.get("value")

    if operator not in OPERATORS:
        raise ValueError(f"不支持的 operator: {operator}")

    # 从 context 中按 "formData.amount" 路径取值
    field_value = _resolve_field(field, context)

    return _compare(field_value, operator, value)


def evaluate_expression(expression: Dict[str, Any], context: Dict[str, Any]) -> bool:
    """
    求值完整条件表达式（支持嵌套 AND/OR）。

    表达式格式:
    {
        "logic": "AND",
        "conditions": [
            {"field": "formData.amount", "operator": "gt", "value": 10000},
            {"field": "formData.type", "operator": "eq", "value": "采购"}
        ]
    }
    """
    logic = expression.get("logic", "AND").upper()
    conditions = expression.get("conditions", [])

    if not conditions:
        return True

    results = []
    for cond in conditions:
        if "logic" in cond and "conditions" in cond:
            # 嵌套表达式，递归求值
            results.append(evaluate_expression(cond, context))
        else:
            results.append(evaluate_condition(cond, context))

    if logic == "AND":
        return all(results)
    elif logic == "OR":
        return any(results)
    else:
        raise ValueError(f"不支持的逻辑运算符: {logic}")


def _resolve_field(field_path: str, context: Dict[str, Any]) -> Any:
    """按点分路径从 context 取值，如 'formData.amount' -> context['formData']['amount']"""
    parts = field_path.split(".")
    current = context
    for part in parts:
        if isinstance(current, dict):
            current = current.get(part)
        else:
            return None
    return current


def _compare(field_value: Any, operator: str, expected: Any) -> bool:
    """执行比较运算"""
    if operator == "eq":
        return field_value == expected
    elif operator == "ne":
        return field_value != expected
    elif operator == "gt":
        return _to_number(field_value) > _to_number(expected)
    elif operator == "gte":
        return _to_number(field_value) >= _to_number(expected)
    elif operator == "lt":
        return _to_number(field_value) < _to_number(expected)
    elif operator == "lte":
        return _to_number(field_value) <= _to_number(expected)
    elif operator == "in":
        return field_value in _ensure_list(expected)
    elif operator == "not_in":
        return field_value not in _ensure_list(expected)
    elif operator == "contains":
        return str(expected) in str(field_value)
    elif operator == "starts_with":
        return str(field_value).startswith(str(expected))
    elif operator == "ends_with":
        return str(field_value).endswith(str(expected))
    return False


def _ensure_list(value: Any) -> list:
    """确保值是列表（字符串视为单元素列表）"""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _to_number(value: Any) -> Union[int, float]:
    """安全转数字，非数字返回 0"""
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
