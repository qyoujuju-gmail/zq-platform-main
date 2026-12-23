#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""应用导入导出编排层"""
from __future__ import annotations

import asyncio
import copy
import json
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.knowledge import import_export as kb_import_export
from ai_platform.services import agent_import_export, workflow_import_export
from core.application.collect_resources import collect_resource_ids
from core.application.dependency_graph import (
    application_to_export_dict,
    build_import_order,
    extract_dependencies,
    find_missing_dependencies,
    make_ref,
    parse_ref,
    sanitize_document_export,
    sanitize_print_export,
    sanitize_report_export,
    split_blocking_missing_dependencies,
    find_similar_connection_code_pairs,
    collect_database_connection_codes,
)
from core.application.import_export_schema import (
    ApplicationCheckResult,
    ApplicationExportOptions,
    ApplicationImportPreview,
    ApplicationImportRequest,
    ApplicationImportResult,
    ConflictItem,
    DependencyRef,
    FormImportDefaults,
    ImportItemResult,
    ImportLogEntry,
    ImportTaskStatus,
    ResourceCheckItem,
    WarningItem,
)
from core.application.model import Application
from core.application.package_builder import build_package, parse_package, validate_package_format
from core.application.package_constants import (
    ALL_RESOURCE_TYPES,
    PASSWORD_REDACTED,
    RESOURCE_MENU,
)
from core.application.package_store import (
    append_task_item,
    append_task_log,
    create_task,
    get_package,
    get_task,
    remove_package,
    store_package,
    update_task,
)
from core.application.service import ApplicationService
from core.data_source import import_export as data_source_import_export
from core.dict import import_export as dict_import_export
from core.menu import import_export as menu_import_export
from core.ui_config import import_export as ui_config_import_export
from online_dev.form_manager.service import FormService
from online_dev.page_manager.service import PageService
from scheduler import import_export as scheduler_import_export
from core.database_manager.ddl_builder import normalize_db_type

logger = logging.getLogger(__name__)

# 始终异步导入，避免 HTTP 长时间阻塞超时；进度通过 task 轮询
ASYNC_IMPORT_THRESHOLD = 0


async def _record_task_item(task_id: Optional[str], result: ImportItemResult) -> None:
    if not task_id:
        return
    await append_task_item(task_id, result.model_dump())
    await append_task_log(
        task_id,
        ref=result.ref,
        status=result.status,
        message=result.message or "",
    )


@dataclass
class ImportContext:
    application_id: str
    mode: str
    user_id: Optional[str] = None
    connection_map: Dict[str, str] = field(default_factory=dict)
    connection_passwords: Dict[str, str] = field(default_factory=dict)
    resource_actions: Dict[str, str] = field(default_factory=dict)
    rename_map: Dict[str, str] = field(default_factory=dict)
    form_defaults: FormImportDefaults = field(default_factory=FormImportDefaults)
    code_map: Dict[str, Dict[str, str]] = field(default_factory=dict)
    # 本次导入自动建表新建的物理表，失败回滚时尽力 DROP
    created_physical_tables: List[Dict[str, Any]] = field(default_factory=list)
    # 源端为 published 的资源，待菜单导入后再恢复发布（表单/页面/流程）
    pending_publish: List[Dict[str, Any]] = field(default_factory=list)
    # overwrite：暂存旧应用 {id, original_code}，成功后再硬删，失败则恢复
    parked_overwrite: Optional[Dict[str, str]] = None


def _skip_on_conflict(ctx: ImportContext) -> bool:
    """合并模式遇到全局编码冲突时跳过；新建模式通过 appCode_ 前缀全量重建"""
    return ctx.mode == "merge"


def _build_app_code_prefix_rename_map(pkg, target_code: str) -> Dict[str, str]:
    """新建导入：为包内所有资源编码添加 {appCode}_ 前缀"""
    app_code = (target_code or "").strip()
    if not app_code:
        return {}
    prefix = f"{app_code}_"
    rename_map: Dict[str, str] = {}
    for item in pkg.resource_index:
        rtype = item.get("type") or ""
        code = item.get("code") or ""
        if not rtype or not code or code == "_all" or rtype == RESOURCE_MENU:
            continue
        rename_map[make_ref(rtype, code)] = f"{prefix}{code}"
    return rename_map


def _remap_code_ref(ctx: ImportContext, resource_type: str, code: str) -> str:
    if not code:
        return code
    return ctx.rename_map.get(make_ref(resource_type, code), code)


def _remap_workflow_flow_definition_codes(flow_definition: Any, ctx: ImportContext) -> None:
    """社区版已移除业务工作流，跳过流程定义重映射。"""
    return


def _apply_cross_resource_refs(resource_type: str, data: dict, ctx: ImportContext) -> None:
    """将 rename_map / connection_map 应用到资源内嵌的跨资源编码引用"""
    if resource_type == "data_source":
        db_conn = (data.get("db_connection") or "").strip()
        if db_conn:
            data["db_connection"] = ctx.connection_map.get(db_conn, _remap_code_ref(ctx, "database_connection", db_conn))

    if resource_type == "workflow":
        form_code = (data.get("form_code") or "").strip()
        if form_code:
            data["form_code"] = _remap_code_ref(ctx, "form", form_code)
        doc_codes = data.get("document_template_codes") or []
        if doc_codes:
            data["document_template_codes"] = [
                _remap_code_ref(ctx, "document", str(c)) for c in doc_codes if c
            ]
        print_codes = data.get("print_template_codes") or []
        if print_codes:
            data["print_template_codes"] = [
                _remap_code_ref(ctx, "print", str(c)) for c in print_codes if c
            ]
        _remap_workflow_flow_definition_codes(data.get("flow_definition"), ctx)

    if resource_type == "form":
        for key in ("list_config", "form_config", "views_config"):
            if key in data:
                _remap_form_nested_code_refs(data.get(key), ctx)

    if resource_type == "print":
        for dataset in data.get("datasets") or []:
            if not isinstance(dataset, dict):
                continue
            form_code = (dataset.get("form_code") or "").strip()
            if form_code:
                dataset["form_code"] = _remap_code_ref(ctx, "form", form_code)
            ds_code = (dataset.get("data_source_code") or "").strip()
            if ds_code:
                dataset["data_source_code"] = _remap_code_ref(ctx, "data_source", ds_code)

    if resource_type == "document":
        form_code = (data.get("form_code") or "").strip()
        if form_code:
            data["form_code"] = _remap_code_ref(ctx, "form", form_code)
        workflow_code = (data.get("workflow_code") or "").strip()
        if workflow_code:
            data["workflow_code"] = _remap_code_ref(ctx, "workflow", workflow_code)

    if resource_type == "report":
        for dataset in data.get("datasets") or []:
            if not isinstance(dataset, dict):
                continue
            ds_code = (dataset.get("data_source_code") or dataset.get("dataSourceCode") or "").strip()
            if ds_code:
                mapped = _remap_code_ref(ctx, "data_source", ds_code)
                dataset["data_source_code"] = mapped
                dataset.pop("data_source_id", None)
                dataset.pop("dataSourceId", None)

    if resource_type == "page":
        page_config = data.get("page_config")
        if isinstance(page_config, dict):
            for widget in page_config.get("widgets") or []:
                if not isinstance(widget, dict):
                    continue
                props = widget.get("props")
                if isinstance(props, dict):
                    form_code = (props.get("formCode") or "").strip()
                    if form_code:
                        props["formCode"] = _remap_code_ref(ctx, "form", form_code)
                    opt_ds = (props.get("optionDataSourceCode") or "").strip()
                    if opt_ds:
                        props["optionDataSourceCode"] = _remap_code_ref(ctx, "data_source", opt_ds)
                    if widget.get("type") == "quick-links":
                        for menu in props.get("menus") or []:
                            if not isinstance(menu, dict):
                                continue
                            path = menu.get("path")
                            if isinstance(path, str) and path:
                                menu["path"] = _remap_route_path(path, ctx)
                            menu.pop("id", None)
                data_source = widget.get("dataSource")
                if isinstance(data_source, dict):
                    ds_code = (data_source.get("dataSourceCode") or "").strip()
                    if ds_code:
                        data_source["dataSourceCode"] = _remap_code_ref(ctx, "data_source", ds_code)

    if resource_type == "agent":
        workflow_code = (data.get("workflow_code") or "").strip()
        if workflow_code:
            data["workflow_code"] = _remap_code_ref(ctx, "ai_workflow", workflow_code)
        kb_codes = data.get("knowledge_base_codes") or []
        if kb_codes:
            data["knowledge_base_codes"] = [
                _remap_code_ref(ctx, "knowledge_base", str(c)) for c in kb_codes if c
            ]

    if resource_type == "ai_workflow":
        definition = data.get("definition")
        if isinstance(definition, dict):
            for node in definition.get("nodes") or []:
                if not isinstance(node, dict):
                    continue
                node_data = node.get("data")
                if not isinstance(node_data, dict):
                    continue
                subflow_code = (node_data.get("subflow_code") or "").strip()
                if subflow_code:
                    node_data["subflow_code"] = _remap_code_ref(ctx, "ai_workflow", subflow_code)
                kb_codes = node_data.get("knowledge_base_codes") or []
                if kb_codes:
                    node_data["knowledge_base_codes"] = [
                        _remap_code_ref(ctx, "knowledge_base", str(c)) for c in kb_codes if c
                    ]

    if resource_type == "screen":
        screen_config = data.get("screen_config")
        if isinstance(screen_config, dict):
            _remap_screen_nested_code_refs(screen_config, ctx)

    if resource_type == "scheduler_job":
        kwargs = data.get("task_kwargs")
        if isinstance(kwargs, str) and kwargs.strip():
            try:
                kwargs = json.loads(kwargs)
            except Exception:
                kwargs = None
        if isinstance(kwargs, dict):
            workflow_code = (kwargs.get("workflow_code") or "").strip()
            if workflow_code:
                kwargs["workflow_code"] = _remap_code_ref(
                    ctx, "ai_workflow", workflow_code
                )
            data["task_kwargs"] = kwargs


def _remap_screen_nested_code_refs(node: Any, ctx: ImportContext) -> None:
    """重映射大屏配置中的数据源编码"""
    if isinstance(node, list):
        for item in node:
            _remap_screen_nested_code_refs(item, ctx)
        return
    if not isinstance(node, dict):
        return
    for field_name in ("dataSourceCode", "optionDataSourceCode"):
        raw = node.get(field_name)
        if isinstance(raw, str) and raw.strip():
            node[field_name] = _remap_code_ref(ctx, "data_source", raw.strip())
    data_source = node.get("dataSource")
    if isinstance(data_source, dict):
        _remap_screen_nested_code_refs(data_source, ctx)
    option = node.get("option")
    if isinstance(option, dict):
        _remap_screen_nested_code_refs(option, ctx)
    for value in node.values():
        if isinstance(value, (dict, list)):
            _remap_screen_nested_code_refs(value, ctx)


_FORM_NESTED_CODE_FIELDS = (
    ("dictCode", "dict"),
    ("dataSourceCode", "data_source"),
    ("optionDataSourceCode", "data_source"),
    ("formCode", "form"),
)


def _remap_form_nested_code_refs(node: Any, ctx: ImportContext) -> None:
    """重映射表单设计/列表/视图中的字典、数据源、关联表单编码"""
    if isinstance(node, list):
        for item in node:
            _remap_form_nested_code_refs(item, ctx)
        return
    if not isinstance(node, dict):
        return

    for field_name, resource_type in _FORM_NESTED_CODE_FIELDS:
        raw = node.get(field_name)
        if isinstance(raw, str) and raw.strip():
            node[field_name] = _remap_code_ref(ctx, resource_type, raw.strip())

    data_source = node.get("dataSource")
    if isinstance(data_source, dict):
        _remap_form_nested_code_refs(data_source, ctx)
    elif isinstance(data_source, str) and data_source.strip().startswith("{"):
        try:
            parsed = json.loads(data_source)
        except Exception:
            parsed = None
        if isinstance(parsed, dict):
            _remap_form_nested_code_refs(parsed, ctx)
            node["dataSource"] = json.dumps(parsed, ensure_ascii=False)

    html_ds = node.get("data-source")
    if isinstance(html_ds, str) and html_ds.strip().startswith("{"):
        try:
            parsed = json.loads(html_ds)
        except Exception:
            parsed = None
        if isinstance(parsed, dict):
            _remap_form_nested_code_refs(parsed, ctx)
            node["data-source"] = json.dumps(parsed, ensure_ascii=False)

    for value in node.values():
        if isinstance(value, (dict, list)):
            _remap_form_nested_code_refs(value, ctx)


_PATH_PREFIXES = (
    ("form", "/form-render/"),
    ("page", "/page-render/"),
    ("report", "/report-render/"),
)


def _remap_route_path(path: str, ctx: ImportContext) -> str:
    """重映射菜单/首页路径中的资源编码"""
    if not path:
        return path
    for resource_type, prefix in _PATH_PREFIXES:
        if path.startswith(prefix):
            old_code = path[len(prefix):].split("/")[0]
            new_code = _remap_code_ref(ctx, resource_type, old_code)
            if new_code != old_code:
                return path.replace(f"{prefix}{old_code}", f"{prefix}{new_code}", 1)
    return path


def _remap_menu_items(menus: List[dict], ctx: ImportContext) -> List[dict]:
    """导入前重映射菜单路径/query 中的表单/页面/报表编码"""
    result = copy.deepcopy(menus)
    for item in result:
        if not isinstance(item, dict):
            continue
        for key in ("path", "redirect", "activePath"):
            val = item.get(key)
            if isinstance(val, str) and val:
                item[key] = _remap_route_path(val, ctx)
        query = item.get("query")
        if isinstance(query, dict):
            form_code = (query.get("formCode") or "").strip()
            if form_code:
                query["formCode"] = _remap_code_ref(ctx, "form", form_code)
            report_code = (query.get("reportCode") or "").strip()
            if report_code:
                query["reportCode"] = _remap_code_ref(ctx, "report", report_code)
            page_code = (query.get("pageCode") or "").strip()
            if page_code:
                query["pageCode"] = _remap_code_ref(ctx, "page", page_code)
    return result


def _remap_app_config(config: dict, ctx: ImportContext) -> dict:
    """重映射应用 config 中的首页路径等编码引用"""
    if not isinstance(config, dict):
        return config
    result = copy.deepcopy(config)
    app_cfg = result.get("app")
    if isinstance(app_cfg, dict):
        path = app_cfg.get("defaultHomePath")
        if isinstance(path, str) and path:
            app_cfg["defaultHomePath"] = _remap_route_path(path, ctx)
    return result


def _normalize_form_defaults_database(
    form_defaults: FormImportDefaults,
    *,
    db_type: str,
    conn_database: str = "",
) -> FormImportDefaults:
    """达梦/Oracle 单实例：将 default_database 规范为连接实例名。"""
    normalized_type = normalize_db_type(db_type)
    if normalized_type not in ("oracle", "dameng"):
        return form_defaults
    configured = (conn_database or "").strip()
    if normalized_type == "dameng":
        instance = configured or "DAMENG"
    else:
        instance = configured or "ORCL"
    return form_defaults.model_copy(update={"default_database": instance})


async def _normalize_oracle_like_form_defaults(
    db: AsyncSession,
    ctx: ImportContext,
) -> None:
    if not ctx.form_defaults.auto_create_tables:
        return
    db_cfg = (ctx.form_defaults.default_db_config or "").strip()
    if not db_cfg:
        return
    from core.database_connection.resolver import ConnectionResolver

    # default 为平台虚拟连接，不在 core_database_connection 表中
    try:
        info = await ConnectionResolver.resolve(db_cfg, db)
    except Exception:
        return
    ctx.form_defaults = _normalize_form_defaults_database(
        ctx.form_defaults,
        db_type=info.db_type or "",
        conn_database=info.database or "",
    )


def _apply_form_defaults(data: dict, ctx: ImportContext) -> None:
    """将表单导入默认库连接/数据库/schema 写入配置"""
    force_target = ctx.mode == "create_new" and ctx.form_defaults.auto_create_tables

    db_cfg = (data.get("db_config") or "").strip()
    if force_target or not db_cfg or db_cfg == "default":
        db_cfg = (ctx.form_defaults.default_db_config or "default").strip() or "default"
    if force_target:
        # 表单建表目标是平台连接 code，不再走包内 connection_map
        data["db_config"] = db_cfg
    elif db_cfg == "default":
        data["db_config"] = "default"
    else:
        data["db_config"] = ctx.connection_map.get(
            db_cfg, _remap_code_ref(ctx, "database_connection", db_cfg)
        )

    default_db = (ctx.form_defaults.default_database or "").strip()
    if default_db:
        if force_target or not (data.get("main_table_database") or "").strip():
            data["main_table_database"] = default_db
        for sub in data.get("sub_tables") or []:
            if isinstance(sub, dict) and (
                force_target or not (sub.get("table_database") or "").strip()
            ):
                sub["table_database"] = default_db

    default_schema = (ctx.form_defaults.default_schema or "").strip()
    if default_schema:
        if force_target or not (data.get("main_table_schema") or "").strip():
            data["main_table_schema"] = default_schema
        for sub in data.get("sub_tables") or []:
            if isinstance(sub, dict) and (
                force_target or not (sub.get("table_schema") or "").strip()
            ):
                sub["table_schema"] = default_schema

    form_config = data.get("form_config") or {}
    table_configs = form_config.get("tableConfigs") or []
    if table_configs:
        for tc in table_configs:
            if not isinstance(tc, dict):
                continue
            meta = dict(tc.get("meta") or {})
            meta["dbName"] = data["db_config"]
            if default_db and (force_target or not (meta.get("database") or "").strip()):
                meta["database"] = default_db
            if default_schema and (force_target or not (meta.get("schema") or "").strip()):
                meta["schema"] = default_schema
            tc["meta"] = meta
        form_config["tableConfigs"] = table_configs
        data["form_config"] = form_config



EXPORT_HANDLERS = {
    "dict": lambda db, rid: dict_import_export.export_config(db, rid),
    "data_source": lambda db, rid: data_source_import_export.export_config(db, rid),
    "form": lambda db, rid: FormService.export_config(db, rid),
    "page": lambda db, rid: PageService.export_config(db, rid),
    "ai_workflow": lambda db, rid: workflow_import_export.export_config(db, rid),
    "agent": lambda db, rid: agent_import_export.export_config(db, rid),
    "knowledge_base": lambda db, rid: kb_import_export.export_config(db, rid),
    "scheduler_job": lambda db, rid: scheduler_import_export.export_config(db, rid),
}


def _option_key_for_type(resource_type: str) -> Optional[str]:
    mapping = {
        "dict": "include_dicts",
        "data_source": "include_data_sources",
        "form": "include_forms",
        "page": "include_pages",
        "ai_workflow": "include_ai_workflows",
        "agent": "include_agents",
        "knowledge_base": "include_knowledge_bases",
        "scheduler_job": "include_scheduler_jobs",
        "ui_config": "include_ui_configs",
        "menu": "include_menus",
    }
    return mapping.get(resource_type)


def _parse_json_object(raw: Any) -> Optional[dict]:
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw.strip().startswith("{"):
        try:
            parsed = json.loads(raw)
        except Exception:
            return None
        return parsed if isinstance(parsed, dict) else None
    return None


def _strip_form_dict_ds_refs(payload: dict, *, strip_dicts: bool, strip_data_sources: bool) -> dict:
    """未导出字典/数据源时，剥离表单内对应编码引用"""
    if not strip_dicts and not strip_data_sources:
        return payload
    result = copy.deepcopy(payload)
    stripped_dict = False
    stripped_ds = False

    def _strip_obj(obj: dict) -> None:
        nonlocal stripped_dict, stripped_ds
        if strip_dicts and obj.pop("dictCode", None) not in (None, ""):
            stripped_dict = True
        if strip_data_sources:
            if obj.pop("dataSourceCode", None) not in (None, ""):
                stripped_ds = True
            if obj.pop("optionDataSourceCode", None) not in (None, ""):
                stripped_ds = True

    def _rewrite(node: Any) -> None:
        if isinstance(node, list):
            for item in node:
                _rewrite(item)
            return
        if not isinstance(node, dict):
            return
        _strip_obj(node)
        for key in ("dataSource", "data-source"):
            raw = node.get(key)
            parsed = _parse_json_object(raw)
            if parsed is None:
                continue
            _strip_obj(parsed)
            _rewrite(parsed)
            if isinstance(raw, str):
                node[key] = json.dumps(parsed, ensure_ascii=False)
            else:
                node[key] = parsed
        for value in node.values():
            if isinstance(value, (dict, list)):
                _rewrite(value)

    for key in ("list_config", "form_config", "views_config"):
        if key in result:
            _rewrite(result.get(key))
    warnings = list(result.get("_warnings") or [])
    if stripped_dict:
        warnings.append("未导出字典，已清空表单内的 dictCode 引用")
    if stripped_ds:
        warnings.append("未导出数据源，已清空表单内的 dataSourceCode 引用")
    if warnings:
        result["_warnings"] = warnings
    return result


def _sanitize_export_payload(resource_type: str, payload: dict, opts: ApplicationExportOptions) -> dict:
    if resource_type == "report":
        result = sanitize_report_export(payload)
        if not opts.include_data_sources:
            warnings = list(result.get("_warnings") or [])
            cleared = False
            for ds in result.get("datasets") or []:
                if isinstance(ds, dict) and (
                    ds.get("data_source_code") or ds.get("dataSourceCode")
                ):
                    ds["data_source_code"] = None
                    ds.pop("dataSourceCode", None)
                    cleared = True
            if cleared:
                warnings.append("未导出数据源，已清空报表数据集上的 data_source_code")
                result["_warnings"] = warnings
        return result
    if resource_type == "document":
        result = sanitize_document_export(payload)
        if not opts.include_forms and result.get("form_code"):
            warnings = list(result.get("_warnings") or [])
            warnings.append("未导出表单，已清空文档模板 form_code")
            result["_warnings"] = warnings
            result["form_code"] = ""
        return result
    if resource_type == "print":
        result = sanitize_print_export(payload)
        warnings = list(result.get("_warnings") or [])
        if not opts.include_data_sources or not opts.include_forms:
            for ds in result.get("datasets") or []:
                if not isinstance(ds, dict):
                    continue
                source_type = (ds.get("source_type") or "data_source").strip()
                if (
                    not opts.include_data_sources
                    and source_type == "data_source"
                    and ds.get("data_source_code")
                ):
                    ds["data_source_code"] = None
                    warnings.append(
                        f"未导出数据源，已清空打印数据集 {ds.get('alias') or '?'} 的 data_source_code"
                    )
                if (
                    not opts.include_forms
                    and source_type == "online_form"
                    and ds.get("form_code")
                ):
                    ds["form_code"] = None
                    warnings.append(
                        f"未导出表单，已清空打印数据集 {ds.get('alias') or '?'} 的 form_code"
                    )
        if warnings:
            result["_warnings"] = warnings
        return result
    if resource_type == "form":
        result = dict(payload)
        if not opts.include_form_ddl_metadata:
            result.pop("table_ddl", None)
            result.pop("table_ddl_available", None)
        result = _strip_form_dict_ds_refs(
            result,
            strip_dicts=not opts.include_dicts,
            strip_data_sources=not opts.include_data_sources,
        )
        return result
    if resource_type == "page":
        if opts.include_forms and opts.include_data_sources:
            return payload
        result = copy.deepcopy(payload)
        warnings = list(result.get("_warnings") or [])
        page_config = result.get("page_config")
        if isinstance(page_config, dict):
            for widget in page_config.get("widgets") or []:
                if not isinstance(widget, dict):
                    continue
                props = widget.get("props")
                if isinstance(props, dict):
                    if not opts.include_forms and props.get("formCode"):
                        props["formCode"] = ""
                        warnings.append("未导出表单，已清空页面组件 formCode")
                    if not opts.include_data_sources and props.get("optionDataSourceCode"):
                        props["optionDataSourceCode"] = ""
                        warnings.append("未导出数据源，已清空页面组件 optionDataSourceCode")
                data_source = widget.get("dataSource")
                if (
                    isinstance(data_source, dict)
                    and not opts.include_data_sources
                    and data_source.get("dataSourceCode")
                ):
                    data_source["dataSourceCode"] = ""
                    warnings.append("未导出数据源，已清空页面组件 dataSourceCode")
        if warnings:
            # 去重
            result["_warnings"] = list(dict.fromkeys(warnings))
        return result
    if resource_type == "agent":
        result = dict(payload)
        warnings = list(result.get("_warnings") or [])
        if not opts.include_ai_workflows and result.get("workflow_code"):
            warnings.append("未导出 AI 工作流，已清空智能体 workflow_code")
            result["workflow_code"] = ""
        if not opts.include_knowledge_bases and result.get("knowledge_base_codes"):
            warnings.append("未导出知识库，已清空智能体 knowledge_base_codes")
            result["knowledge_base_codes"] = []
        if warnings:
            result["_warnings"] = warnings
        return result
    if resource_type == "ai_workflow":
        if opts.include_knowledge_bases:
            return payload
        result = copy.deepcopy(payload)
        warnings = list(result.get("_warnings") or [])
        definition = result.get("definition")
        cleared = False
        if isinstance(definition, dict):
            for node in definition.get("nodes") or []:
                if not isinstance(node, dict):
                    continue
                node_data = node.get("data")
                if isinstance(node_data, dict) and node_data.get("knowledge_base_codes"):
                    node_data["knowledge_base_codes"] = []
                    cleared = True
        if cleared:
            warnings.append("未导出知识库，已清空 AI 工作流节点 knowledge_base_codes")
            result["_warnings"] = warnings
        return result
    if resource_type == "screen":
        if opts.include_data_sources:
            return payload
        result = copy.deepcopy(payload)
        warnings = list(result.get("_warnings") or [])
        cleared = False

        def _strip_screen(node: Any) -> None:
            nonlocal cleared
            if isinstance(node, list):
                for item in node:
                    _strip_screen(item)
                return
            if not isinstance(node, dict):
                return
            for field_name in ("dataSourceCode", "optionDataSourceCode"):
                if node.pop(field_name, None) not in (None, ""):
                    cleared = True
            for value in node.values():
                if isinstance(value, (dict, list)):
                    _strip_screen(value)

        _strip_screen(result.get("screen_config"))
        if cleared:
            warnings.append("未导出数据源，已清空大屏配置中的数据源编码引用")
            result["_warnings"] = warnings
        return result
    if resource_type == "scheduler_job":
        if opts.include_ai_workflows:
            return payload
        result = dict(payload)
        kwargs = result.get("task_kwargs")
        if isinstance(kwargs, str) and kwargs.strip():
            try:
                kwargs = json.loads(kwargs)
            except Exception:
                kwargs = None
        if isinstance(kwargs, dict) and kwargs.get("workflow_code"):
            warnings = list(result.get("_warnings") or [])
            warnings.append("未导出 AI 工作流，已清空定时任务 task_kwargs.workflow_code")
            result["_warnings"] = warnings
            kwargs = dict(kwargs)
            kwargs["workflow_code"] = ""
            result["task_kwargs"] = kwargs
        return result
    if resource_type == "workflow":
        # 导出侧已转为 print_template_codes；若仍残留 ids 则剥离
        result = dict(payload)
        warnings = list(result.get("_warnings") or [])
        blockers = list(result.get("_export_blockers") or [])
        if result.get("print_template_ids") and not result.get("print_template_codes"):
            warnings.append(
                "流程含不可解析的 print_template_ids，已清空；请确认打印模板已随包导出"
            )
        # 未勾选导出打印/文档时，清空引用，避免包内出现 blocking 缺失依赖
        if not opts.include_prints and result.get("print_template_codes"):
            warnings.append(
                "未导出打印模板，已清空流程上的 print_template_codes"
            )
            result["print_template_codes"] = []
        if not opts.include_documents and result.get("document_template_codes"):
            warnings.append(
                "未导出文档模板，已清空流程上的 document_template_codes"
            )
            result["document_template_codes"] = []
        if not opts.include_forms and result.get("form_code"):
            blockers.append(
                "未导出表单但流程依赖 form_code，请同时勾选导出表单"
            )
        if warnings:
            result["_warnings"] = warnings
        if blockers:
            result["_export_blockers"] = blockers
        result.pop("print_template_ids", None)
        return result
    return payload


async def export_application(
    db: AsyncSession,
    application_id: str,
    options: Optional[ApplicationExportOptions] = None,
) -> bytes:
    opts = options or ApplicationExportOptions()
    app = await ApplicationService.get_by_id(db, application_id)
    if not app:
        raise ValueError("应用不存在")

    resource_ids = await collect_resource_ids(db, application_id)
    resources: Dict[str, Any] = {}
    dependencies: List[dict] = []
    export_errors: List[str] = []

    for resource_type in ALL_RESOURCE_TYPES:
        if resource_type == RESOURCE_MENU:
            if opts.include_menus:
                try:
                    resources[RESOURCE_MENU] = (
                        await menu_import_export.export_menus_by_application(
                            db, application_id
                        )
                    )
                except Exception as exc:
                    logger.warning("导出菜单失败: %s", exc)
                    export_errors.append(f"menu: {exc}")
            continue

        option_key = _option_key_for_type(resource_type)
        if option_key and not getattr(opts, option_key, True):
            continue

        handler = EXPORT_HANDLERS.get(resource_type)
        if not handler:
            continue

        ids = resource_ids.get(resource_type) or []
        type_resources: Dict[str, dict] = {}
        for rid in ids:
            try:
                payload = await handler(db, rid)
                if not payload:
                    continue
                code = payload.get("code") or payload.get("config_key")
                if not code:
                    continue
                if resource_type == "form":
                    payload = _strip_form_print_refs(payload)
                payload = _sanitize_export_payload(resource_type, payload, opts)
                blockers = payload.pop("_export_blockers", None) or []
                for blocker in blockers:
                    export_errors.append(f"{resource_type}/{code}: {blocker}")
                type_resources[code] = payload
                if resource_type != "ui_config":
                    dependencies.extend(extract_dependencies(resource_type, payload))
            except Exception as exc:
                logger.warning("导出资源失败 %s/%s: %s", resource_type, rid, exc)
                export_errors.append(f"{resource_type}/{rid}: {exc}")

        if type_resources:
            resources[resource_type] = type_resources

    if export_errors:
        detail = "; ".join(export_errors[:10])
        more = f" 等共 {len(export_errors)} 项" if len(export_errors) > 10 else ""
        raise ValueError(f"导出失败，部分资源无法导出: {detail}{more}")

    if opts.include_ui_configs:
        ui_configs = await ui_config_import_export.export_configs_by_application(db, application_id)
        if ui_configs:
            resources["ui_config"] = ui_configs

    application_data = application_to_export_dict(app)
    return build_package(
        application=application_data,
        resources=resources,
        options=opts.model_dump(),
        dependencies=dependencies,
    )



def _legacy_print_template_ids(obj: dict, action_config: dict) -> Optional[List[Any]]:
    """兼容早期 print_template 按钮误写入 actionConfig.templateIds"""
    ids = action_config.get("printTemplateIds")
    if isinstance(ids, list) and ids:
        return ids
    if obj.get("actionType") == "print_template":
        legacy = action_config.get("templateIds")
        if isinstance(legacy, list) and legacy:
            return legacy
    return None


def _strip_form_print_refs(payload: dict) -> dict:
    """未导出打印时：剥离表单按钮上的打印模板引用，避免导入后残留不可解析 codes"""
    result = copy.deepcopy(payload)
    stripped = False

    def _rewrite_obj(obj: Any) -> None:
        nonlocal stripped
        if isinstance(obj, list):
            for item in obj:
                _rewrite_obj(item)
            return
        if not isinstance(obj, dict):
            return
        action_config = obj.get("actionConfig")
        if isinstance(action_config, dict):
            if action_config.pop("printTemplateIds", None) is not None:
                stripped = True
            if action_config.pop("printTemplateCodes", None) is not None:
                stripped = True
            # 仅 print_template 才清 templateIds，避免误伤 generate_document
            if obj.get("actionType") == "print_template":
                if action_config.pop("templateIds", None) is not None:
                    stripped = True
        props = obj.get("props")
        if isinstance(props, dict):
            if props.pop("actionPrintTemplateIds", None) is not None:
                stripped = True
            if props.pop("actionPrintTemplateCodes", None) is not None:
                stripped = True
        for value in obj.values():
            if isinstance(value, (dict, list)):
                _rewrite_obj(value)

    for key in ("list_config", "form_config", "views_config"):
        if key in result:
            _rewrite_obj(result.get(key))
    if stripped:
        warnings = list(result.get("_warnings") or [])
        warnings.append("未导出打印模板，已清空表单按钮上的打印模板引用")
        result["_warnings"] = warnings
    return result






async def _check_resource_exists(db: AsyncSession, resource_type: str, code: str) -> dict:
    handlers = {
        "dict": dict_import_export.check_import,
        "data_source": data_source_import_export.check_import,
        "form": lambda db, c: FormService.check_import(db, {"code": c}),
        "page": PageService.check_import,
        "ai_workflow": workflow_import_export.check_import,
        "agent": agent_import_export.check_import,
        "knowledge_base": kb_import_export.check_import,
        "scheduler_job": scheduler_import_export.check_import,
    }
    fn = handlers.get(resource_type)
    if not fn:
        return {"code_exists": False, "can_import": True}
    return await fn(db, code)


async def preview_import(
    db: AsyncSession,
    package_data: bytes,
    target_code: Optional[str] = None,
    target_name: Optional[str] = None,
    mode: str = "create_new",
) -> ApplicationImportPreview:
    pkg = parse_package(package_data)
    err = validate_package_format(pkg)
    if err:
        raise ValueError(err)

    token = await store_package(package_data)
    source = pkg.application
    source_code = source.get("code") or ""
    source_name = source.get("name") or ""

    normalized_target_code = (target_code or "").strip()
    normalized_target_name = (target_name or "").strip()
    normalized_mode = mode if mode in ("create_new", "merge", "overwrite") else "create_new"

    source_code_exists = await ApplicationService.get_by_code(db, source_code) is not None
    source_name_exists = (
        not await ApplicationService.check_unique(db, field="name", value=source_name)
        if source_name else False
    )
    suggest_code = f"{source_code}_import" if source_code_exists else source_code

    target_existing = None
    target_code_exists = False
    target_name_exists = False
    if normalized_target_code:
        target_existing = await ApplicationService.get_by_code(db, normalized_target_code)
        target_code_exists = target_existing is not None
    if normalized_target_name:
        name_exclude_id = target_existing.id if normalized_mode == "overwrite" and target_existing else None
        target_name_exists = not await ApplicationService.check_unique(
            db, field="name", value=normalized_target_name, exclude_id=name_exclude_id
        )

    if normalized_target_code or normalized_target_name:
        app_code_blocked = (
            normalized_mode in ("create_new", "merge") and target_code_exists
        )
        app_name_blocked = target_name_exists
        app_check = ApplicationCheckResult(
            code_exists=target_code_exists,
            name_exists=target_name_exists,
            suggest_code=suggest_code if source_code_exists else None,
            can_import=not app_code_blocked and not app_name_blocked,
        )
    else:
        app_check = ApplicationCheckResult(
            code_exists=source_code_exists,
            name_exists=source_name_exists,
            suggest_code=suggest_code if source_code_exists else None,
            can_import=True,
        )

    resource_checks: List[ResourceCheckItem] = []
    conflicts: List[ConflictItem] = []
    warnings: List[WarningItem] = []

    available_refs: Set[str] = set()
    for item in pkg.resource_index:
        rtype = item.get("type") or ""
        code = item.get("code") or ""
        if rtype and code and code != "_all":
            available_refs.add(make_ref(rtype, code))

    for rtype, items in pkg.resources.items():
        if rtype == RESOURCE_MENU:
            continue
        if not isinstance(items, dict):
            continue
        for code, payload in items.items():
            ref = make_ref(rtype, code)
            check_code = code
            if normalized_mode == "create_new" and normalized_target_code:
                check_code = f"{normalized_target_code}_{code}"
            check = await _check_resource_exists(db, rtype, check_code)
            resource_checks.append(ResourceCheckItem(
                ref=ref,
                resource_type=rtype,
                code=code,
                code_exists=check.get("code_exists", False),
                can_import=check.get("can_import", True),
            ))
            if check.get("code_exists"):
                conflicts.append(ConflictItem(
                    ref=ref,
                    resource_type=rtype,
                    code=check_code if check_code != code else code,
                    suggested_action="rename" if normalized_mode == "create_new" else "skip",
                ))
            if rtype == "database_connection" and payload.get("password") == PASSWORD_REDACTED:
                if check.get("code_exists"):
                    warnings.append(WarningItem(
                        ref=ref,
                        message=f"数据库连接 {code} 已存在，导入时将复用",
                        severity="info",
                    ))
                else:
                    warnings.append(WarningItem(
                        ref=ref,
                        message=f"数据库连接 {code} 需要重新填写密码",
                    ))
            if rtype == "workflow" and payload.get("print_template_ids") and not payload.get("print_template_codes"):
                warnings.append(WarningItem(
                    ref=ref,
                    message=f"流程 {code} 含旧版 print_template_ids（无 codes），导入时将清空打印绑定",
                    severity="warning",
                ))
            for w in payload.get("_warnings") or []:
                warnings.append(WarningItem(ref=ref, message=str(w)))

    if source.get("system_menu_ids"):
        warnings.append(WarningItem(
            ref="application",
            message="包内包含开发模式系统菜单配置，跨环境导入时菜单 ID 可能失效",
        ))

    missing = find_missing_dependencies(pkg.dependencies, available_refs)
    blocking_missing, _ = split_blocking_missing_dependencies(missing)
    import_order = build_import_order(pkg.resource_index, pkg.dependencies)
    can_import = len(blocking_missing) == 0 and app_check.can_import

    from core.database_connection.service import DatabaseConnectionService

    db_conn_by_code: Dict[str, dict] = {}
    for code, payload in (pkg.resources.get("database_connection") or {}).items():
        existing_row = await DatabaseConnectionService.get_by_code(db, code)
        db_conn_by_code[code] = {
            "code": code,
            "name": payload.get("name") or code,
            "db_type": payload.get("db_type"),
            "in_package": True,
            "exists_in_target": existing_row is not None,
        }

    referenced_codes = collect_database_connection_codes(pkg.dependencies)
    for code in referenced_codes:
        if code in db_conn_by_code:
            continue
        existing_row = await DatabaseConnectionService.get_by_code(db, code)
        db_conn_by_code[code] = {
            "code": code,
            "name": existing_row.name if existing_row else code,
            "db_type": existing_row.db_type if existing_row else "",
            "in_package": False,
            "exists_in_target": existing_row is not None,
        }
        if existing_row:
            warnings.append(WarningItem(
                ref=make_ref("database_connection", code),
                message=f"数据库连接 {code} 未包含在包内，将复用目标环境已有连接",
                severity="info",
            ))
        else:
            warnings.append(WarningItem(
                ref=make_ref("database_connection", code),
                message=f"数据库连接 {code} 未包含在包内，请在配置步骤映射或新建并填写密码",
                severity="warning",
            ))

    for left, right in find_similar_connection_code_pairs(set(db_conn_by_code)):
        warnings.append(WarningItem(
            ref=make_ref("database_connection", left),
            message=f"检测到相似连接编码 {left} / {right}，可能是源应用拼写不一致，建议映射到同一目标连接",
            severity="warning",
        ))

    db_connections = list(db_conn_by_code.values())

    return ApplicationImportPreview(
        format_version=pkg.format_version,
        package_token=token,
        source_application=source,
        can_import=can_import,
        application_check=app_check,
        resource_checks=resource_checks,
        conflicts=conflicts,
        warnings=warnings,
        missing_dependencies=[
            DependencyRef.model_validate({
                "from": d["from"],
                "to": d["to"],
                "ref_type": d.get("ref_type", ""),
            })
            for d in blocking_missing
        ],
        import_order=import_order,
        stats=pkg.stats,
        database_connections=db_connections,
    )


def _resolve_action(ctx: ImportContext, ref: str) -> str:
    return ctx.resource_actions.get(ref, "import")


def _resolve_code(ctx: ImportContext, resource_type: str, code: str) -> str:
    ref = make_ref(resource_type, code)
    return ctx.rename_map.get(ref, code)


def _get_package_resource_payload(
    pkg,
    resource_type: str,
    code: str,
) -> Optional[dict]:
    """从解析后的应用包读取单条资源 payload（menu 为列表，单独处理）"""
    if resource_type == RESOURCE_MENU:
        return None
    type_resources = pkg.resources.get(resource_type)
    if not isinstance(type_resources, dict):
        return None
    payload = type_resources.get(code)
    return payload if isinstance(payload, dict) else None


async def _try_register_existing_code_map(
    db: AsyncSession,
    resource_type: str,
    package_code: str,
    target_code: str,
    ctx: ImportContext,
) -> bool:
    """跳过资源时若目标编码已存在，登记 code_map 供下游引用解析"""
    existing_id: Optional[str] = None
    try:
        if resource_type == "form":
            row = await FormService.get_by_code(db, target_code)
            existing_id = row.id if row else None
        elif resource_type == "data_source":
            from core.data_source.service import DataSourceService

            row = await DataSourceService.get_by_code(db, target_code)
            existing_id = row.id if row else None
        elif resource_type == "dict":
            from core.dict.service import DictService

            row = await DictService.get_by_code(db, target_code)
            existing_id = getattr(row, "id", None) if row else None
        elif resource_type == "page":
            row = await PageService.get_by_code(db, target_code)
            existing_id = row.id if row else None
        elif resource_type == "ai_workflow":
            from ai_platform.models import AIWorkflow
            from sqlalchemy import select

            row = (
                await db.execute(
                    select(AIWorkflow).where(
                        AIWorkflow.code == target_code,
                        AIWorkflow.is_deleted == False,  # noqa: E712
                    )
                )
            ).scalar_one_or_none()
            existing_id = row.id if row else None
        elif resource_type == "agent":
            from ai_platform.models import Agent
            from sqlalchemy import select

            row = (
                await db.execute(
                    select(Agent).where(
                        Agent.code == target_code,
                        Agent.is_deleted == False,  # noqa: E712
                    )
                )
            ).scalar_one_or_none()
            existing_id = row.id if row else None
        elif resource_type == "knowledge_base":
            from ai_platform.knowledge.models.knowledge_base_model import KnowledgeBase
            from sqlalchemy import select

            row = (
                await db.execute(
                    select(KnowledgeBase).where(
                        KnowledgeBase.code == target_code,
                        KnowledgeBase.is_deleted == False,  # noqa: E712
                    )
                )
            ).scalar_one_or_none()
            existing_id = row.id if row else None
        elif resource_type == "scheduler_job":
            from scheduler.model import SchedulerJob
            from sqlalchemy import select

            row = (
                await db.execute(
                    select(SchedulerJob).where(
                        SchedulerJob.code == target_code,
                        SchedulerJob.is_deleted == False,  # noqa: E712
                    )
                )
            ).scalar_one_or_none()
            existing_id = row.id if row else None
    except Exception:
        logger.debug("登记 skip code_map 失败: %s/%s", resource_type, target_code, exc_info=True)
        return False
    if existing_id:
        ctx.code_map.setdefault(resource_type, {})[package_code] = existing_id
        return True
    return False


async def _import_single_resource(
    db: AsyncSession,
    resource_type: str,
    code: str,
    payload: dict,
    ctx: ImportContext,
) -> ImportItemResult:
    ref = make_ref(resource_type, code)
    action = _resolve_action(ctx, ref)
    target_code = _resolve_code(ctx, resource_type, code)

    if action == "skip":
        await _try_register_existing_code_map(db, resource_type, code, target_code, ctx)
        return ImportItemResult(ref=ref, status="skipped", message="用户选择跳过")

    data = copy.deepcopy(payload)
    data["application_id"] = ctx.application_id
    _apply_cross_resource_refs(resource_type, data, ctx)

    try:
        if resource_type == "dict":
            data["code"] = target_code
            check = await dict_import_export.check_import(db, target_code)
            if check["code_exists"] and _skip_on_conflict(ctx):
                await _try_register_existing_code_map(
                    db, resource_type, code, target_code, ctx
                )
                return ImportItemResult(ref=ref, status="skipped", message="字典已存在")
            row = await dict_import_export.import_config(db, data)
            ctx.code_map.setdefault(resource_type, {})[code] = row.id
            return ImportItemResult(ref=ref, status="success", new_id=row.id)

        if resource_type == "data_source":
            data["code"] = target_code
            check = await data_source_import_export.check_import(db, target_code)
            if check["code_exists"] and _skip_on_conflict(ctx):
                await _try_register_existing_code_map(
                    db, resource_type, code, target_code, ctx
                )
                return ImportItemResult(ref=ref, status="skipped", message="数据源已存在")
            row = await data_source_import_export.import_config(db, data)
            ctx.code_map.setdefault(resource_type, {})[code] = row.id
            return ImportItemResult(ref=ref, status="success", new_id=row.id)

        if resource_type == "form":
            data["code"] = target_code
            _apply_form_defaults(data, ctx)
            if ctx.form_defaults.auto_create_tables:
                data["auto_create_tables"] = True
            if ctx.form_defaults.create_schema_if_not_exists:
                data["create_schema_if_not_exists"] = True
            table_if_exists = ctx.form_defaults.table_if_exists
            if table_if_exists and table_if_exists != "skip":
                data["table_if_exists"] = table_if_exists
            elif ctx.mode == "create_new" and ctx.form_defaults.auto_create_tables:
                data["table_if_exists"] = "replace"
            check = await FormService.check_import(db, data)
            if check.get("code_exists") and _skip_on_conflict(ctx):
                await _try_register_existing_code_map(
                    db, resource_type, code, target_code, ctx
                )
                return ImportItemResult(ref=ref, status="skipped", message="表单已存在")
            if not check.get("can_import") and not data.get("auto_create_tables"):
                return ImportItemResult(ref=ref, status="failed", message="表单预检查未通过")
            row = await FormService.import_config(db, data, ctx.user_id)
            created_meta = getattr(row, "_ie_created_tables", None)
            if isinstance(created_meta, dict) and created_meta.get("tables"):
                ctx.created_physical_tables.append(created_meta)
            if (data.get("status") or "").strip() == "published":
                ctx.pending_publish.append({
                    "type": "form",
                    "id": row.id,
                    "code": target_code,
                    "publish_config": data.get("import_publish_config"),
                })
            ctx.code_map.setdefault(resource_type, {})[code] = row.id
            return ImportItemResult(ref=ref, status="success", new_id=row.id)

        if resource_type == "page":
            data["code"] = target_code
            check = await PageService.check_import(db, target_code)
            if check["code_exists"] and _skip_on_conflict(ctx):
                await _try_register_existing_code_map(
                    db, resource_type, code, target_code, ctx
                )
                return ImportItemResult(ref=ref, status="skipped", message="页面已存在")
            row = await PageService.import_config(db, data, ctx.user_id)
            if (data.get("status") or "").strip() == "published":
                ctx.pending_publish.append({
                    "type": "page",
                    "id": row.id,
                    "code": target_code,
                })
            ctx.code_map.setdefault(resource_type, {})[code] = row.id
            return ImportItemResult(ref=ref, status="success", new_id=row.id)


        if resource_type == "ai_workflow":
            data["code"] = target_code
            data["application_id"] = ctx.application_id
            check = await workflow_import_export.check_import(db, target_code)
            if check["code_exists"] and _skip_on_conflict(ctx):
                await _try_register_existing_code_map(
                    db, resource_type, code, target_code, ctx
                )
                return ImportItemResult(ref=ref, status="skipped", message="AI工作流已存在")
            row = await workflow_import_export.import_config(db, data)
            ctx.code_map.setdefault(resource_type, {})[code] = row.id
            return ImportItemResult(ref=ref, status="success", new_id=row.id)

        if resource_type == "agent":
            data["code"] = target_code
            data["application_id"] = ctx.application_id
            check = await agent_import_export.check_import(db, target_code)
            if check["code_exists"] and _skip_on_conflict(ctx):
                await _try_register_existing_code_map(
                    db, resource_type, code, target_code, ctx
                )
                return ImportItemResult(ref=ref, status="skipped", message="Agent已存在")
            row = await agent_import_export.import_config(db, data)
            ctx.code_map.setdefault(resource_type, {})[code] = row.id
            return ImportItemResult(ref=ref, status="success", new_id=row.id)

        if resource_type == "knowledge_base":
            data["code"] = target_code
            check = await kb_import_export.check_import(db, target_code)
            if check["code_exists"] and _skip_on_conflict(ctx):
                await _try_register_existing_code_map(
                    db, resource_type, code, target_code, ctx
                )
                return ImportItemResult(ref=ref, status="skipped", message="知识库已存在")
            row = await kb_import_export.import_config(db, data)
            ctx.code_map.setdefault(resource_type, {})[code] = row.id
            return ImportItemResult(ref=ref, status="success", new_id=row.id)

        if resource_type == "scheduler_job":
            data["code"] = target_code
            check = await scheduler_import_export.check_import(db, target_code)
            if check["code_exists"] and _skip_on_conflict(ctx):
                await _try_register_existing_code_map(
                    db, resource_type, code, target_code, ctx
                )
                return ImportItemResult(ref=ref, status="skipped", message="定时任务已存在")
            row = await scheduler_import_export.import_config(db, data)
            ctx.code_map.setdefault(resource_type, {})[code] = row.id
            return ImportItemResult(ref=ref, status="success", new_id=row.id)

        if resource_type == "ui_config":
            config_key = data.get("config_key") or code
            row = await ui_config_import_export.import_config(db, data)
            ctx.code_map.setdefault(resource_type, {})[config_key] = row.id
            return ImportItemResult(ref=ref, status="success", new_id=row.id)

        return ImportItemResult(ref=ref, status="skipped", message=f"未知资源类型: {resource_type}")

    except Exception as exc:
        logger.exception("导入资源失败 %s: %s", ref, exc)
        return ImportItemResult(ref=ref, status="failed", message=str(exc))


async def _park_application_for_overwrite(
    db: AsyncSession,
    existing: Application,
) -> Dict[str, str]:
    """覆盖导入：暂存旧应用释放 code，失败可恢复，成功后再硬删"""
    from sqlalchemy import select

    original_code = existing.code
    parked_code = f"__ovw_{existing.id}"
    if len(parked_code) > 100:
        parked_code = parked_code[:100]
    # 极端情况下 parked_code 冲突则追加短后缀
    clash = (
        await db.execute(
            select(Application.id).where(
                Application.code == parked_code,
                Application.id != existing.id,
            )
        )
    ).scalar_one_or_none()
    if clash:
        parked_code = f"__ovw_{existing.id}"[:92] + "_x"
    existing.code = parked_code
    existing.is_deleted = True
    await db.flush()
    return {"id": existing.id, "original_code": original_code}


async def _restore_parked_overwrite_app(
    db: AsyncSession,
    parked: Optional[Dict[str, str]],
) -> None:
    if not parked or not parked.get("id") or not parked.get("original_code"):
        return
    from sqlalchemy import select

    row = (
        await db.execute(
            select(Application).where(Application.id == parked["id"])
        )
    ).scalar_one_or_none()
    if not row:
        return
    row.code = parked["original_code"]
    row.is_deleted = False
    await db.commit()
    logger.info(
        "覆盖导入失败，已恢复旧应用: id=%s code=%s",
        parked["id"],
        parked["original_code"],
    )


async def _purge_parked_overwrite_app(
    db: AsyncSession,
    parked: Optional[Dict[str, str]],
) -> None:
    if not parked or not parked.get("id"):
        return
    try:
        await ApplicationService.delete_with_related(
            db, parked["id"], hard=True, auto_commit=True
        )
        logger.info("覆盖导入成功，已清理旧应用: id=%s", parked["id"])
    except Exception:
        logger.exception("覆盖导入成功后清理旧应用失败: id=%s", parked.get("id"))


async def _create_target_application(
    db: AsyncSession,
    pkg_application: dict,
    request: ApplicationImportRequest,
    user_id: Optional[str],
    rename_map: Optional[Dict[str, str]] = None,
) -> tuple[Application, Optional[Dict[str, str]]]:
    target_code = (request.target_code or pkg_application.get("code") or "").strip()
    target_name = request.target_name or pkg_application.get("name") or target_code

    if not target_code:
        raise ValueError("应用编码不能为空")

    existing = await ApplicationService.get_by_code(db, target_code)
    overwrite_existing = request.mode == "overwrite" and existing is not None

    name_exclude_id = existing.id if overwrite_existing else None
    if not await ApplicationService.check_unique(
        db, field="name", value=target_name, exclude_id=name_exclude_id
    ):
        raise ValueError(f"应用名称已存在: {target_name}")

    if request.mode in ("create_new", "merge") and existing:
        raise ValueError(f"应用编码已存在: {target_code}")

    from core.application.schema import ApplicationCreate
    # 必须使用已构建的 rename_map（含 create_new 前缀），否则 home_path 仍指向旧编码
    remap_ctx = ImportContext(
        application_id="",
        mode=request.mode,
        rename_map=rename_map if rename_map is not None else dict(request.rename_map or {}),
        connection_map=request.connection_map,
    )
    home_path = pkg_application.get("home_path")
    if home_path:
        home_path = _remap_route_path(home_path, remap_ctx)
    app_config = _remap_app_config(pkg_application.get("config") or {}, remap_ctx)
    try:
        create_data = ApplicationCreate(
            name=target_name,
            code=target_code,
            description=pkg_application.get("description") or "",
            icon=pkg_application.get("icon") or "",
            cover=pkg_application.get("cover") or "",
            app_type=pkg_application.get("app_type") or "mixed",
            home_path=home_path,
            config=app_config,
            system_menu_ids=pkg_application.get("system_menu_ids") or [],
            sort=pkg_application.get("sort") or 0,
        )
    except Exception as exc:
        raise ValueError(f"应用元数据无效: {exc}") from exc

    parked: Optional[Dict[str, str]] = None
    if overwrite_existing:
        # 不再立即硬删：避免导入失败后旧应用无法恢复
        parked = await _park_application_for_overwrite(db, existing)

    app = await ApplicationService.create(db, create_data, auto_commit=not overwrite_existing)
    if overwrite_existing:
        await db.commit()
        from core.menu.service import MenuService
        await MenuService.invalidate_app_menu_cache(app.code)
        await MenuService.invalidate_cache()
    await db.refresh(app)
    return app, parked



async def _restore_pending_publish(db: AsyncSession, ctx: ImportContext) -> None:
    """按源应用状态恢复 form/page/workflow 的 published（菜单导入之后执行）"""
    if not ctx.pending_publish:
        return
    order = {"form": 0, "page": 1}
    items = sorted(
        [i for i in ctx.pending_publish if i.get("type") in ("form", "page")],
        key=lambda x: order.get(x.get("type") or "", 99),
    )
    for item in items:
        rtype = item.get("type")
        rid = item.get("id")
        code = item.get("code") or rid
        try:
            if rtype == "form":
                await FormService.restore_published_for_import(
                    db, rid, item.get("publish_config")
                )
            elif rtype == "page":
                page = await PageService.get(db, rid)
                if page and (page.status or "") != "published":
                    await PageService.publish(db, rid, publish_config=None)
            else:
                continue
            logger.info("导入后恢复发布状态: %s/%s", rtype, code)
        except Exception as exc:
            raise ValueError(
                f"恢复发布状态失败 {rtype}:{code}: {exc}"
            ) from exc
    # workflow.publish 仅 flush；无表单时后续 remap 会提前 return，必须在此落库
    await db.commit()


async def _drop_imported_physical_tables(
    created_tables: List[Dict[str, Any]],
) -> None:
    """尽力删除本次导入自动建表产生的物理表（失败仅记日志）。"""
    if not created_tables:
        return
    from core.database_manager.ddl_builder import quote_table_name
    from core.database_manager.service import AsyncDatabaseManagerService

    for meta in created_tables:
        db_config = (meta.get("db_config") or "").strip()
        tables = meta.get("tables") or []
        if not db_config or not tables:
            continue
        database = (meta.get("database") or "").strip() or None
        schema_name = (meta.get("schema_name") or "").strip() or ""
        db_type = normalize_db_type(meta.get("db_type") or "")
        try:
            svc = await AsyncDatabaseManagerService.create(db_config)
            if not db_type:
                db_type = normalize_db_type(getattr(svc, "db_type", "") or "")
            drop_sqls = []
            for table_name in tables:
                full = quote_table_name(str(table_name), schema_name, db_type or "mysql")
                if db_type in ("postgresql",):
                    drop_sqls.append(f"DROP TABLE IF EXISTS {full} CASCADE;")
                elif db_type in ("mysql", "mariadb", "dameng"):
                    drop_sqls.append(f"DROP TABLE IF EXISTS {full};")
                elif db_type == "sqlserver":
                    drop_sqls.append(
                        f"IF OBJECT_ID(N'{str(table_name).replace(chr(39), '')}', N'U') "
                        f"IS NOT NULL DROP TABLE {full};"
                    )
                else:
                    drop_sqls.append(
                        f"BEGIN EXECUTE IMMEDIATE 'DROP TABLE {full}'; "
                        "EXCEPTION WHEN OTHERS THEN NULL; END;"
                    )
            if drop_sqls:
                result = await svc.execute_ddl(
                    "\n".join(drop_sqls), database, schema_name or None
                )
                if not result.get("success", False):
                    logger.warning(
                        "回滚删除物理表失败 [%s]: %s",
                        db_config,
                        result.get("message"),
                    )
        except Exception:
            logger.exception("回滚删除物理表异常: db=%s tables=%s", db_config, tables)


async def _auto_rollback_imported_app(
    db: AsyncSession,
    application_id: str,
    app_code: str,
    task_id: Optional[str] = None,
    created_physical_tables: Optional[List[Dict[str, Any]]] = None,
    parked_overwrite: Optional[Dict[str, str]] = None,
) -> tuple[bool, str]:
    """导入失败时级联删除已创建的应用及资源，返回 (是否成功, 说明)。"""
    message = f"导入失败，已自动回滚并删除应用 {app_code} 及已导入资源"
    try:
        # 先清理本次新建的物理表，再删元数据
        await _drop_imported_physical_tables(created_physical_tables or [])
        # 上一资源可能处于失败后的 rollback 状态，确保会话干净
        await db.rollback()
        deleted = await ApplicationService.delete_with_related(
            db, application_id, hard=True, auto_commit=True
        )
        if not deleted:
            message = f"导入失败，自动回滚时未找到应用 {app_code}"
            if task_id:
                await append_task_log(
                    task_id,
                    ref="application",
                    status="failed",
                    message=message,
                )
            await _restore_parked_overwrite_app(db, parked_overwrite)
            return False, message
        if task_id:
            await append_task_log(
                task_id,
                ref="application",
                status="skipped",
                message=message,
            )
        await _restore_parked_overwrite_app(db, parked_overwrite)
        logger.info("导入失败已自动回滚: id=%s code=%s", application_id, app_code)
        return True, message
    except Exception as exc:
        logger.exception("导入失败后自动回滚异常: id=%s code=%s", application_id, app_code)
        message = f"导入失败，且自动回滚失败: {exc}"
        if task_id:
            await append_task_log(
                task_id,
                ref="application",
                status="failed",
                message=message,
            )
        try:
            await _restore_parked_overwrite_app(db, parked_overwrite)
        except Exception:
            logger.exception("覆盖导入回滚后恢复旧应用失败")
        return False, message


async def execute_import(
    db: AsyncSession,
    request: ApplicationImportRequest,
    user_id: Optional[str] = None,
    task_id: Optional[str] = None,
) -> ApplicationImportResult:
    package_data = await get_package(request.package_token)
    if not package_data:
        raise ValueError("应用包已过期或不存在，请重新上传")

    pkg = parse_package(package_data)
    items: List[ImportItemResult] = []
    total = 0

    # 先构建 rename_map，再创建应用，确保 home_path / defaultHomePath 一并重映射
    target_code = (request.target_code or pkg.application.get("code") or "").strip()
    rename_map = dict(request.rename_map or {})
    if request.mode == "create_new" and target_code:
        rename_map = {**_build_app_code_prefix_rename_map(pkg, target_code), **rename_map}

    parked_overwrite: Optional[Dict[str, str]] = None
    try:
        app, parked_overwrite = await _create_target_application(
            db, pkg.application, request, user_id, rename_map=rename_map
        )
    except Exception as exc:
        if task_id:
            await update_task(task_id, status="failed", error=str(exc))
        raise

    # 导入过程中会多次 commit，避免后续访问 ORM 属性触发 lazy load（MissingGreenlet）
    app_id = app.id
    app_code = app.code
    aborted = False
    rolled_back = False
    rollback_message = ""
    created_physical_tables: List[Dict[str, Any]] = []
    pending_publish: List[Dict[str, Any]] = []

    try:
        ctx = ImportContext(
            application_id=app_id,
            mode=request.mode,
            user_id=user_id,
            connection_map=request.connection_map,
            connection_passwords=request.connection_passwords,
            resource_actions=request.resource_actions,
            rename_map=rename_map,
            form_defaults=request.form_defaults,
            created_physical_tables=created_physical_tables,
            pending_publish=pending_publish,
            parked_overwrite=parked_overwrite,
        )
        await _normalize_oracle_like_form_defaults(db, ctx)

        import_order = [
            ref for ref in build_import_order(pkg.resource_index, pkg.dependencies)
            if parse_ref(ref)[0] != RESOURCE_MENU
        ]
        menus = pkg.resources.get(RESOURCE_MENU)
        menu_list = menus if isinstance(menus, list) else []
        total = len(import_order) + (1 if menu_list else 0)
        if task_id:
            await update_task(task_id, status="running", total=total, progress=0, current_ref="")
            await append_task_log(
                task_id,
                ref="application",
                status="running",
                message="开始导入资源",
            )

        for idx, ref in enumerate(import_order):
            if task_id:
                await append_task_log(task_id, ref=ref, status="running", message="")
                await update_task(
                    task_id, progress=idx, total=total, current_ref=ref, status="running"
                )

            rtype, code = parse_ref(ref)
            payload = _get_package_resource_payload(pkg, rtype, code)
            if not payload:
                result = ImportItemResult(ref=ref, status="skipped", message="包内无此资源")
                items.append(result)
                await _record_task_item(task_id, result)
                if task_id:
                    await update_task(task_id, progress=idx + 1)
                continue

            result = await _import_single_resource(db, rtype, code, payload, ctx)
            items.append(result)
            await _record_task_item(task_id, result)
            if task_id:
                await update_task(task_id, progress=idx + 1)
            if result.status == "success":
                await db.commit()
            elif result.status == "failed":
                await db.rollback()
                # 失败即中止，避免继续写入更多半成品资源
                aborted = True
                remaining = len(import_order) - (idx + 1) + (1 if menu_list else 0)
                if remaining > 0 and task_id:
                    await append_task_log(
                        task_id,
                        ref="application",
                        status="skipped",
                        message=f"因资源导入失败已中止，跳过剩余 {remaining} 项",
                    )
                break

        if not aborted:
            pass

        menu_ref = make_ref(RESOURCE_MENU, "_all")
        if not aborted and menu_list and _resolve_action(ctx, menu_ref) != "skip":
            if task_id:
                await append_task_log(task_id, ref=menu_ref, status="running", message="")
                await update_task(task_id, current_ref=menu_ref)
            try:
                remapped_menus = _remap_menu_items(menu_list, ctx)
                await menu_import_export.import_menus(db, remapped_menus, app_id, request.mode)
                await db.commit()
                menu_result = ImportItemResult(
                    ref=menu_ref,
                    status="success",
                    message=f"导入 {len(menu_list)} 条菜单",
                )
                items.append(menu_result)
                await _record_task_item(task_id, menu_result)
            except Exception as exc:
                await db.rollback()
                menu_result = ImportItemResult(ref=menu_ref, status="failed", message=str(exc))
                items.append(menu_result)
                await _record_task_item(task_id, menu_result)
                aborted = True
            if task_id:
                await update_task(task_id, progress=total)

        failed_count = sum(1 for i in items if i.status == "failed")
        if failed_count == 0 and not aborted:
            # 菜单导入后：按源应用状态恢复 form/page/workflow 发布
            try:
                await _restore_pending_publish(db, ctx)
            except Exception as exc:
                logger.exception("恢复资源发布状态失败: %s", exc)
                pub_fail = ImportItemResult(
                    ref="application",
                    status="failed",
                    message=str(exc),
                )
                items.append(pub_fail)
                if task_id:
                    await _record_task_item(task_id, pub_fail)
                rolled_back, rollback_message = await _auto_rollback_imported_app(
                    db,
                    app_id,
                    app_code,
                    task_id=task_id,
                    created_physical_tables=created_physical_tables,
                    parked_overwrite=parked_overwrite,
                )
            else:
                if request.publish_after_import:
                    await ApplicationService.publish(db, app_id, auto_commit=True)

                from core.menu.service import MenuService
                await MenuService.invalidate_app_menu_cache(app_code)
                await MenuService.invalidate_cache()
        else:
            # create_new / merge / overwrite 均会新建应用壳，失败后自动回滚
            rolled_back, rollback_message = await _auto_rollback_imported_app(
                db,
                app_id,
                app_code,
                task_id=task_id,
                created_physical_tables=created_physical_tables,
                parked_overwrite=parked_overwrite,
            )
    except Exception as exc:
        # 未捕获异常：尽量回滚已创建的应用，再向上抛出
        logger.exception("导入过程异常: app=%s", app_code)
        rolled_back, rollback_message = await _auto_rollback_imported_app(
            db,
            app_id,
            app_code,
            task_id=task_id,
            created_physical_tables=created_physical_tables,
            parked_overwrite=parked_overwrite,
        )
        if task_id:
            await update_task(
                task_id,
                status="failed",
                error=str(exc),
                result=ApplicationImportResult(
                    success=False,
                    imported_application_id=None if rolled_back else app_id,
                    imported_application_code=None if rolled_back else app_code,
                    items=items,
                    success_count=sum(1 for i in items if i.status == "success"),
                    skipped_count=sum(1 for i in items if i.status == "skipped"),
                    failed_count=sum(1 for i in items if i.status == "failed") + 1,
                    rolled_back=rolled_back,
                    rollback_message=rollback_message,
                ).model_dump(),
            )
        raise

    success_count = sum(1 for i in items if i.status == "success")
    skipped_count = sum(1 for i in items if i.status == "skipped")
    failed_count = sum(1 for i in items if i.status == "failed")
    success = failed_count == 0 and not aborted

    result = ApplicationImportResult(
        success=success,
        imported_application_id=None if rolled_back else app_id,
        imported_application_code=None if rolled_back else app_code,
        items=items,
        success_count=success_count,
        skipped_count=skipped_count,
        failed_count=failed_count,
        rolled_back=rolled_back,
        rollback_message=rollback_message,
    )

    if task_id:
        error_msg = None
        if not success:
            error_msg = rollback_message or f"{failed_count} 个资源导入失败"
        await update_task(
            task_id,
            status="completed" if success else "failed",
            progress=total or len(items),
            total=total or len(items),
            current_ref="",
            result=result.model_dump(),
            error=error_msg,
        )

    if result.success:
        await _purge_parked_overwrite_app(db, parked_overwrite)
        await remove_package(request.package_token)
    return result


async def _validate_form_target_connection(
    db: AsyncSession,
    request: ApplicationImportRequest,
) -> None:
    """create_new 且需自动建表时，导入前校验目标连接可达，避免半成品应用。"""
    fd = request.form_defaults
    if request.mode != "create_new" or not fd.auto_create_tables:
        return
    db_cfg = (fd.default_db_config or "").strip()
    if not db_cfg:
        raise ValueError("请选择表单建表目标连接")
    from core.database_connection.resolver import ConnectionResolver
    from core.database_connection.service import DatabaseConnectionService

    # default 是平台虚拟连接；自定义连接走 ConnectionResolver（含禁用校验）
    try:
        info = await ConnectionResolver.resolve(db_cfg, db)
    except ValueError as exc:
        raise ValueError(f"数据库连接不存在或已禁用: {db_cfg}") from exc

    result = await DatabaseConnectionService.test_connection_info(info)
    if result.get("success"):
        return

    detail = (result.get("message") or "数据库连接失败").strip()
    host = info.host or ""
    port = info.port or ""
    raise ValueError(
        f"表单建表目标连接 [{db_cfg}] 不可用（{host}:{port}）：{detail}。"
        "请先在「数据库连接」中测试连通性，或更换可达的连接后再导入。"
    )


async def import_application(
    db: AsyncSession,
    request: ApplicationImportRequest,
    user_id: Optional[str] = None,
    background_tasks: Any = None,
) -> ApplicationImportResult:
    package_data = await get_package(request.package_token)
    if not package_data:
        raise ValueError("应用包已过期或不存在，请重新上传")

    pkg = parse_package(package_data)
    await _validate_form_target_connection(db, request)

    total_resources = 0
    for v in pkg.resources.values():
        if isinstance(v, dict):
            total_resources += len(v)
        elif isinstance(v, list):
            total_resources += 1

    if total_resources >= ASYNC_IMPORT_THRESHOLD:
        task_id = await create_task()
        await update_task(task_id, status="pending", total=max(total_resources, 1))

        async def _run():
            from app.database import AsyncSessionLocal
            async with AsyncSessionLocal() as session:
                try:
                    await execute_import(session, request, user_id, task_id)
                except Exception as exc:
                    logger.exception("异步导入失败: %s", exc)
                    await append_task_log(
                        task_id,
                        ref="application",
                        status="failed",
                        message=str(exc),
                    )
                    await update_task(task_id, status="failed", error=str(exc))

        if background_tasks is not None:
            background_tasks.add_task(_run)
        else:
            asyncio.create_task(_run())
        return ApplicationImportResult(
            success=True,
            async_mode=True,
            task_id=task_id,
        )

    return await execute_import(db, request, user_id)


async def get_import_task_status(task_id: str) -> Optional[ImportTaskStatus]:
    task = await get_task(task_id)
    if not task:
        return None
    result = None
    if task.result:
        result = ApplicationImportResult(**task.result)
    return ImportTaskStatus(
        task_id=task.task_id,
        status=task.status,
        progress=task.progress,
        total=task.total,
        current_ref=task.current_ref,
        result=result,
        error=task.error,
        items=[ImportItemResult(**item) for item in (task.items or [])],
        logs=[ImportLogEntry(**log) for log in (task.logs or [])],
        success_count=task.success_count,
        skipped_count=task.skipped_count,
        failed_count=task.failed_count,
    )


async def rollback_import(db: AsyncSession, application_id: str) -> bool:
    return await ApplicationService.delete_with_related(db, application_id, hard=True)
