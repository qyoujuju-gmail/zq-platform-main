#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
从表单 tableConfigs 解析单列主键字段名与新增策略。

兼容：无配置 / 无 isPrimaryKey 时回退 pk_field=id、pk_strategy=auto_uuid。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

PK_STRATEGY_AUTO_UUID = "auto_uuid"
PK_STRATEGY_DB_DEFAULT = "db_default"
PK_STRATEGY_FORM_FIELD = "form_field"

VALID_PK_STRATEGIES = frozenset(
    {
        PK_STRATEGY_AUTO_UUID,
        PK_STRATEGY_DB_DEFAULT,
        PK_STRATEGY_FORM_FIELD,
    }
)

DEFAULT_PK_FIELD = "id"
DEFAULT_PK_STRATEGY = PK_STRATEGY_AUTO_UUID


def _normalize_strategy(raw: Any, pk_field: str) -> str:
    if isinstance(raw, str) and raw.strip() in VALID_PK_STRATEGIES:
        return raw.strip()
    # 未显式配置时：id → auto_uuid；其他列 → form_field
    if pk_field == DEFAULT_PK_FIELD:
        return DEFAULT_PK_STRATEGY
    return PK_STRATEGY_FORM_FIELD


def resolve_pk_from_fields(
    fields: Optional[List[Dict[str, Any]]],
    pk_strategy: Any = None,
) -> Tuple[str, str]:
    """
    从 fields[].isPrimaryKey 推导主键列。

    Returns:
        (pk_field, pk_strategy)
    """
    pk_names: List[str] = []
    for field in fields or []:
        if not isinstance(field, dict):
            continue
        name = (field.get("name") or "").strip()
        if not name:
            continue
        if field.get("isPrimaryKey") is True:
            pk_names.append(name)

    if len(pk_names) == 1:
        pk_field = pk_names[0]
    elif len(pk_names) > 1:
        # 复合主键不支持：优先 id，否则取第一个并依赖校验拦截
        pk_field = DEFAULT_PK_FIELD if DEFAULT_PK_FIELD in pk_names else pk_names[0]
    else:
        pk_field = DEFAULT_PK_FIELD

    return pk_field, _normalize_strategy(pk_strategy, pk_field)


def resolve_table_pk(table_config: Optional[Dict[str, Any]]) -> Tuple[str, str]:
    """解析单个 tableConfig 的主键与策略。"""
    if not isinstance(table_config, dict):
        return DEFAULT_PK_FIELD, DEFAULT_PK_STRATEGY
    return resolve_pk_from_fields(
        table_config.get("fields"),
        table_config.get("pkStrategy"),
    )


def find_main_table_config(
    form_config: Optional[Dict[str, Any]],
    main_table: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    configs = (form_config or {}).get("tableConfigs") or []
    if not isinstance(configs, list):
        return None
    for cfg in configs:
        if not isinstance(cfg, dict):
            continue
        if cfg.get("type") == "main":
            return cfg
    if main_table:
        for cfg in configs:
            if isinstance(cfg, dict) and cfg.get("tableName") == main_table:
                return cfg
    return None


def find_sub_table_config(
    form_config: Optional[Dict[str, Any]],
    table_name: str,
) -> Optional[Dict[str, Any]]:
    configs = (form_config or {}).get("tableConfigs") or []
    if not isinstance(configs, list):
        return None
    for cfg in configs:
        if not isinstance(cfg, dict):
            continue
        if cfg.get("tableName") == table_name:
            return cfg
    return None


def resolve_main_pk(
    form_config: Optional[Dict[str, Any]],
    main_table: Optional[str] = None,
) -> Tuple[str, str]:
    return resolve_table_pk(find_main_table_config(form_config, main_table))


def resolve_sub_pk_map(
    form_config: Optional[Dict[str, Any]],
    sub_table_names: Optional[List[str]] = None,
) -> Dict[str, Tuple[str, str]]:
    """
    子表名 → (pk_field, pk_strategy)。
    未出现在 tableConfigs 的子表回退 id/auto_uuid。
    """
    result: Dict[str, Tuple[str, str]] = {}
    configs = (form_config or {}).get("tableConfigs") or []
    if isinstance(configs, list):
        for cfg in configs:
            if not isinstance(cfg, dict):
                continue
            if cfg.get("type") == "main":
                continue
            name = (cfg.get("tableName") or "").strip()
            if not name:
                continue
            result[name] = resolve_table_pk(cfg)

    for name in sub_table_names or []:
        if name and name not in result:
            result[name] = (DEFAULT_PK_FIELD, DEFAULT_PK_STRATEGY)
    return result


def validate_table_pk_config(
    table_config: Optional[Dict[str, Any]],
    *,
    table_label: str = "表",
) -> List[str]:
    """返回校验错误文案列表（空表示通过）。

    兼容旧配置：未标记主键且存在 id 列时，视为合法（运行时回退 id）。
    """
    errors: List[str] = []
    if not isinstance(table_config, dict):
        return errors
    fields = table_config.get("fields") or []
    pk_names = [
        (f.get("name") or "").strip()
        for f in fields
        if isinstance(f, dict) and f.get("isPrimaryKey") is True and (f.get("name") or "").strip()
    ]
    field_names = {
        (f.get("name") or "").strip()
        for f in fields
        if isinstance(f, dict) and (f.get("name") or "").strip()
    }
    table_name = table_config.get("tableName") or table_label
    if len(pk_names) == 0:
        # 无标记：有 id 列则兼容；无字段定义也不强拦（旧包/空配置）
        if field_names and DEFAULT_PK_FIELD not in field_names:
            errors.append(
                f"{table_name}: 未标记主键且无 id 列，请勾选唯一主键字段"
            )
    elif len(pk_names) > 1:
        errors.append(
            f"{table_name}: 不支持复合主键，当前标记了 {len(pk_names)} 个主键列: {', '.join(pk_names)}"
        )

    strategy = table_config.get("pkStrategy")
    if strategy is not None and strategy != "" and strategy not in VALID_PK_STRATEGIES:
        errors.append(f"{table_name}: 无效的主键生成策略 {strategy!r}")

    return errors


def db_supports_db_default_strategy(db_type: str) -> bool:
    """db_default 取回生成主键的方言支持情况。"""
    return (db_type or "").lower() in {
        "postgresql",
        "postgres",
        "mysql",
        "mariadb",
        "sqlserver",
        "mssql",
    }
