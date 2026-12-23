#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
表单管理 API（异步版本）
表单元数据的 CRUD、发布、复制、导入导出
"""
import json
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.base_schema import PaginatedResponse, ResponseModel
from app.db_dialect import parse_json_value, format_datetime_value
from online_dev.form_manager.schema import (
    FormImportCheckIn,
    FormImportCheckOut,
    FormImportIn,
    FormValidateTablesIn,
    FormValidateTablesOut,
    FormMetaCreateIn,
    FormMetaListOut,
    FormMetaOut,
    FormMetaUpdateIn,
    FormPublishIn,
    FormPublishViewsIn,
    FormUnpublishViewsIn,
    FormSubTableOut,
    FormAIGenerateSchemaIn,
    FormAIGenerateSchemaOut,
    FormAICreateTablesIn,
    FormAICreateTablesOut,
    FormAIGenerateFormUIIn,
    FormAIGenerateFormUIOut,
    FormAIGenerateFormUIChatIn,
    FormAIGenerateFormUIChatOut,
    FormAIGenerateCustomBlockScriptIn,
    FormAIGenerateCustomBlockScriptOut,
    FormAIGenerateFormScriptIn,
    FormAIGenerateFormScriptOut,
)
from online_dev.form_manager.service import FormService, FormServiceException
from online_dev.form_manager.ai_service import FormAIService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/form", tags=["表单管理"])


# ============ 辅助函数 ============

def _format_datetime(dt) -> str:
    """格式化日期时间"""
    return format_datetime_value(dt)


async def _build_form_out(db: AsyncSession, form) -> dict:
    """构建表单详情输出"""
    from online_dev.form_data_manager.pk_resolve import (
        resolve_main_pk,
        resolve_table_pk,
        find_sub_table_config,
    )

    sub_tables = await FormService.get_sub_tables(db, form.id)
    form_config = parse_json_value(form.form_config, {}) or {}
    pk_field, pk_strategy = resolve_main_pk(form_config, form.main_table)

    sub_out = []
    for sub in sub_tables:
        sub_cfg = find_sub_table_config(form_config, sub.table_name)
        sub_pk_field, sub_pk_strategy = resolve_table_pk(sub_cfg)
        sub_out.append(
            {
                "id": str(sub.id),
                "table_name": sub.table_name,
                "table_schema": sub.table_schema or "",
                "table_database": sub.table_database or "",
                "alias": sub.alias or "",
                "foreign_key": sub.foreign_key,
                "related_field": sub.related_field or pk_field,
                "relation_type": sub.relation_type or "one-to-many",
                "sort": sub.sort or 0,
                "pk_field": sub_pk_field,
                "pk_strategy": sub_pk_strategy,
            }
        )

    views_config = parse_json_value(getattr(form, "views_config", None), {}) or {}
    # 发布弹窗展示以菜单表当前名称为准，避免与菜单管理改名不同步
    views_config = await FormService.overlay_menu_names_on_views_config(
        db, form, views_config
    )

    from core.database_manager.object_type import resolve_object_type

    main_table_object_type = await resolve_object_type(
        form.db_config,
        form.main_table,
        form.main_table_schema or None,
        form.main_table_database or None,
    )

    return {
        "id": str(form.id),
        "application_id": form.application_id,
        "name": form.name,
        "code": form.code,
        "form_type": form.form_type,
        "description": form.description or "",
        "status": form.status,
        "version": form.version,
        "db_config": form.db_config,
        "main_table": form.main_table,
        "main_table_schema": form.main_table_schema or "",
        "main_table_database": form.main_table_database or "",
        "main_table_object_type": main_table_object_type,
        "form_config": form_config,
        "list_config": parse_json_value(form.list_config, {}) or {},
        "views_config": views_config,
        "sort": form.sort or 0,
        "show_in_mobile": form.show_in_mobile or False,
        "globally_visible": form.globally_visible or False,
        "icon": form.icon or "",
        "icon_bg_color": form.icon_bg_color or "",
        "sys_create_datetime": _format_datetime(form.sys_create_datetime),
        "sys_update_datetime": _format_datetime(form.sys_update_datetime),
        "sub_tables": sub_out,
        "pk_field": pk_field,
        "pk_strategy": pk_strategy,
    }


def _build_published_views(form) -> list:
    """从 views_config/list_config 解析已发布视图（供列表页二级菜单使用）。

    每个已发布视图返回 view_id、名称（优先菜单名）、类型与运行时菜单路径，
    按菜单排序号升序，保持与实际菜单一致。
    """
    from online_dev.form_manager.views_config import (
        form_view_menu_path,
        normalize_views_config,
    )

    views_config = normalize_views_config(
        parse_json_value(getattr(form, "views_config", None), {}) or {},
        parse_json_value(getattr(form, "list_config", None), {}) or {},
    )
    publish_config = views_config.get("publish_config") or {}
    published = publish_config.get("published_views") or []
    views_by_id = {v.get("id"): v for v in (views_config.get("views") or [])}

    # 旧版单菜单发布：status=published 但无 published_views
    if not published and getattr(form, "status", None) == "published":
        default_view = None
        for view in views_config.get("views") or []:
            if view.get("type") == "list":
                default_view = view
                break
        if not default_view and views_config.get("views"):
            default_view = views_config["views"][0]
        if default_view and default_view.get("id"):
            published = [
                {
                    "view_id": default_view.get("id"),
                    "view_type": default_view.get("type") or "list",
                }
            ]

    rows = []
    for entry in published:
        view_id = entry.get("view_id")
        if not view_id:
            continue
        view = views_by_id.get(view_id) or {}
        publish_meta = view.get("publish") or {}
        view_config = view.get("config") or {}
        view_type = view.get("type") or entry.get("view_type") or "list"
        access_mode = None
        share_token = None
        if view_type == "form" and isinstance(view_config, dict):
            access_mode = view_config.get("accessMode") or "login"
            share_token = (view_config.get("shareToken") or "").strip() or None
        rows.append((
            publish_meta.get("menu_order", 0),
            {
                "view_id": view_id,
                "name": publish_meta.get("menu_name") or view.get("name") or form.name,
                "view_type": view_type,
                "menu_path": entry.get("menu_path") or form_view_menu_path(form.code, view_id),
                "access_mode": access_mode,
                "share_token": share_token,
            },
        ))
    rows.sort(key=lambda item: item[0])
    return [row[1] for row in rows]


def _build_public_share_views(form) -> list:
    """已发布表单中开启公开填写的 form 视图（与菜单发布解耦）。"""
    from online_dev.form_manager.form_public_service import get_share_link_expiry_meta
    from online_dev.form_manager.views_config import normalize_views_config

    if getattr(form, "status", None) != "published":
        return []

    views_config = normalize_views_config(
        parse_json_value(getattr(form, "views_config", None), {}) or {},
        parse_json_value(getattr(form, "list_config", None), {}) or {},
    )
    rows = []
    for view in views_config.get("views") or []:
        if view.get("type") != "form":
            continue
        config = view.get("config") or {}
        if not isinstance(config, dict):
            continue
        if (config.get("accessMode") or "login") != "public":
            continue
        share_token = (config.get("shareToken") or "").strip()
        if not share_token:
            continue
        expiry = get_share_link_expiry_meta(config)
        rows.append({
            "view_id": view.get("id"),
            "name": view.get("name") or form.name,
            "view_type": "form",
            "menu_path": "",
            "access_mode": "public",
            "share_token": share_token,
            **expiry,
        })
    return [row for row in rows if row.get("view_id")]


def _build_form_list_out(form, application_name: str = None, application_code: str = "") -> dict:
    """构建表单列表输出"""
    return {
        "id": str(form.id),
        "application_id": form.application_id,
        "application_name": application_name or "主应用",
        "application_code": application_code or "",
        "name": form.name,
        "code": form.code,
        "form_type": form.form_type,
        "description": form.description or "",
        "status": form.status,
        "version": form.version,
        "main_table": form.main_table,
        "sort": form.sort or 0,
        "show_in_mobile": form.show_in_mobile or False,
        "globally_visible": form.globally_visible or False,
        "icon": form.icon or "",
        "icon_bg_color": form.icon_bg_color or "",
        "sys_create_datetime": _format_datetime(form.sys_create_datetime),
        "sys_update_datetime": _format_datetime(form.sys_update_datetime),
        "published_views": _build_published_views(form) if form.status == "published" else [],
        "public_share_views": _build_public_share_views(form),
    }


# ============ 表单元数据 CRUD ============

@router.get("/list", response_model=PaginatedResponse[FormMetaListOut], summary="表单列表")
async def list_forms(
        application_id: str = Query(None, alias="applicationId", description="所属应用ID"),
        name: str = Query(None, description="表单名称"),
        code: str = Query(None, description="表单编码"),
        form_type: str = Query(None, alias="formType", description="表单类型"),
        status: str = Query(None, description="状态"),
        include_globally_visible: bool = Query(
            False, alias="includeGloballyVisible", description="是否包含其他应用全局可见的表单"
        ),
        page: int = Query(default=1, ge=1, description="页码"),
        page_size: int = Query(default=20, ge=1, le=100, alias="pageSize", description="每页数量"),
        db: AsyncSession = Depends(get_db),
):
    """分页查询表单列表（自动应用数据权限）"""
    result = await FormService.list_with_data_scope(
        db=db,
        page=page,
        page_size=page_size,
        application_id=application_id,
        name=name,
        code=code,
        form_type=form_type,
        status=status,
        include_globally_visible=include_globally_visible,
    )

    return PaginatedResponse(
        items=[_build_form_list_out(
            item,
            getattr(item, 'application_name', '主应用'),
            getattr(item, 'application_code', ''),
        ) for item in result["items"]],
        total=result["total"],
    )


@router.get("/form-types", summary="获取表单类型列表")
async def get_form_types():
    """获取所有表单类型"""
    return FormService.get_form_types()


@router.get("/published/simple", summary="获取已发布表单简单列表")
async def get_published_forms_simple(
        application_id: str = Query(None, alias="applicationId", description="所属应用ID"),
        all_apps: bool = Query(False, alias="allApps", description="是否返回所有应用的表单（移动端工作台使用）"),
        db: AsyncSession = Depends(get_db),
):
    """
    获取已发布表单的简单列表（用于下拉选择）
    返回格式: [{code, name, mainTable, application_id, application_name, fields: [{field, label, type}]}]
    """
    try:
        return await FormService.get_published_forms_simple(db, application_id=application_id, all_apps=all_apps)
    except FormServiceException as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{form_id}", response_model=FormMetaOut, summary="表单详情")
async def get_form(
        form_id: str,
        db: AsyncSession = Depends(get_db),
):
    """获取表单详情"""
    try:
        form = await FormService.get(db, form_id)
        return await _build_form_out(db, form)
    except FormServiceException as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/code/{code}", response_model=FormMetaOut, summary="根据编码获取表单")
async def get_form_by_code(
        code: str,
        db: AsyncSession = Depends(get_db),
):
    """根据编码获取表单详情"""
    try:
        form = await FormService.get_by_code(db, code)
        return await _build_form_out(db, form)
    except FormServiceException as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("", response_model=FormMetaOut, summary="创建表单")
async def create_form(
        request: Request,
        data: FormMetaCreateIn,
        db: AsyncSession = Depends(get_db),
):
    """创建表单"""
    user_id = request.state.user_id

    try:
        form = await FormService.create(db, data.model_dump(), user_id)
        return await _build_form_out(db, form)
    except FormServiceException as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{form_id}", response_model=FormMetaOut, summary="更新表单")
async def update_form(
        request: Request,
        form_id: str,
        data: FormMetaUpdateIn,
        db: AsyncSession = Depends(get_db),
):
    """更新表单"""
    user_id = request.state.user_id

    try:
        form = await FormService.update(db, form_id, data.model_dump(exclude_none=True), user_id)
        return await _build_form_out(db, form)
    except FormServiceException as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/batch/delete", response_model=dict, summary="批量删除表单")
async def batch_delete_forms(
        ids: List[str] = Query(..., description="表单ID列表"),
        db: AsyncSession = Depends(get_db),
):
    """批量删除表单"""
    count = await FormService.batch_delete(db, ids)
    return {"count": count}


@router.delete("/{form_id}", response_model=FormMetaOut, summary="删除表单")
async def delete_form(
        form_id: str,
        db: AsyncSession = Depends(get_db),
):
    """删除表单"""
    try:
        form = await FormService.get(db, form_id)
        form_out = await _build_form_out(db, form)
        await FormService.delete(db, form_id)
        return form_out
    except FormServiceException as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============ 发布/取消发布 ============

@router.post("/{form_id}/publish", response_model=FormMetaOut, summary="发布表单")
async def publish_form(
        form_id: str,
        data: FormPublishIn,
        db: AsyncSession = Depends(get_db),
):
    """发布表单并创建菜单"""
    try:
        form = await FormService.publish(db, form_id, data.model_dump())
        return await _build_form_out(db, form)
    except FormServiceException as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{form_id}/unpublish", response_model=FormMetaOut, summary="取消发布")
async def unpublish_form(
        form_id: str,
        db: AsyncSession = Depends(get_db),
):
    """取消发布表单并删除菜单"""
    try:
        form = await FormService.unpublish(db, form_id)
        return await _build_form_out(db, form)
    except FormServiceException as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{form_id}/publish-views", response_model=FormMetaOut, summary="按 View 发布")
async def publish_form_views(
        form_id: str,
        data: FormPublishViewsIn,
        db: AsyncSession = Depends(get_db),
):
    """发布指定 View 菜单；表单未发布时等价于首次发布"""
    try:
        form = await FormService.publish_views(db, form_id, data.model_dump())
        return await _build_form_out(db, form)
    except FormServiceException as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{form_id}/unpublish-views", response_model=FormMetaOut, summary="按 View 取消发布")
async def unpublish_form_views(
        form_id: str,
        data: FormUnpublishViewsIn,
        db: AsyncSession = Depends(get_db),
):
    """取消指定 View 的菜单发布，不影响其他已发布视图"""
    try:
        form = await FormService.unpublish_views(db, form_id, data.view_ids)
        return await _build_form_out(db, form)
    except FormServiceException as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============ 复制 ============

@router.post("/{form_id}/copy", response_model=FormMetaOut, summary="复制表单")
async def copy_form(
        request: Request,
        form_id: str,
        new_code: str = Query(..., alias="new_code", description="新表单编码"),
        new_name: str = Query(None, alias="new_name", description="新表单名称"),
        db: AsyncSession = Depends(get_db),
):
    """复制表单"""
    user_id = request.state.user_id

    try:
        form = await FormService.copy(db, form_id, new_code, new_name, user_id)
        return await _build_form_out(db, form)
    except FormServiceException as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============ 导入/导出配置 ============

@router.get("/{form_id}/export", summary="导出表单配置")
async def export_form_config(
        form_id: str,
        db: AsyncSession = Depends(get_db),
):
    """导出表单配置为 JSON"""
    try:
        config = await FormService.export_config(db, form_id)

        # 返回 JSON 文件
        content = json.dumps(config, ensure_ascii=False, indent=2)

        return StreamingResponse(
            iter([content]),
            media_type="application/json",
            headers={
                "Content-Disposition": f'attachment; filename="{config["code"]}.json"'
            }
        )
    except FormServiceException as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/batch/export", summary="批量导出表单配置")
async def batch_export_form_config(
        ids: List[str],
        db: AsyncSession = Depends(get_db),
):
    """批量导出多个表单配置为 JSON 数组"""
    try:
        configs = []
        for form_id in ids:
            config = await FormService.export_config(db, form_id)
            configs.append(config)

        content = json.dumps(configs, ensure_ascii=False, indent=2)
        return StreamingResponse(
            iter([content]),
            media_type="application/json",
            headers={
                "Content-Disposition": 'attachment; filename="forms_export.json"'
            }
        )
    except FormServiceException as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/validate-tables", response_model=FormValidateTablesOut, summary="校验表单物理表")
async def validate_form_tables(
    data: FormValidateTablesIn,
    db: AsyncSession = Depends(get_db),
):
    """校验目标连接可用且主/子表存在（保存/发布前）"""
    try:
        return await FormService.validate_form_tables(db, data.model_dump())
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/import/check", response_model=FormImportCheckOut, summary="导入预检查")
async def check_import_form_config(
        data: FormImportCheckIn,
        db: AsyncSession = Depends(get_db),
):
    """检查导入配置：编码冲突、目标表是否存在"""
    try:
        result = await FormService.check_import(db, data.model_dump())
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/import", response_model=FormMetaOut, summary="导入表单配置")
async def import_form_config(
        request: Request,
        data: FormImportIn,
        db: AsyncSession = Depends(get_db),
):
    """导入表单配置（支持自动建表）"""
    user_id = request.state.user_id

    try:
        form = await FormService.import_config(db, data.model_dump(), user_id)
        return await _build_form_out(db, form)
    except FormServiceException as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============ AI 辅助设计 ============

@router.post(
    "/ai/generate-schema/stream",
    summary="AI 生成表结构（流式）",
)
async def ai_generate_schema_stream(
    body: FormAIGenerateSchemaIn,
    db: AsyncSession = Depends(get_db),
):
    """流式返回 AI 思考过程与最终表结构结果（SSE）"""
    async def generate():
        try:
            async for event in FormAIService.generate_schema_stream(
                db,
                user_description=body.user_description,
                db_connection=body.db_connection,
                database=body.database,
                schema_name=body.schema_name,
                model_id=body.model_id,
                form_type=body.form_type,
                conversation_history=body.conversation_history,
                current_schema=body.current_schema,
                attachments=[
                    {'file_id': item.file_id, 'type': item.type}
                    for item in (body.attachments or [])
                ],
                enable_thinking=body.enable_thinking,
            ):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except ValueError as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.error("AI 流式生成表结构失败: %s", str(e))
            yield f"data: {json.dumps({'type': 'error', 'message': f'生成失败: {str(e)}'}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@router.post("/ai/generate-schema", response_model=FormAIGenerateSchemaOut, summary="AI 生成表结构")
async def ai_generate_schema(
    body: FormAIGenerateSchemaIn,
    db: AsyncSession = Depends(get_db),
):
    """根据自然语言业务描述生成数据库表结构设计"""
    try:
        result = await FormAIService.generate_schema(
            db,
            user_description=body.user_description,
            db_connection=body.db_connection,
            database=body.database,
            schema_name=body.schema_name,
            model_id=body.model_id,
            form_type=body.form_type,
            conversation_history=body.conversation_history,
            current_schema=body.current_schema,
            attachments=[
                {'file_id': item.file_id, 'type': item.type}
                for item in (body.attachments or [])
            ],
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("AI 生成表结构失败: %s", str(e))
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


@router.post("/ai/create-tables", response_model=FormAICreateTablesOut, summary="AI 建表")
async def ai_create_tables(
    body: FormAICreateTablesIn,
    db: AsyncSession = Depends(get_db),
):
    """根据表配置执行 DDL 创建物理表"""
    try:
        result = await FormAIService.create_tables(
            db,
            table_configs=body.table_configs,
            db_connection=body.db_connection,
            database=body.database,
            schema_name=body.schema_name,
            if_exists=body.if_exists,
            create_schema_if_not_exists=body.create_schema_if_not_exists,
        )
        if result.get('errors') and not result.get('all_tables_ready'):
            raise HTTPException(
                status_code=400,
                detail='; '.join(result['errors']) or '建表失败',
            )
        return result
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("AI 建表失败: %s", str(e))
        raise HTTPException(status_code=500, detail=f"建表失败: {str(e)}")


@router.post("/ai/generate-form-ui", response_model=FormAIGenerateFormUIOut, summary="AI 生成表单 UI")
async def ai_generate_form_ui(
    body: FormAIGenerateFormUIIn,
    db: AsyncSession = Depends(get_db),
):
    """根据表配置规则生成表单 UI 布局"""
    try:
        result = await FormAIService.generate_form_ui(
            db,
            table_configs=body.table_configs,
            form_name=body.form_name,
            form_code=body.form_code,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("AI 生成表单 UI 失败: %s", str(e))
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


@router.post(
    "/ai/generate-form-ui-chat/stream",
    summary="AI 对话生成/修改表单 UI（流式）",
)
async def ai_generate_form_ui_chat_stream(
    body: FormAIGenerateFormUIChatIn,
    db: AsyncSession = Depends(get_db),
):
    """流式返回 AI 思考过程与最终表单 UI 结果（SSE）"""
    import json

    async def generate():
        try:
            async for event in FormAIService.generate_form_ui_chat_stream(
                db,
                user_description=body.user_description,
                model_id=body.model_id,
                table_configs=body.table_configs,
                form_name=body.form_name,
                form_code=body.form_code,
                conversation_history=body.conversation_history,
                current_form_ui=body.current_form_ui,
                initial=body.initial,
                enable_thinking=body.enable_thinking,
            ):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except ValueError as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.error("AI 流式生成表单 UI 失败: %s", str(e))
            yield f"data: {json.dumps({'type': 'error', 'message': f'生成失败: {str(e)}'}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@router.post(
    "/ai/generate-form-ui-chat",
    response_model=FormAIGenerateFormUIChatOut,
    summary="AI 对话生成/修改表单 UI",
)
async def ai_generate_form_ui_chat(
    body: FormAIGenerateFormUIChatIn,
    db: AsyncSession = Depends(get_db),
):
    """通过对话生成或修改表单 UI，支持初始化规则生成与多轮 LLM 修改"""
    try:
        result = await FormAIService.generate_form_ui_chat(
            db,
            user_description=body.user_description,
            model_id=body.model_id,
            table_configs=body.table_configs,
            form_name=body.form_name,
            form_code=body.form_code,
            conversation_history=body.conversation_history,
            current_form_ui=body.current_form_ui,
            initial=body.initial,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("AI 对话生成表单 UI 失败: %s", str(e))
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


@router.post(
    "/ai/generate-form-script/stream",
    summary="AI 对话生成/修改表单脚本（流式，统一接口）",
)
async def ai_generate_form_script_stream(
    body: FormAIGenerateFormScriptIn,
    db: AsyncSession = Depends(get_db),
):
    """流式返回 AI 思考过程与脚本内容（SSE）"""
    import json

    async def generate():
        try:
            async for event in FormAIService.generate_form_script_stream(
                db,
                script_scenario=body.script_scenario,
                user_description=body.user_description,
                model_id=body.model_id,
                conversation_history=body.conversation_history,
                current_script=body.current_script,
                form_fields=body.form_fields,
                table_configs=body.table_configs,
                context=body.context.model_dump(),
                enable_thinking=body.enable_thinking,
            ):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except ValueError as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.error("AI 流式生成表单脚本失败: %s", str(e))
            yield f"data: {json.dumps({'type': 'error', 'message': f'生成失败: {str(e)}'}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@router.post(
    "/ai/generate-form-script",
    response_model=FormAIGenerateFormScriptOut,
    summary="AI 对话生成/修改表单脚本（同步）",
)
async def ai_generate_form_script(
    body: FormAIGenerateFormScriptIn,
    db: AsyncSession = Depends(get_db),
):
    """通过对话生成或修改表单脚本"""
    try:
        result = await FormAIService.generate_form_script(
            db,
            script_scenario=body.script_scenario,
            user_description=body.user_description,
            model_id=body.model_id,
            conversation_history=body.conversation_history,
            current_script=body.current_script,
            form_fields=body.form_fields,
            table_configs=body.table_configs,
            context=body.context.model_dump(),
            enable_thinking=body.enable_thinking,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("AI 对话生成表单脚本失败: %s", str(e))
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


@router.post(
    "/ai/generate-custom-block-script/stream",
    summary="AI 对话生成/修改自定义区块脚本（流式，兼容别名）",
)
async def ai_generate_custom_block_script_stream(
    body: FormAIGenerateCustomBlockScriptIn,
    db: AsyncSession = Depends(get_db),
):
    """流式返回 AI 思考过程与自定义区块脚本文档（SSE）"""
    import json

    async def generate():
        try:
            async for event in FormAIService.generate_form_script_stream(
                db,
                script_scenario='custom_block',
                user_description=body.user_description,
                model_id=body.model_id,
                conversation_history=body.conversation_history,
                current_script=body.current_script,
                form_fields=body.form_fields,
                table_configs=body.table_configs,
                context={
                    'form_name': body.form_name,
                    'form_code': body.form_code,
                    'block_label': body.block_label,
                },
                enable_thinking=body.enable_thinking,
            ):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except ValueError as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.error("AI 流式生成自定义区块脚本失败: %s", str(e))
            yield f"data: {json.dumps({'type': 'error', 'message': f'生成失败: {str(e)}'}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@router.post(
    "/ai/generate-custom-block-script",
    response_model=FormAIGenerateCustomBlockScriptOut,
    summary="AI 对话生成/修改自定义区块脚本（兼容别名）",
)
async def ai_generate_custom_block_script(
    body: FormAIGenerateCustomBlockScriptIn,
    db: AsyncSession = Depends(get_db),
):
    """通过对话生成或修改自定义区块在线脚本文档"""
    try:
        result = await FormAIService.generate_form_script(
            db,
            script_scenario='custom_block',
            user_description=body.user_description,
            model_id=body.model_id,
            conversation_history=body.conversation_history,
            current_script=body.current_script,
            form_fields=body.form_fields,
            table_configs=body.table_configs,
            context={
                'form_name': body.form_name,
                'form_code': body.form_code,
                'block_label': body.block_label,
            },
            enable_thinking=body.enable_thinking,
        )
        return {
            'intent': result.get('intent', 'code'),
            'thought': result.get('thought', ''),
            'reasoning': result.get('reasoning', ''),
            'script_document': result.get('script_document', ''),
            'edit_mode': result.get('edit_mode'),
            'replacements': result.get('replacements') or [],
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("AI 对话生成自定义区块脚本失败: %s", str(e))
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")
