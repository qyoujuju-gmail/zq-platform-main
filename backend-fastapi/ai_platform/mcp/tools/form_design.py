"""表单设计态 MCP 工具（二期预览 + 三期受控落库）。"""
from __future__ import annotations

import json
from typing import Any, Dict, List, NoReturn, Optional, Tuple

from ai_platform.mcp.protocol import McpCallContext, McpToolError, ToolSpec, coerce_int
from ai_platform.nodes.base import NodeContext
from ai_platform.nodes.builtin.form_list_design_node import FormListDesignNode
from core.database_connection.resolver import ConnectionResolver
from core.database_connection.service import DatabaseConnectionService
from online_dev.form_manager.ai_service import FormAIService
from online_dev.form_manager.service import FormService, FormServiceException

MAX_JSON_CHARS = 16000
MAX_SQL_CHARS = 4000


SPECS: List[ToolSpec] = [
    ToolSpec(
        name="zq_list_db_connections",
        description=(
            "列出可用数据库连接（含系统 default）。返回 code/name/db_type/status，不含密码。"
            "设计表结构前先调用以确认 db_connection。"
        ),
        risk="design",
        parameters={
            "type": "object",
            "properties": {
                "application_id": {
                    "type": "string",
                    "description": "按应用过滤自定义连接；省略则列主应用连接",
                },
                "page": {"type": "integer", "default": 1},
                "page_size": {"type": "integer", "default": 50},
            },
        },
    ),
    ToolSpec(
        name="zq_preview_schema",
        description=(
            "根据自然语言需求生成表结构预览（不建表）。返回 thought、table_configs、schema_snapshot。"
            "确认后可用 zq_create_tables 落库。"
        ),
        risk="design",
        parameters={
            "type": "object",
            "properties": {
                "user_description": {"type": "string", "description": "业务需求描述"},
                "model_id": {"type": "string", "description": "LLM 模型 ID"},
                "db_connection": {
                    "type": "string",
                    "default": "default",
                    "description": "数据库连接 code",
                },
                "database": {"type": "string", "description": "数据库名"},
                "schema_name": {"type": "string", "description": "Schema 名"},
                "form_type": {
                    "type": "string",
                    "default": "normal",
                    "description": "表单类型，默认 normal",
                },
                "conversation_history": {
                    "type": "array",
                    "description": "多轮对话历史 [{role, content}]",
                    "items": {"type": "object"},
                },
                "current_schema": {
                    "type": "object",
                    "description": "当前表结构快照，用于多轮修改",
                },
            },
            "required": ["user_description", "model_id"],
        },
    ),
    ToolSpec(
        name="zq_preview_form_ui",
        description=(
            "根据 table_configs 预览表单 UI（不落库）。"
            "若同时提供 user_description 与 model_id 则走对话式生成，否则走规则生成。"
        ),
        risk="design",
        parameters={
            "type": "object",
            "properties": {
                "table_configs": {
                    "type": "array",
                    "description": "来自 zq_preview_schema 的表配置",
                    "items": {"type": "object"},
                },
                "form_name": {"type": "string"},
                "form_code": {"type": "string"},
                "user_description": {
                    "type": "string",
                    "description": "可选：对话式 UI 调整描述",
                },
                "model_id": {"type": "string", "description": "对话式生成时必填"},
                "conversation_history": {
                    "type": "array",
                    "items": {"type": "object"},
                },
                "current_form_ui": {"type": "object"},
            },
            "required": ["table_configs"],
        },
    ),
    ToolSpec(
        name="zq_validate_form_tables",
        description=(
            "校验主/子表在目标连接上是否已存在，建表或创建表单前建议调用。"
            "可传 table_configs，或显式传 db_config/db_connection/main_table 等。"
        ),
        risk="design",
        parameters={
            "type": "object",
            "properties": {
                "table_configs": {
                    "type": "array",
                    "items": {"type": "object"},
                },
                "db_config": {"type": "string", "description": "连接 code，默认 default"},
                "db_connection": {
                    "type": "string",
                    "description": "db_config 别名，与其它设计工具参数名一致",
                },
                "main_table": {"type": "string"},
                "main_table_schema": {"type": "string"},
                "main_table_database": {"type": "string"},
                "schema_name": {"type": "string", "description": "main_table_schema 别名"},
                "database": {"type": "string", "description": "main_table_database 别名"},
                "sub_tables": {
                    "type": "array",
                    "items": {"type": "object"},
                },
                "form_config": {"type": "object"},
            },
        },
    ),
    ToolSpec(
        name="zq_create_tables",
        description=(
            "按 table_configs 在目标库建表。if_exists 仅允许 error|skip，禁止 replace。"
            "默认 if_exists=error；create_schema_if_not_exists 默认 true。"
        ),
        risk="schema",
        parameters={
            "type": "object",
            "properties": {
                "table_configs": {
                    "type": "array",
                    "items": {"type": "object"},
                },
                "db_connection": {"type": "string", "default": ""},
                "db_config": {"type": "string", "description": "db_connection 别名"},
                "database": {"type": "string", "default": ""},
                "schema_name": {"type": "string", "default": ""},
                "if_exists": {
                    "type": "string",
                    "enum": ["error", "skip"],
                    "default": "error",
                },
                "create_schema_if_not_exists": {
                    "type": "boolean",
                    "default": True,
                },
            },
            "required": ["table_configs"],
        },
    ),
    ToolSpec(
        name="zq_create_form_draft",
        description=(
            "创建 draft 状态在线表单（不发布）。form_code 已存在则报错不覆盖。"
            "未传 form_ui_design 时会按 table_configs 规则生成 UI 与列表配置。"
        ),
        risk="schema",
        parameters={
            "type": "object",
            "properties": {
                "form_name": {"type": "string"},
                "form_code": {"type": "string"},
                "application_id": {"type": "string"},
                "table_configs": {
                    "type": "array",
                    "items": {"type": "object"},
                },
                "form_ui_design": {
                    "type": "object",
                    "description": "可选；省略则规则生成",
                },
                "db_connection": {"type": "string", "default": "default"},
                "db_config": {"type": "string", "description": "db_connection 别名"},
                "database": {"type": "string", "description": "覆盖主表 database"},
                "schema_name": {"type": "string", "description": "覆盖主表 schema"},
                "form_type": {"type": "string", "default": "normal"},
                "description": {"type": "string", "default": ""},
            },
            "required": ["form_name", "form_code", "table_configs"],
        },
    ),
]


def _truncate(value: Any) -> Any:
    text = json.dumps(value, ensure_ascii=False, default=str)
    if len(text) <= MAX_JSON_CHARS:
        return value
    if isinstance(value, dict):
        for list_key in ("table_configs", "items", "sql_statements"):
            if isinstance(value.get(list_key), list):
                items = list(value[list_key])
                while items:
                    payload = {
                        **value,
                        list_key: items,
                        "truncated": True,
                        "returned": len(items),
                    }
                    encoded = json.dumps(payload, ensure_ascii=False, default=str)
                    if len(encoded) <= MAX_JSON_CHARS:
                        return payload
                    items.pop()
                return {
                    **value,
                    list_key: [],
                    "truncated": True,
                    "returned": 0,
                    "preview": text[:MAX_JSON_CHARS],
                }
    return {"truncated": True, "preview": text[:MAX_JSON_CHARS]}


def _truncate_sql_list(statements: Any) -> Any:
    if not isinstance(statements, list):
        return statements
    result: List[Any] = []
    for stmt in statements:
        if isinstance(stmt, str) and len(stmt) > MAX_SQL_CHARS:
            result.append(stmt[:MAX_SQL_CHARS] + "…(truncated)")
        else:
            result.append(stmt)
    return result


def _fail(code: str, message: str) -> NoReturn:
    raise McpToolError(code, message)


def _require_str(args: Dict[str, Any], key: str) -> str:
    value = args.get(key)
    if value is None or str(value).strip() == "":
        _fail("invalid_args", f"缺少参数: {key}")
    return str(value).strip()


async def _ensure_api_permission(
    ctx: McpCallContext,
    *,
    api_path: str,
    http_method: str,
) -> None:
    """对齐对应 HTTP API 的权限校验（超管放行）。"""
    if ctx.is_superuser:
        return
    from utils.permission import check_api_permission

    ok, err = await check_api_permission(
        ctx.db,
        ctx.user_id,
        role_id=ctx.role_ids[0] if ctx.role_ids else None,
        is_superuser=False,
        request_path=api_path,
        http_method=http_method,
        role_ids=ctx.role_ids or None,
    )
    if not ok:
        _fail("forbidden", err or f"缺少接口权限: {http_method} {api_path}")


def _main_and_subs(
    table_configs: List[Dict[str, Any]],
) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]]]:
    main = next(
        (t for t in table_configs if isinstance(t, dict) and t.get("type") == "main"),
        None,
    )
    if not main:
        main = next((t for t in table_configs if isinstance(t, dict)), None)
    explicit_subs = [
        t for t in table_configs if isinstance(t, dict) and t.get("type") == "sub"
    ]
    if explicit_subs:
        return main, explicit_subs
    subs = [t for t in table_configs if isinstance(t, dict) and t is not main]
    return main, subs


def _normalize_table_configs(table_configs: List[Any]) -> List[Dict[str, Any]]:
    """补齐 type=main/sub，与 FormAIService.create_tables / generate_form_ui 对齐。"""
    configs: List[Dict[str, Any]] = [
        dict(item) for item in table_configs if isinstance(item, dict)
    ]
    if not configs:
        _fail("invalid_args", "table_configs 不能为空")
    main, subs = _main_and_subs(configs)
    if not main:
        _fail("invalid_args", "table_configs 缺少主表")
    main["type"] = "main"
    for sub in subs:
        sub["type"] = "sub"
    return configs


def _resolve_db_config(args: Dict[str, Any], meta: Optional[Dict[str, Any]] = None) -> str:
    meta = meta or {}
    return (
        (args.get("db_config") or "").strip()
        or (args.get("db_connection") or "").strip()
        or str(meta.get("dbName") or "").strip()
        or "default"
    )


async def list_db_connections(args: Dict[str, Any], ctx: McpCallContext) -> Dict[str, Any]:
    """列出可用连接（含系统 default），不含密钥。对齐 get_manager_configs 语义。"""
    await _ensure_api_permission(
        ctx,
        api_path="/api/core/database-connection/get/all",
        http_method="GET",
    )
    application_id = (args.get("application_id") or "").strip() or None
    # page/page_size 保留兼容，实际一次返回全部启用连接（数量通常很少）
    _ = coerce_int(args.get("page"), 1, min_value=1)
    _ = coerce_int(args.get("page_size"), 50, min_value=1, max_value=100)

    items: List[Dict[str, Any]] = []
    try:
        default_info = ConnectionResolver.default_connection_info()
        items.append(
            {
                "code": "default",
                "name": default_info.display_name or default_info.database or "default",
                "db_type": default_info.db_type,
                "status": True,
                "is_system": True,
            }
        )
    except Exception:  # noqa: BLE001
        items.append(
            {
                "code": "default",
                "name": "default",
                "db_type": "",
                "status": True,
                "is_system": True,
            }
        )

    rows = await DatabaseConnectionService.get_all_enabled(
        ctx.db,
        application_id=application_id,
    )
    for row in rows:
        items.append(
            {
                "code": row.code,
                "name": row.name,
                "db_type": row.db_type,
                "status": bool(row.status),
                "is_system": bool(row.is_system),
                "application_id": row.application_id,
            }
        )
    return {
        "items": items,
        "total": len(items),
    }


async def preview_schema(args: Dict[str, Any], ctx: McpCallContext) -> Dict[str, Any]:
    await _ensure_api_permission(
        ctx,
        api_path="/api/online_dev/form/ai/generate-schema",
        http_method="POST",
    )
    user_description = _require_str(args, "user_description")
    model_id = _require_str(args, "model_id")
    try:
        result = await FormAIService.generate_schema(
            ctx.db,
            user_description=user_description,
            model_id=model_id,
            db_connection=(args.get("db_connection") or "default").strip() or "default",
            database=(args.get("database") or "").strip(),
            schema_name=(args.get("schema_name") or "").strip(),
            form_type=(args.get("form_type") or "normal").strip() or "normal",
            conversation_history=args.get("conversation_history") or [],
            current_schema=args.get("current_schema"),
        )
    except ValueError as exc:
        _fail("preview_failed", str(exc))
    except Exception as exc:  # noqa: BLE001
        _fail("preview_failed", str(exc))
    return _truncate(result)


async def preview_form_ui(args: Dict[str, Any], ctx: McpCallContext) -> Dict[str, Any]:
    table_configs_raw = args.get("table_configs")
    if not isinstance(table_configs_raw, list) or not table_configs_raw:
        _fail("invalid_args", "table_configs 不能为空")
    form_name = (args.get("form_name") or "").strip()
    form_code = (args.get("form_code") or "").strip()
    user_description = (args.get("user_description") or "").strip()
    model_id = (args.get("model_id") or "").strip()
    use_chat = bool(user_description and model_id)
    await _ensure_api_permission(
        ctx,
        api_path=(
            "/api/online_dev/form/ai/generate-form-ui-chat"
            if use_chat
            else "/api/online_dev/form/ai/generate-form-ui"
        ),
        http_method="POST",
    )
    table_configs = _normalize_table_configs(table_configs_raw)
    try:
        if use_chat:
            result = await FormAIService.generate_form_ui_chat(
                ctx.db,
                user_description=user_description,
                model_id=model_id,
                table_configs=table_configs,
                form_name=form_name,
                form_code=form_code,
                conversation_history=args.get("conversation_history") or [],
                current_form_ui=args.get("current_form_ui"),
            )
        else:
            result = await FormAIService.generate_form_ui(
                ctx.db,
                table_configs=table_configs,
                form_name=form_name,
                form_code=form_code,
            )
    except ValueError as exc:
        _fail("preview_failed", str(exc))
    except Exception as exc:  # noqa: BLE001
        _fail("preview_failed", str(exc))

    form_ui = result.get("form_ui_design") or {}
    items = result.get("items") or form_ui.get("items") or []
    summary = {
        "thought": result.get("thought", ""),
        "form_ui_design": form_ui,
        "items": items,
        "item_count": len(items) if isinstance(items, list) else 0,
        "field_count": result.get("field_count"),
        "group_count": result.get("group_count"),
    }
    return _truncate(summary)


def _validate_payload_from_args(args: Dict[str, Any]) -> Dict[str, Any]:
    table_configs_raw = args.get("table_configs")
    if isinstance(table_configs_raw, list) and table_configs_raw:
        table_configs = _normalize_table_configs(table_configs_raw)
        main, subs = _main_and_subs(table_configs)
        if not main:
            _fail("invalid_args", "table_configs 缺少主表")
        meta = main.get("meta") or {}
        db_config = _resolve_db_config(args, meta)
        schema_override = (args.get("schema_name") or args.get("main_table_schema") or "").strip()
        database_override = (
            args.get("database") or args.get("main_table_database") or ""
        ).strip()
        sub_payload = []
        for sub in subs:
            sub_meta = sub.get("meta") or {}
            sub_payload.append(
                {
                    "table_name": sub.get("tableName") or sub.get("table_name") or "",
                    "table_schema": sub_meta.get("schema")
                    or schema_override
                    or meta.get("schema")
                    or "",
                    "table_database": sub_meta.get("database")
                    or database_override
                    or meta.get("database")
                    or "",
                }
            )
        form_config = args.get("form_config") or {"tableConfigs": table_configs}
        return {
            "db_config": db_config,
            "main_table": main.get("tableName") or main.get("table_name") or "",
            "main_table_schema": schema_override or meta.get("schema") or "",
            "main_table_database": database_override or meta.get("database") or "",
            "sub_tables": args.get("sub_tables") or sub_payload,
            "form_config": form_config,
        }

    db_config = _resolve_db_config(args)
    main_table = (args.get("main_table") or "").strip()
    if not main_table:
        _fail("invalid_args", "请提供 table_configs 或 main_table")
    return {
        "db_config": db_config,
        "main_table": main_table,
        "main_table_schema": (
            args.get("schema_name") or args.get("main_table_schema") or ""
        ).strip(),
        "main_table_database": (
            args.get("database") or args.get("main_table_database") or ""
        ).strip(),
        "sub_tables": args.get("sub_tables") or [],
        "form_config": args.get("form_config") or {},
    }


async def validate_form_tables(args: Dict[str, Any], ctx: McpCallContext) -> Dict[str, Any]:
    await _ensure_api_permission(
        ctx,
        api_path="/api/online_dev/form/validate-tables",
        http_method="POST",
    )
    payload = _validate_payload_from_args(args)
    try:
        result = await FormService.validate_form_tables(ctx.db, payload)
    except Exception as exc:  # noqa: BLE001
        _fail("validate_failed", str(exc))
    return result


async def create_tables(args: Dict[str, Any], ctx: McpCallContext) -> Dict[str, Any]:
    await _ensure_api_permission(
        ctx,
        api_path="/api/online_dev/form/ai/create-tables",
        http_method="POST",
    )
    table_configs_raw = args.get("table_configs")
    if not isinstance(table_configs_raw, list) or not table_configs_raw:
        _fail("invalid_args", "table_configs 不能为空")
    table_configs = _normalize_table_configs(table_configs_raw)
    if_exists = (args.get("if_exists") or "error").strip().lower() or "error"
    if if_exists == "replace":
        _fail("forbidden", "MCP 禁止 if_exists=replace，仅允许 error 或 skip")
    if if_exists not in ("error", "skip"):
        _fail("invalid_args", "if_exists 仅允许 error 或 skip")
    create_schema = args.get("create_schema_if_not_exists")
    if create_schema is None:
        create_schema = True
    try:
        result = await FormAIService.create_tables(
            ctx.db,
            table_configs=table_configs,
            db_connection=(args.get("db_connection") or args.get("db_config") or "").strip(),
            database=(args.get("database") or "").strip(),
            schema_name=(args.get("schema_name") or "").strip(),
            if_exists=if_exists,
            create_schema_if_not_exists=bool(create_schema),
        )
    except ValueError as exc:
        _fail("create_tables_failed", str(exc))
    except Exception as exc:  # noqa: BLE001
        _fail("create_tables_failed", str(exc))

    payload = {
        "created_tables": result.get("created_tables") or [],
        "skipped_tables": result.get("skipped_tables") or [],
        "errors": result.get("errors") or [],
        "sql_statements": _truncate_sql_list(result.get("sql_statements") or []),
        "all_tables_ready": result.get("all_tables_ready"),
    }
    return _truncate(payload)


async def _generate_list_config(
    ctx: McpCallContext,
    *,
    form_ui_design: Dict[str, Any],
    database_design: Dict[str, Any],
) -> Dict[str, Any]:
    node = FormListDesignNode()
    node.config = {
        "form_ui_design": form_ui_design,
        "database_design": database_design,
        "auto_query_fields": True,
        "auto_columns": True,
        "container_type": "drawer",
        "page_size": 20,
        "show_index": True,
        "show_selection": True,
        "enable_export": True,
        "enable_import": False,
        "require_confirmation": False,
    }
    context = NodeContext(
        workflow_run_id="temp_mcp_form_list_design",
        node_config=node.config,
        variables={},
        db_session=ctx.db,
    )
    result = node.execute(context)
    if not result.success:
        raise ValueError(result.error or "列表配置生成失败")
    return result.output or {}


def _build_sub_tables_for_create(
    table_configs: List[Dict[str, Any]], main: Dict[str, Any]
) -> List[Dict[str, Any]]:
    _, subs = _main_and_subs(table_configs)
    main_meta = main.get("meta") or {}
    result = []
    for idx, sub in enumerate(subs):
        meta = sub.get("meta") or {}
        result.append(
            {
                "table_name": sub.get("tableName") or sub.get("table_name") or "",
                "table_schema": meta.get("schema") or main_meta.get("schema") or "",
                "table_database": meta.get("database") or main_meta.get("database") or "",
                "alias": sub.get("alias") or sub.get("tableName") or "",
                "foreign_key": sub.get("foreignKey") or sub.get("foreign_key") or "",
                "related_field": sub.get("relatedField") or sub.get("related_field") or "id",
                "relation_type": sub.get("relationType") or sub.get("relation_type") or "one-to-many",
                "sort": idx,
            }
        )
    return [s for s in result if s.get("table_name")]


async def create_form_draft(args: Dict[str, Any], ctx: McpCallContext) -> Dict[str, Any]:
    await _ensure_api_permission(
        ctx,
        api_path="/api/online_dev/form",
        http_method="POST",
    )
    form_name = _require_str(args, "form_name")
    form_code = _require_str(args, "form_code")
    table_configs_raw = args.get("table_configs")
    if not isinstance(table_configs_raw, list) or not table_configs_raw:
        _fail("invalid_args", "table_configs 不能为空")
    table_configs = _normalize_table_configs(table_configs_raw)

    main, _subs = _main_and_subs(table_configs)
    if not main:
        _fail("invalid_args", "table_configs 缺少主表")

    meta = dict(main.get("meta") or {})
    schema_name = (args.get("schema_name") or "").strip() or meta.get("schema") or ""
    database = (args.get("database") or "").strip() or meta.get("database") or ""
    if schema_name:
        meta["schema"] = schema_name
    if database:
        meta["database"] = database
    main["meta"] = meta

    db_connection = _resolve_db_config(args, meta)
    main_table = main.get("tableName") or main.get("table_name") or ""
    if not main_table:
        _fail("invalid_args", "主表名不能为空")

    # 先查重，避免生成 UI 后再失败
    from sqlalchemy import select
    from online_dev.form_manager.model import FormMeta
    from online_dev.form_manager.views_config import sync_views_config_from_list_config

    exists_row = (
        await ctx.db.execute(
            select(FormMeta.id).where(
                FormMeta.code == form_code,
                FormMeta.is_deleted == False,  # noqa: E712
            ).limit(1)
        )
    ).scalar_one_or_none()
    if exists_row:
        _fail("form_exists", f"表单编码已存在: {form_code}")

    form_ui_design = args.get("form_ui_design")
    try:
        if not isinstance(form_ui_design, dict) or not form_ui_design.get("items"):
            ui_result = await FormAIService.generate_form_ui(
                ctx.db,
                table_configs=table_configs,
                form_name=form_name,
                form_code=form_code,
            )
            form_ui_design = ui_result.get("form_ui_design") or {}

        table_for_list = FormAIService._to_create_table_format(main)
        table_meta = dict(table_for_list.get("meta") or {})
        table_meta.setdefault("dbName", db_connection)
        if schema_name:
            table_meta["schema"] = schema_name
        if database:
            table_meta["database"] = database
        table_for_list["meta"] = table_meta
        table_for_list["type"] = "main"

        database_design = {
            "type": "main",
            "table": table_for_list,
            "dbConfig": db_connection,
        }
        list_config = await _generate_list_config(
            ctx,
            form_ui_design=form_ui_design,
            database_design=database_design,
        )
        views_config = sync_views_config_from_list_config({}, list_config)

        form_config = {
            "items": form_ui_design.get("items", []),
            "labelWidth": form_ui_design.get("labelWidth", 100),
            "labelPosition": form_ui_design.get("labelPosition", "right"),
            "size": form_ui_design.get("size", "default"),
            "tableConfigs": table_configs,
        }
        if form_ui_design.get("layout"):
            form_config["layout"] = form_ui_design["layout"]

        application_id = (args.get("application_id") or "").strip() or None
        form_data = {
            "application_id": application_id,
            "name": form_name,
            "code": form_code,
            "form_type": (args.get("form_type") or "normal").strip() or "normal",
            "description": (args.get("description") or "").strip(),
            "db_config": db_connection,
            "main_table": main_table,
            "main_table_schema": schema_name,
            "main_table_database": database,
            "form_config": form_config,
            "list_config": list_config,
            "views_config": views_config,
            "sub_tables": _build_sub_tables_for_create(table_configs, main),
        }
        form = await FormService.create(ctx.db, form_data, user_id=ctx.user_id)
        # 硬约束：MCP 仅创建 draft，绝不发布
        if (form.status or "").lower() != "draft":
            form.status = "draft"
            await ctx.db.flush()
            await ctx.db.commit()
            await ctx.db.refresh(form)
    except FormServiceException as exc:
        message = str(exc)
        if "已存在" in message:
            _fail("form_exists", message)
        _fail("create_form_failed", message)
    except ValueError as exc:
        _fail("create_form_failed", str(exc))
    except Exception as exc:  # noqa: BLE001
        _fail("create_form_failed", str(exc))

    return {
        "form_id": form.id,
        "form_code": form.code,
        "form_name": form.name,
        "status": form.status or "draft",
        "application_id": form.application_id,
        "main_table": form.main_table,
        "db_config": form.db_config,
    }


HANDLERS = {
    "zq_list_db_connections": list_db_connections,
    "zq_preview_schema": preview_schema,
    "zq_preview_form_ui": preview_form_ui,
    "zq_validate_form_tables": validate_form_tables,
    "zq_create_tables": create_tables,
    "zq_create_form_draft": create_form_draft,
}
