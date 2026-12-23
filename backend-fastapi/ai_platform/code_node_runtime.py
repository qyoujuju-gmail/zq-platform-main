"""Build clean main(inputs) payload for workflow code node execution."""

from __future__ import annotations

from typing import Any, Dict, Iterable, Set


def collect_configured_input_names(input_variables: Iterable[Any]) -> Set[str]:
    names: Set[str] = set()
    for var_config in input_variables:
        if isinstance(var_config, dict):
            name = str(var_config.get('variable', '') or '').strip()
        elif isinstance(var_config, str):
            name = var_config.strip()
        else:
            continue
        if name:
            names.add(name)
    return names


def build_code_node_main_inputs(
    *,
    context_variables: Dict[str, Any],
    user_input: Any,
    input_variables: Iterable[Any],
    exec_namespace: Dict[str, Any],
) -> Dict[str, Any]:
    """仅包含工作流变量与配置的输入变量，避免注入 runtime helper。"""
    inputs_dict = dict(context_variables or {})
    inputs_dict['user_input'] = user_input

    for name in collect_configured_input_names(input_variables):
        if name in exec_namespace:
            inputs_dict[name] = exec_namespace[name]

    return inputs_dict
