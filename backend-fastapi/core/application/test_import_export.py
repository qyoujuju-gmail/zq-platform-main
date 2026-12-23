#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""应用导入导出单元测试"""
import json
import zipfile
import io

import pytest

from core.application.dependency_graph import (
    build_import_order,
    extract_agent_dependencies,
    extract_ai_workflow_dependencies,
    extract_form_dependencies,
    extract_page_dependencies,
    make_ref,
    parse_ref,
    sanitize_report_export,
    split_blocking_missing_dependencies,
    find_similar_connection_code_pairs,
)
from core.application.import_export import (
    ImportContext,
    _apply_cross_resource_refs,
    _apply_form_defaults,
    _build_app_code_prefix_rename_map,
    _get_package_resource_payload,
    _remap_app_config,
    _remap_code_ref,
    _remap_menu_items,
    _remap_route_path,
    _sanitize_export_payload,
    _skip_on_conflict,
)
from core.application.import_export_schema import (
    ApplicationExportOptions,
    FormImportDefaults,
)
from core.application.package_builder import build_package, parse_package, validate_package_format


def test_make_ref_and_parse_ref():
    ref = make_ref("form", "customer")
    assert ref == "form:customer"
    rtype, code = parse_ref(ref)
    assert rtype == "form"
    assert code == "customer"


def test_extract_form_dependencies():
    deps = extract_form_dependencies({
        "code": "customer",
        "db_config": "erp_db",
        "list_config": {
            "toolbarButtons": [
                {"actionConfig": {"printTemplateCodes": ["invoice_print"]}}
            ],
            "columns": [{"dictCode": "status"}],
        },
        "form_config": {
            "schema": [
                {
                    "props": {"actionPrintTemplateCodes": ["shipping_print"]},
                    "dataSource": {"dataSourceCode": "sales_ds"},
                },
                {"props": {"formCode": "order"}},
            ]
        },
    })
    assert any(d["to"] == "database_connection:erp_db" for d in deps)
    assert any(d["to"] == "dict:status" for d in deps)
    assert any(d["to"] == "data_source:sales_ds" for d in deps)
    assert any(d["to"] == "form:order" for d in deps)


def test_build_import_order():
    index = [
        {"type": "page", "code": "home"},
        {"type": "form", "code": "leave_form"},
        {"type": "dict", "code": "status"},
    ]
    order = build_import_order(index)
    assert order.index("dict:status") < order.index("form:leave_form")
    assert order.index("form:leave_form") < order.index("page:home")


def test_import_levels_knowledge_base_before_ai():
    from core.application.package_constants import IMPORT_LEVELS

    flat = [t for level in IMPORT_LEVELS for t in level]
    assert flat.index("knowledge_base") < flat.index("ai_workflow")
    assert flat.index("ai_workflow") < flat.index("agent")


def test_build_import_order_ai_subflow_topo():
    index = [
        {"type": "ai_workflow", "code": "parent_flow"},
        {"type": "ai_workflow", "code": "child_flow"},
        {"type": "knowledge_base", "code": "kb1"},
        {"type": "agent", "code": "bot"},
    ]
    deps = [
        {
            "from": "ai_workflow:parent_flow",
            "to": "ai_workflow:child_flow",
            "ref_type": "subflow_code",
        },
        {
            "from": "ai_workflow:parent_flow",
            "to": "knowledge_base:kb1",
            "ref_type": "knowledge_base_code",
        },
    ]
    order = build_import_order(index, deps)
    assert order.index("knowledge_base:kb1") < order.index("ai_workflow:child_flow")
    assert order.index("ai_workflow:child_flow") < order.index("ai_workflow:parent_flow")
    assert order.index("ai_workflow:parent_flow") < order.index("agent:bot")


def test_sanitize_report_export():
    payload = {
        "code": "sales",
        "datasets": [{"data_source_id": "id1", "data_source_code": "ds1"}],
    }
    result = sanitize_report_export(payload)
    assert "data_source_id" not in result["datasets"][0]
    assert result["datasets"][0]["data_source_code"] == "ds1"


def test_skip_on_conflict_modes():
    merge_ctx = ImportContext(application_id="app1", mode="merge")
    create_ctx = ImportContext(application_id="app1", mode="create_new")
    overwrite_ctx = ImportContext(application_id="app1", mode="overwrite")
    assert _skip_on_conflict(merge_ctx) is True
    assert _skip_on_conflict(create_ctx) is False
    assert _skip_on_conflict(overwrite_ctx) is False


def test_build_app_code_prefix_rename_map():
    from core.application.package_builder import parse_package, build_package

    package_bytes = build_package(
        application={"name": "CRM", "code": "crm", "version": 1},
        resources={
            "form": {
                "customer": {
                    "name": "客户",
                    "code": "customer",
                    "main_table": "t1",
                    "db_config": "default",
                    "form_config": {},
                },
            },
            "data_source": {
                "sales_ds": {"name": "销售", "code": "sales_ds", "source_type": "static"},
            },
            "menu": [{"name": "Home", "path": "/"}],
        },
        options={},
        dependencies=[],
    )
    pkg = parse_package(package_bytes)
    rename_map = _build_app_code_prefix_rename_map(pkg, "ems_import")
    assert rename_map["form:customer"] == "ems_import_customer"
    assert rename_map["data_source:sales_ds"] == "ems_import_sales_ds"
    assert "menu:_all" not in rename_map


def test_normalize_form_defaults_database_for_dameng():
    from core.application.import_export import _normalize_form_defaults_database
    from core.application.import_export_schema import FormImportDefaults

    defaults = FormImportDefaults(
        default_db_config="dm8",
        default_database="ems_import_c",
        default_schema="ems_import_c",
        auto_create_tables=True,
    )
    normalized = _normalize_form_defaults_database(
        defaults,
        db_type="dameng",
        conn_database="",
    )
    assert normalized.default_database == "DAMENG"
    assert normalized.default_schema == "ems_import_c"

    normalized_named = _normalize_form_defaults_database(
        defaults,
        db_type="dm8",
        conn_database="PROD_DM",
    )
    assert normalized_named.default_database == "PROD_DM"


def test_validate_form_target_accepts_default_connection(monkeypatch):
    """平台虚拟连接 default 不在连接表中，校验应走 ConnectionResolver。"""
    import asyncio
    from types import SimpleNamespace

    from core.application.import_export import _validate_form_target_connection
    from core.application.import_export_schema import (
        ApplicationImportRequest,
        FormImportDefaults,
    )
    from core.database_connection.resolver import ConnectionInfo, ConnectionResolver
    from core.database_connection.service import DatabaseConnectionService

    info = ConnectionInfo(
        code="default",
        db_type="postgresql",
        host="127.0.0.1",
        port=5432,
        user="postgres",
        password="",
        database="zq",
        is_system=True,
    )

    async def fake_resolve(code, db=None):
        assert code == "default"
        return info

    async def fake_test(connection_info):
        assert connection_info.code == "default"
        return {"success": True, "message": "ok"}

    monkeypatch.setattr(ConnectionResolver, "resolve", fake_resolve)
    monkeypatch.setattr(DatabaseConnectionService, "test_connection_info", fake_test)

    request = ApplicationImportRequest(
        package_token="tok",
        mode="create_new",
        form_defaults=FormImportDefaults(
            auto_create_tables=True,
            default_db_config="default",
            default_database="zq",
            default_schema="app1",
        ),
    )
    asyncio.run(_validate_form_target_connection(SimpleNamespace(), request))


def test_apply_form_defaults():
    from core.application.import_export_schema import FormImportDefaults

    ctx = ImportContext(
        application_id="app1",
        mode="create_new",
        connection_map={"erp_db": "prod_db"},
        form_defaults=FormImportDefaults(
            default_db_config="erp_db",
            default_database="crm",
            default_schema="app_schema",
            auto_create_tables=True,
        ),
    )
    data = {
        "db_config": "legacy_conn",
        "main_table": "t1",
        "main_table_database": "old_db",
        "main_table_schema": "old_schema",
        "sub_tables": [{"table_name": "t1_line"}],
        "form_config": {
            "tableConfigs": [
                {"tableName": "t1", "meta": {}},
                {"tableName": "t1_line", "meta": {}, "type": "sub"},
            ],
        },
    }
    _apply_form_defaults(data, ctx)
    assert data["db_config"] == "erp_db"
    assert data["main_table_database"] == "crm"
    assert data["main_table_schema"] == "app_schema"
    assert data["sub_tables"][0]["table_database"] == "crm"
    assert data["sub_tables"][0]["table_schema"] == "app_schema"
    assert data["form_config"]["tableConfigs"][0]["meta"]["database"] == "crm"
    assert data["form_config"]["tableConfigs"][0]["meta"]["schema"] == "app_schema"


def test_remap_code_ref_and_cross_resource_refs():
    ctx = ImportContext(
        application_id="app1",
        mode="create_new",
        connection_map={"erp_db": "prod_db"},
        rename_map={
            "form:customer": "customer_v2",
            "form:order": "order_v2",
            "dict:status": "status_v2",
            "data_source:sales_ds": "sales_ds_v2",
            "print:invoice_print": "invoice_print_v2",
            "database_connection:erp_db": "erp_db_v2",
        },
    )
    assert _remap_code_ref(ctx, "form", "customer") == "customer_v2"

    workflow = {
        "code": "leave",
        "form_code": "customer",
        "document_template_codes": ["invoice"],
        "print_template_codes": ["invoice_print"],
    }
    _apply_cross_resource_refs("workflow", workflow, ctx)
    assert workflow["form_code"] == "customer_v2"
    assert workflow["print_template_codes"] == ["invoice_print_v2"]

    print_payload = {
        "datasets": [
            {"source_type": "online_form", "form_code": "customer"},
            {"source_type": "data_source", "data_source_code": "sales_ds"},
        ],
    }
    _apply_cross_resource_refs("print", print_payload, ctx)
    assert print_payload["datasets"][0]["form_code"] == "customer_v2"
    assert print_payload["datasets"][1]["data_source_code"] == "sales_ds_v2"

    form_payload = {
        "code": "customer",
        "db_config": "erp_db",
        "form_config": {
            "schema": [
                {
                    "dataSource": {
                        "type": "dict",
                        "dictCode": "status",
                    }
                },
                {
                    "props": {
                        "dataSourceCode": "sales_ds",
                        "formCode": "order",
                    }
                },
            ]
        },
        "list_config": {
            "columns": [{"dictCode": "status", "dataSourceCode": "sales_ds"}]
        },
    }
    _apply_cross_resource_refs("form", form_payload, ctx)
    assert form_payload["form_config"]["schema"][0]["dataSource"]["dictCode"] == "status_v2"
    assert form_payload["form_config"]["schema"][1]["props"]["dataSourceCode"] == "sales_ds_v2"
    assert form_payload["form_config"]["schema"][1]["props"]["formCode"] == "order_v2"
    assert form_payload["list_config"]["columns"][0]["dictCode"] == "status_v2"

    report = {
        "datasets": [
            {"data_source_code": "sales_ds", "data_source_id": "old-id"},
        ],
    }
    _apply_cross_resource_refs("report", report, ctx)
    assert report["datasets"][0]["data_source_code"] == "sales_ds_v2"
    assert "data_source_id" not in report["datasets"][0]


def test_apply_form_defaults_uses_rename_map_for_db_config():
    ctx = ImportContext(
        application_id="app1",
        mode="merge",
        rename_map={"database_connection:erp_db": "erp_db_v2"},
        form_defaults=FormImportDefaults(auto_create_tables=False),
    )
    data = {"code": "customer", "db_config": "erp_db", "form_config": {}}
    _apply_form_defaults(data, ctx)
    assert data["db_config"] == "erp_db_v2"


def test_sanitize_agent_clears_refs_when_excluded():
    opts = ApplicationExportOptions(
        include_ai_workflows=False,
        include_knowledge_bases=False,
    )
    result = _sanitize_export_payload(
        "agent",
        {
            "code": "bot",
            "workflow_code": "wf1",
            "knowledge_base_codes": ["kb1"],
        },
        opts,
    )
    assert result["workflow_code"] == ""
    assert result["knowledge_base_codes"] == []
    assert result.get("_warnings")


def test_sanitize_workflow_blocks_when_forms_excluded():
    opts = ApplicationExportOptions(include_forms=False)
    result = _sanitize_export_payload(
        "workflow",
        {"code": "leave", "form_code": "leave_form"},
        opts,
    )
    assert any("form_code" in b for b in (result.get("_export_blockers") or []))


def test_import_has_physical_tables():
    from online_dev.form_manager.service import FormService

    assert FormService._import_has_physical_tables({"main_table": ""}, []) is False
    assert FormService._import_has_physical_tables({"main_table": "t1"}, []) is True
    assert (
        FormService._import_has_physical_tables(
            {"main_table": "", "sub_tables": [{"table_name": "s1"}]},
            [],
        )
        is True
    )
    assert (
        FormService._import_has_physical_tables(
            {"main_table": ""},
            [{"tableName": "t1"}],
        )
        is True
    )


def test_resolve_view_menu_name_prefers_existing_menu():
    from online_dev.form_manager.service import FormService

    view = {"name": "默认列表"}
    # 导入恢复：不传 menu_name，保留菜单管理改过的名称
    assert (
        FormService._resolve_view_menu_name(
            item={"view_id": "v1", "enabled": True},
            view=view,
            form_name="订单",
            existing_menu_display="AAAA",
        )
        == "AAAA"
    )
    # 发布弹窗显式改名
    assert (
        FormService._resolve_view_menu_name(
            item={"view_id": "v1", "menu_name": "BBBB"},
            view=view,
            form_name="订单",
            existing_menu_display="AAAA",
        )
        == "BBBB"
    )
    # 新建菜单：无已有菜单时回退视图名
    assert (
        FormService._resolve_view_menu_name(
            item={"view_id": "v1"},
            view=view,
            form_name="订单",
            existing_menu_display=None,
        )
        == "默认列表"
    )


def test_form_build_import_publish_config():
    from types import SimpleNamespace

    from online_dev.form_manager.service import FormService

    form = SimpleNamespace(
        name="订单",
        status="published",
        list_config={
            "publish_config": {
                "allow_add": True,
                "allow_edit": False,
                "allow_delete": True,
                "allow_export": True,
                "allow_import": False,
                "published_views": [
                    {"view_id": "v1", "view_type": "list"},
                ],
            }
        },
        views_config={
            "views": [
                {
                    "id": "v1",
                    "name": "列表",
                    "type": "list",
                    "publish": {
                        "enabled": True,
                        "menu_name": "订单列表",
                        "menu_parent_id": "should-not-export",
                        "menu_icon": "lucide:list",
                        "menu_order": 2,
                    },
                },
                {
                    "id": "v2",
                    "name": "未发布视图",
                    "type": "form",
                    "publish": {"enabled": True, "menu_name": "不应导出"},
                },
            ]
        },
    )
    cfg = FormService._build_import_publish_config(form)
    assert cfg["allow_edit"] is False
    assert len(cfg["view_menus"]) == 1
    assert cfg["view_menus"][0]["view_id"] == "v1"
    assert cfg["view_menus"][0]["menu_name"] == "订单列表"
    assert "menu_parent_id" not in cfg["view_menus"][0]

    # 草稿：无 published_views 时不导出误发菜单
    draft = SimpleNamespace(
        name="草稿",
        status="draft",
        list_config={},
        views_config={
            "views": [
                {"id": "d1", "name": "列表", "type": "list", "publish": {"enabled": True}},
            ]
        },
    )
    draft_cfg = FormService._build_import_publish_config(draft)
    assert draft_cfg["view_menus"] == []


def test_screen_and_scheduler_remap_and_deps():
    from core.application.dependency_graph import (
        extract_scheduler_dependencies,
        extract_screen_dependencies,
    )

    ctx = ImportContext(
        application_id="app1",
        mode="create_new",
        rename_map={
            "data_source:sales_ds": "sales_ds_v2",
            "ai_workflow:daily_wf": "daily_wf_v2",
        },
    )
    screen = {
        "code": "board",
        "screen_config": {
            "widgets": [
                {"dataSource": {"dataSourceCode": "sales_ds"}},
                {"option": {"optionDataSourceCode": "sales_ds"}},
            ]
        },
    }
    _apply_cross_resource_refs("screen", screen, ctx)
    assert (
        screen["screen_config"]["widgets"][0]["dataSource"]["dataSourceCode"]
        == "sales_ds_v2"
    )
    assert (
        screen["screen_config"]["widgets"][1]["option"]["optionDataSourceCode"]
        == "sales_ds_v2"
    )
    screen_deps = extract_screen_dependencies({
        "code": "board",
        "screen_config": screen["screen_config"],
    })
    assert screen_deps == []

    job = {"code": "job1", "task_kwargs": {"workflow_code": "daily_wf"}}
    _apply_cross_resource_refs("scheduler_job", job, ctx)
    assert job["task_kwargs"]["workflow_code"] == "daily_wf_v2"
    job_deps = extract_scheduler_dependencies(job)
    assert any(d["to"] == "ai_workflow:daily_wf_v2" for d in job_deps)


def test_strip_form_html_data_source_refs():
    from core.application.import_export import _strip_form_dict_ds_refs
    from core.application.dependency_graph import extract_form_dependencies

    payload = {
        "code": "order",
        "form_config": {
            "schema": [
                {
                    "data-source": '{"type":"dict","dictCode":"status"}',
                    "dataSource": {"type": "dataSource", "dataSourceCode": "ds1"},
                }
            ]
        },
    }
    deps = extract_form_dependencies(payload)
    assert any(d["to"] == "dict:status" for d in deps)
    assert any(d["to"] == "data_source:ds1" for d in deps)

    stripped = _strip_form_dict_ds_refs(
        payload, strip_dicts=True, strip_data_sources=True
    )
    node = stripped["form_config"]["schema"][0]
    assert "dictCode" not in json.loads(node["data-source"])
    assert "dataSourceCode" not in node["dataSource"]


def test_page_agent_and_menu_remap():
    ctx = ImportContext(
        application_id="app1",
        mode="create_new",
        rename_map={
            "form:customer": "customer_v2",
            "page:dashboard": "dashboard_v2",
            "data_source:sales_ds": "sales_ds_v2",
            "ai_workflow:sub_flow": "sub_flow_v2",
            "knowledge_base:kb1": "kb1_v2",
        },
    )

    page = {
        "code": "dashboard",
        "page_config": {
            "widgets": [
                {"props": {"formCode": "customer", "optionDataSourceCode": "sales_ds"}},
                {"dataSource": {"dataSourceCode": "sales_ds"}},
            ],
        },
    }
    _apply_cross_resource_refs("page", page, ctx)
    assert page["page_config"]["widgets"][0]["props"]["formCode"] == "customer_v2"
    assert page["page_config"]["widgets"][0]["props"]["optionDataSourceCode"] == "sales_ds_v2"

    agent = {"workflow_code": "sub_flow", "knowledge_base_codes": ["kb1"]}
    _apply_cross_resource_refs("agent", agent, ctx)
    assert agent["workflow_code"] == "sub_flow_v2"
    assert agent["knowledge_base_codes"] == ["kb1_v2"]

    ai_wf = {"definition": {"nodes": [{"data": {"subflow_code": "sub_flow"}}]}}
    _apply_cross_resource_refs("ai_workflow", ai_wf, ctx)
    assert ai_wf["definition"]["nodes"][0]["data"]["subflow_code"] == "sub_flow_v2"

    menus = [{"path": "/form-render/customer", "redirect": "/page-render/dashboard"}]
    remapped = _remap_menu_items(menus, ctx)
    assert remapped[0]["path"] == "/form-render/customer_v2"
    assert remapped[0]["redirect"] == "/page-render/dashboard_v2"
    assert _remap_route_path("/report-render/rpt1", ctx) == "/report-render/rpt1"


def test_extract_page_dependencies():
    deps = extract_page_dependencies({
        "code": "dashboard",
        "page_config": {
            "widgets": [
                {"props": {"formCode": "customer"}},
                {"dataSource": {"dataSourceCode": "sales_ds"}},
            ],
        },
    })
    assert len(deps) == 2
    assert deps[0]["to"] == "form:customer"
    assert deps[1]["to"] == "data_source:sales_ds"


def test_extract_agent_and_ai_workflow_dependencies():
    agent_deps = extract_agent_dependencies({
        "code": "support_bot",
        "workflow_code": "rag_flow",
        "knowledge_base_codes": ["kb1", "kb2"],
    })
    assert len(agent_deps) == 3
    assert agent_deps[0]["to"] == "ai_workflow:rag_flow"
    assert agent_deps[1]["to"] == "knowledge_base:kb1"

    wf_deps = extract_ai_workflow_dependencies({
        "code": "rag_flow",
        "definition": {
            "nodes": [
                {"data": {"subflow_code": "sub_flow", "knowledge_base_codes": ["kb1"]}},
            ],
        },
    })
    assert len(wf_deps) == 2
    assert wf_deps[0]["to"] == "ai_workflow:sub_flow"
    assert wf_deps[1]["to"] == "knowledge_base:kb1"


def test_page_quick_links_and_app_config_remap():
    ctx = ImportContext(
        application_id="app1",
        mode="create_new",
        rename_map={
            "form:customer": "customer_v2",
            "page:dashboard": "dashboard_v2",
        },
    )

    page = {
        "code": "home",
        "page_config": {
            "widgets": [
                {
                    "type": "quick-links",
                    "props": {
                        "menus": [
                            {"id": "menu-old-id", "path": "/form-render/customer", "title": "客户"},
                            None,
                        ],
                    },
                },
            ],
        },
    }
    _apply_cross_resource_refs("page", page, ctx)
    menu = page["page_config"]["widgets"][0]["props"]["menus"][0]
    assert menu["path"] == "/form-render/customer_v2"
    assert "id" not in menu

    config = {"app": {"defaultHomePath": "/page-render/dashboard"}}
    remapped = _remap_app_config(config, ctx)
    assert remapped["app"]["defaultHomePath"] == "/page-render/dashboard_v2"


def test_ai_workflow_kb_codes_remap():
    ctx = ImportContext(
        application_id="app1",
        mode="create_new",
        rename_map={"knowledge_base:kb1": "kb1_v2", "ai_workflow:sub": "sub_v2"},
    )
    data = {
        "definition": {
            "nodes": [
                {
                    "data": {
                        "subflow_code": "sub",
                        "knowledge_base_codes": ["kb1"],
                    },
                },
            ],
        },
    }
    _apply_cross_resource_refs("ai_workflow", data, ctx)
    node_data = data["definition"]["nodes"][0]["data"]
    assert node_data["subflow_code"] == "sub_v2"
    assert node_data["knowledge_base_codes"] == ["kb1_v2"]


def test_split_blocking_missing_dependencies():
    missing = [
        {"from": "form:a", "to": "database_connection:erp_db", "ref_type": "db_config"},
        {"from": "form:b", "to": "database_connection:default", "ref_type": "db_config"},
        {"from": "workflow:w", "to": "form:missing_form", "ref_type": "form_code"},
    ]
    blocking, infra = split_blocking_missing_dependencies(missing)
    assert len(blocking) == 1
    assert blocking[0]["to"] == "form:missing_form"
    assert len(infra) == 1
    assert infra[0]["to"] == "database_connection:erp_db"


def test_find_similar_connection_code_pairs():
    pairs = find_similar_connection_code_pairs({"shengzhen", "shenzhen", "prod_db"})
    assert ("shengzhen", "shenzhen") in pairs or ("shenzhen", "shengzhen") in pairs
    assert not find_similar_connection_code_pairs({"prod_db", "test_db"})


def test_sanitize_form_export_strips_ddl():
    opts = ApplicationExportOptions(include_form_ddl_metadata=False)
    payload = {
        "code": "customer",
        "table_ddl": {"main_table": "CREATE TABLE ..."},
        "table_ddl_available": True,
        "form_config": {},
    }
    result = _sanitize_export_payload("form", payload, opts)
    assert "table_ddl" not in result
    assert "table_ddl_available" not in result
    assert result["code"] == "customer"


def test_sanitize_workflow_export_strips_print_template_ids():
    opts = ApplicationExportOptions()
    payload = {
        "code": "leave",
        "form_code": "leave_form",
        "print_template_codes": ["leave_print"],
        "print_template_ids": ["tpl-1"],
    }
    result = _sanitize_export_payload("workflow", payload, opts)
    assert "print_template_ids" not in result
    assert result["print_template_codes"] == ["leave_print"]


def test_sanitize_workflow_export_clears_prints_when_excluded():
    opts = ApplicationExportOptions(include_prints=False)
    payload = {
        "code": "leave",
        "form_code": "leave_form",
        "print_template_codes": ["leave_print"],
    }
    result = _sanitize_export_payload("workflow", payload, opts)
    assert result["print_template_codes"] == []
    assert any("未导出打印模板" in w for w in (result.get("_warnings") or []))


def test_sanitize_workflow_export_clears_documents_when_excluded():
    opts = ApplicationExportOptions(include_documents=False)
    payload = {
        "code": "leave",
        "form_code": "leave_form",
        "document_template_codes": ["leave_doc"],
    }
    result = _sanitize_export_payload("workflow", payload, opts)
    assert result["document_template_codes"] == []
    assert any("未导出文档模板" in w for w in (result.get("_warnings") or []))


def test_strip_form_print_refs():
    from core.application.import_export import _strip_form_print_refs

    payload = {
        "code": "order",
        "list_config": {
            "toolbarButtons": [
                {
                    "actionType": "print_template",
                    "actionConfig": {
                        "printTemplateIds": ["id-1"],
                        "printTemplateCodes": ["p1"],
                        "templateIds": ["legacy-id"],
                    },
                },
                {
                    "actionType": "generate_document",
                    "actionConfig": {"templateIds": ["doc-1"]},
                },
            ]
        },
        "form_config": {
            "schema": [
                {
                    "props": {
                        "actionPrintTemplateIds": ["id-2"],
                        "actionPrintTemplateCodes": ["p2"],
                    }
                }
            ]
        },
    }
    result = _strip_form_print_refs(payload)
    btn = result["list_config"]["toolbarButtons"][0]["actionConfig"]
    assert "printTemplateIds" not in btn
    assert "printTemplateCodes" not in btn
    assert "templateIds" not in btn
    doc_btn = result["list_config"]["toolbarButtons"][1]["actionConfig"]
    assert doc_btn["templateIds"] == ["doc-1"]
    props = result["form_config"]["schema"][0]["props"]
    assert "actionPrintTemplateIds" not in props
    assert "actionPrintTemplateCodes" not in props
    assert any("未导出打印模板" in w for w in (result.get("_warnings") or []))


def test_extract_print_and_workflow_print_dependencies():
    from core.application.dependency_graph import (
        extract_print_dependencies,
        extract_workflow_dependencies,
    )

    print_deps = extract_print_dependencies({
        "code": "invoice_print",
        "datasets": [
            {"source_type": "online_form", "form_code": "order"},
            {"source_type": "data_source", "data_source_code": "ds1"},
            {"source_type": "workflow_context"},
        ],
    })
    assert print_deps == []

    wf_deps = extract_workflow_dependencies({
        "code": "leave",
        "form_code": "leave_form",
        "print_template_codes": ["invoice_print"],
    })
    assert wf_deps == []


def test_import_levels_form_before_page():
    from core.application.package_constants import IMPORT_LEVELS

    flat = [t for level in IMPORT_LEVELS for t in level]
    assert flat.index("form") < flat.index("page")
    assert flat.index("knowledge_base") < flat.index("ai_workflow")


def test_workflow_flow_definition_deps_and_topo():
    from core.application.dependency_graph import (
        build_import_order,
        extract_workflow_dependencies,
    )

    payload = {
        "code": "parent_wf",
        "form_code": "f1",
        "flow_definition": {
            "nodes": {
                "type": "start",
                "children": {
                    "type": "subflow",
                    "config": {"subflowCode": "child_wf"},
                },
            }
        },
    }
    deps = extract_workflow_dependencies(payload)
    assert deps == []

    order = build_import_order(
        [
            {"type": "form", "code": "f1"},
            {"type": "page", "code": "home"},
        ],
        deps,
    )
    assert order.index("form:f1") < order.index("page:home")


def test_remap_workflow_flow_definition_codes():
    from core.application.import_export import (
        ImportContext,
        _remap_workflow_flow_definition_codes,
    )

    flow = {
        "nodes": {
            "type": "subflow",
            "config": {"subflowCode": "child"},
            "children": {
                "type": "ai_workflow",
                "config": {"aiWorkflowCode": "ai1"},
            },
        }
    }
    ctx = ImportContext(
        application_id="app1",
        mode="create_new",
        rename_map={
            "workflow:child": "app_child",
            "ai_workflow:ai1": "app_ai1",
        },
    )
    _remap_workflow_flow_definition_codes(flow, ctx)
    assert flow["nodes"]["config"]["subflowCode"] == "child"
    assert flow["nodes"]["children"]["config"]["aiWorkflowCode"] == "ai1"


def test_sanitize_print_export():
    from core.application.dependency_graph import sanitize_print_export

    result = sanitize_print_export({
        "code": "p1",
        "datasets": [
            {
                "source_type": "data_source",
                "data_source_id": "id1",
                "data_source_code": "ds1",
                "data_source_name": "DS",
                "alias": "main",
            }
        ],
    })
    assert "data_source_id" not in result["datasets"][0]
    assert result["datasets"][0]["data_source_code"] == "ds1"


def test_create_new_home_path_uses_prefix_rename_map():
    from core.application.package_builder import build_package, parse_package

    package_bytes = build_package(
        application={
            "name": "CRM",
            "code": "crm",
            "version": 1,
            "home_path": "/page-render/dashboard",
            "config": {"app": {"defaultHomePath": "/form-render/customer"}},
        },
        resources={
            "form": {
                "customer": {
                    "name": "客户",
                    "code": "customer",
                    "main_table": "t1",
                    "db_config": "default",
                    "form_config": {},
                },
            },
            "page": {
                "dashboard": {
                    "name": "首页",
                    "code": "dashboard",
                    "page_config": {},
                },
            },
        },
        options={},
        dependencies=[],
    )
    pkg = parse_package(package_bytes)
    rename_map = _build_app_code_prefix_rename_map(pkg, "ems")
    ctx = ImportContext(
        application_id="",
        mode="create_new",
        rename_map=rename_map,
    )
    assert _remap_route_path(pkg.application["home_path"], ctx) == "/page-render/ems_dashboard"
    remapped_cfg = _remap_app_config(pkg.application["config"], ctx)
    assert remapped_cfg["app"]["defaultHomePath"] == "/form-render/ems_customer"


def test_get_package_resource_payload_skips_menu_list():
    from core.application.package_builder import parse_package, build_package

    package_bytes = build_package(
        application={"name": "CRM", "code": "crm", "version": 1},
        resources={
            "form": {
                "customer": {"name": "客户", "code": "customer", "main_table": "t1", "db_config": "default", "form_config": {}},
            },
            "menu": [{"name": "Home", "path": "/"}],
        },
        options={},
        dependencies=[],
    )
    pkg = parse_package(package_bytes)
    assert _get_package_resource_payload(pkg, "form", "customer") is not None
    assert _get_package_resource_payload(pkg, "menu", "_all") is None
    assert isinstance(pkg.resources.get("menu"), list)


def test_build_and_parse_package_roundtrip():
    application = {
        "name": "CRM",
        "code": "crm",
        "version": 1,
        "app_type": "mixed",
    }
    resources = {
        "dict": {
            "status": {
                "name": "状态",
                "code": "status",
                "items": [{"label": "启用", "value": "1"}],
            }
        },
        "form": {
            "customer": {
                "name": "客户",
                "code": "customer",
                "db_config": "default",
                "main_table": "crm_customer",
                "form_config": {},
                "list_config": {},
                "sub_tables": [],
            }
        },
        "menu": [
            {"name": "CustomerMenu", "path": "/form-render/customer", "type": "online_form"},
        ],
    }
    dependencies = extract_form_dependencies(resources["form"]["customer"])
    package_bytes = build_package(
        application=application,
        resources=resources,
        options={"include_forms": True},
        dependencies=dependencies,
    )

    pkg = parse_package(package_bytes)
    assert validate_package_format(pkg) is None
    assert pkg.application["code"] == "crm"
    assert "customer" in pkg.resources["form"]
    assert "status" in pkg.resources["dict"]
    assert isinstance(pkg.resources["menu"], list)
    assert len(pkg.resource_index) >= 3

    with zipfile.ZipFile(io.BytesIO(package_bytes), "r") as zf:
        manifest = json.loads(zf.read("manifest.json"))
        assert manifest["format_version"] == "1.0"
        assert manifest["stats"]["form"] == 1


def test_parse_crm_minimal_fixture():
    import os
    fixture_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "..",
        "tests",
        "fixtures",
        "app-packages",
        "crm-minimal.zqapp",
    )
    if not os.path.isfile(fixture_path):
        pytest.skip("fixture not generated")
    with open(fixture_path, "rb") as f:
        data = f.read()
    pkg = parse_package(data)
    assert pkg.application["code"] == "crm_minimal"
    assert "customer" in pkg.resources.get("form", {})


def test_ai_workflow_rejects_legacy_ids_without_codes():
    from ai_platform.services.workflow_import_export import (
        WorkflowImportExportException,
        _definition_import_kb_codes_to_ids,
        _definition_import_subflow_codes_to_ids,
    )

    definition = {
        "nodes": [
            {"data": {"subflow_id": "old-subflow-id"}},
            {"data": {"knowledge_base_ids": ["old-kb-id"]}},
        ]
    }
    _, _, legacy_sub = _definition_import_subflow_codes_to_ids(definition, {})
    assert legacy_sub == ["old-subflow-id"]
    _, _, legacy_kb = _definition_import_kb_codes_to_ids(definition, {})
    assert legacy_kb == ["old-kb-id"]

    # 有 code 时不应再报 legacy
    ok_def = {
        "nodes": [
            {"data": {"subflow_code": "child", "subflow_id": "should-be-ignored"}},
        ]
    }
    resolved, unresolved, legacy = _definition_import_subflow_codes_to_ids(
        ok_def, {"child": "new-id"}
    )
    assert unresolved == []
    assert legacy == []
    assert resolved["nodes"][0]["data"]["subflow_id"] == "new-id"
    assert "subflow_code" not in resolved["nodes"][0]["data"]

    # 保持异常类型可用
    assert issubclass(WorkflowImportExportException, Exception)


def test_remap_menu_items_query_codes():
    from core.application.import_export import ImportContext, _remap_menu_items

    ctx = ImportContext(
        application_id="app1",
        mode="create_new",
        rename_map={
            "form:order": "app_order",
            "report:sales": "app_sales",
        },
    )
    menus = _remap_menu_items(
        [
            {
                "name": "m1",
                "path": "/form-render/order/v/v1",
                "query": {"formCode": "order", "viewId": "v1"},
            },
            {
                "name": "m2",
                "path": "/report-render/sales",
                "query": {"reportCode": "sales"},
            },
        ],
        ctx,
    )
    assert menus[0]["path"] == "/form-render/app_order/v/v1"
    assert menus[0]["query"]["formCode"] == "app_order"
    assert menus[1]["path"] == "/report-render/app_sales"
    assert menus[1]["query"]["reportCode"] == "app_sales"
