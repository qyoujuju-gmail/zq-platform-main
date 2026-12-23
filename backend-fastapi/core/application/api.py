#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
应用管理API
"""
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.config import settings
from app.base_schema import PaginatedResponse, ResponseModel
from core.application.import_export import (
    export_application,
    get_import_task_status,
    import_application,
    preview_import,
    rollback_import,
)
from core.application.import_export_schema import (
    ApplicationExportOptions,
    ApplicationImportPreview,
    ApplicationImportRequest,
    ApplicationImportResult,
    ImportTaskStatus,
)
from core.application.schema import (
    ApplicationCreate,
    ApplicationUpdate,
    ApplicationResponse,
    ApplicationListResponse,
)
from core.application.service import ApplicationService

router = APIRouter(prefix="/applications", tags=["应用管理"])


async def _handle_integrity_error(db: AsyncSession, exc: IntegrityError) -> None:
    """将数据库唯一约束冲突转为友好提示"""
    await db.rollback()
    err_msg = str(getattr(exc, "orig", exc)).lower()
    if "code" in err_msg or "ix_core_application_code" in err_msg:
        raise HTTPException(status_code=400, detail="应用编码已存在") from exc
    raise HTTPException(status_code=400, detail="数据冲突，请检查输入") from exc


@router.post("", response_model=ApplicationResponse, summary="创建应用")
async def create_application(
    data: ApplicationCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    创建新应用
    - **name**: 应用名称
    - **code**: 应用编码（唯一标识，用于URL路由，只能包含字母、数字、下划线和短横线）
    - **description**: 应用描述（可选）
    - **icon**: 应用图标（可选）
    - **app_type**: 应用类型（可选，默认mixed）
    """
    # 检查编码唯一性
    if not await ApplicationService.check_unique(db, field="code", value=data.code):
        raise HTTPException(status_code=400, detail="应用编码已存在")
    
    # 检查名称唯一性
    if not await ApplicationService.check_unique(db, field="name", value=data.name):
        raise HTTPException(status_code=400, detail="应用名称已存在")

    try:
        return await ApplicationService.create(db=db, data=data)
    except IntegrityError as exc:
        await _handle_integrity_error(db, exc)


@router.get("", response_model=PaginatedResponse[ApplicationListResponse], summary="获取应用列表")
async def get_applications(
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=settings.PAGE_SIZE, ge=1, le=settings.PAGE_MAX_SIZE, alias="pageSize", description="每页数量"),
    keyword: str = Query(default=None, description="搜索关键词"),
    app_type: str = Query(default=None, alias="appType", description="应用类型"),
    status: str = Query(default=None, description="状态"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取应用列表（分页）
    支持按关键词、类型、状态筛选
    """
    items, total = await ApplicationService.search(
        db,
        keyword=keyword,
        app_type=app_type,
        status=status,
        page=page,
        page_size=page_size
    )
    return PaginatedResponse(items=items, total=total)


@router.get("/stats", response_model=ResponseModel, summary="获取应用统计")
async def get_stats(db: AsyncSession = Depends(get_db)):
    """
    获取应用统计信息
    """
    stats = await ApplicationService.get_stats(db)
    return ResponseModel(message="获取成功", data=stats)


@router.get("/check/unique", response_model=ResponseModel, summary="检查字段唯一性")
async def check_unique(
    field: str = Query(..., description="字段名：code 或 name"),
    value: str = Query(..., description="字段值"),
    exclude_id: str = Query(default=None, alias="excludeId", description="排除的记录ID"),
    db: AsyncSession = Depends(get_db)
):
    """
    检查字段值是否唯一
    """
    allowed_fields = ["code", "name"]
    if field not in allowed_fields:
        raise HTTPException(status_code=400, detail=f"不支持检查字段: {field}")
    
    is_unique = await ApplicationService.check_unique(db, field=field, value=value, exclude_id=exclude_id)
    return ResponseModel(
        message="可用" if is_unique else "已存在",
        data={"unique": is_unique}
    )


@router.post("/import/preview", response_model=ApplicationImportPreview, summary="导入预检查")
async def preview_application_import(
    file: UploadFile = File(...),
    target_code: str | None = Form(default=None),
    target_name: str | None = Form(default=None),
    mode: str = Form(default="create_new"),
    db: AsyncSession = Depends(get_db),
):
    """上传 .zqapp 包并返回预检查结果"""
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="文件为空")
    try:
        return await preview_import(
            db,
            data,
            target_code=target_code,
            target_name=target_name,
            mode=mode,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/import", response_model=ApplicationImportResult, summary="执行应用导入")
async def execute_application_import(
    request: Request,
    data: ApplicationImportRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """执行应用导入"""
    user_id = getattr(request.state, "user_id", None)
    try:
        return await import_application(
            db, data, user_id=user_id, background_tasks=background_tasks
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/import/{task_id}/status", response_model=ImportTaskStatus, summary="查询异步导入进度")
async def get_application_import_status(task_id: str):
    """查询异步导入任务状态"""
    status = await get_import_task_status(task_id)
    if not status:
        raise HTTPException(status_code=404, detail="导入任务不存在")
    return status


@router.post("/import/{application_id}/rollback", response_model=ResponseModel, summary="回滚应用导入")
async def rollback_application_import(
    application_id: str,
    db: AsyncSession = Depends(get_db),
):
    """删除导入创建的应用及全部绑定资源"""
    success = await rollback_import(db, application_id)
    if not success:
        raise HTTPException(status_code=404, detail="应用不存在")
    return ResponseModel(message="回滚成功")


@router.get("/code/{code}", response_model=ApplicationResponse, summary="根据编码获取应用")
async def get_application_by_code(
    code: str,
    db: AsyncSession = Depends(get_db)
):
    """
    根据应用编码获取应用详情
    """
    db_obj = await ApplicationService.get_by_code(db, code=code)
    if db_obj is None:
        raise HTTPException(status_code=404, detail="应用不存在")
    return db_obj


@router.get("/{record_id}", response_model=ApplicationResponse, summary="获取应用详情")
async def get_application(
    record_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    根据ID获取应用详情
    """
    db_obj = await ApplicationService.get_by_id(db, record_id=record_id)
    if db_obj is None:
        raise HTTPException(status_code=404, detail="应用不存在")
    return db_obj


@router.put("/{record_id}", response_model=ApplicationResponse, summary="更新应用")
async def update_application(
    record_id: str,
    data: ApplicationUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    更新应用信息
    """
    # 检查编码唯一性（排除自身）
    if data.code and not await ApplicationService.check_unique(db, field="code", value=data.code, exclude_id=record_id):
        raise HTTPException(status_code=400, detail="应用编码已存在")
    
    # 检查名称唯一性（排除自身）
    if data.name and not await ApplicationService.check_unique(db, field="name", value=data.name, exclude_id=record_id):
        raise HTTPException(status_code=400, detail="应用名称已存在")

    try:
        db_obj = await ApplicationService.update(db, record_id=record_id, data=data)
    except IntegrityError as exc:
        await _handle_integrity_error(db, exc)
    if db_obj is None:
        raise HTTPException(status_code=404, detail="应用不存在")
    
    # 清除该应用相关的菜单缓存
    from core.menu.service import MenuService
    await MenuService.invalidate_app_menu_cache(db_obj.code)
    
    return db_obj


@router.post("/{record_id}/publish", response_model=ApplicationResponse, summary="发布应用")
async def publish_application(
    record_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    发布应用；已停用状态也可调用本接口重新启用（状态变为已发布）
    """
    db_obj = await ApplicationService.publish(db, record_id=record_id)
    if db_obj is None:
        raise HTTPException(status_code=404, detail="应用不存在")
    return db_obj


@router.post("/{record_id}/disable", response_model=ApplicationResponse, summary="停用应用")
async def disable_application(
    record_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    停用应用
    """
    db_obj = await ApplicationService.disable(db, record_id=record_id)
    if db_obj is None:
        raise HTTPException(status_code=404, detail="应用不存在")
    return db_obj


@router.get("/{record_id}/export", summary="导出应用包")
async def export_application_package(
    record_id: str,
    include_database_connections: bool = Query(True, alias="includeDatabaseConnections"),
    include_dicts: bool = Query(True, alias="includeDicts"),
    include_data_sources: bool = Query(True, alias="includeDataSources"),
    include_forms: bool = Query(True, alias="includeForms"),
    include_form_ddl_metadata: bool = Query(True, alias="includeFormDdlMetadata"),
    include_pages: bool = Query(True, alias="includePages"),
    include_workflows: bool = Query(True, alias="includeWorkflows"),
    include_workflow_matrices: bool = Query(True, alias="includeWorkflowMatrices"),
    include_reports: bool = Query(True, alias="includeReports"),
    include_documents: bool = Query(True, alias="includeDocuments"),
    include_prints: bool = Query(True, alias="includePrints"),
    include_screens: bool = Query(True, alias="includeScreens"),
    include_ai_workflows: bool = Query(True, alias="includeAiWorkflows"),
    include_agents: bool = Query(True, alias="includeAgents"),
    include_knowledge_bases: bool = Query(True, alias="includeKnowledgeBases"),
    include_scheduler_jobs: bool = Query(True, alias="includeSchedulerJobs"),
    include_ui_configs: bool = Query(True, alias="includeUiConfigs"),
    include_menus: bool = Query(True, alias="includeMenus"),
    db: AsyncSession = Depends(get_db),
):
    """导出应用为 .zqapp ZIP 包"""
    app = await ApplicationService.get_by_id(db, record_id)
    if not app:
        raise HTTPException(status_code=404, detail="应用不存在")

    options = ApplicationExportOptions(
        include_database_connections=include_database_connections,
        include_dicts=include_dicts,
        include_data_sources=include_data_sources,
        include_forms=include_forms,
        include_form_ddl_metadata=include_form_ddl_metadata,
        include_pages=include_pages,
        include_workflows=include_workflows,
        include_workflow_matrices=include_workflow_matrices,
        include_reports=include_reports,
        include_documents=include_documents,
        include_prints=include_prints,
        include_screens=include_screens,
        include_ai_workflows=include_ai_workflows,
        include_agents=include_agents,
        include_knowledge_bases=include_knowledge_bases,
        include_scheduler_jobs=include_scheduler_jobs,
        include_ui_configs=include_ui_configs,
        include_menus=include_menus,
    )
    try:
        package_bytes = await export_application(db, record_id, options)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    filename = f"{app.code}.zqapp"
    return StreamingResponse(
        iter([package_bytes]),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.delete("/{record_id}", response_model=ResponseModel, summary="删除应用")
async def delete_application(
    record_id: str,
    hard: bool = Query(default=True, description="是否物理删除"),
    db: AsyncSession = Depends(get_db)
):
    """
    删除应用并级联清理绑定资源（表单、流程、页面、菜单、字典等）
    - **hard=true**: 物理删除（默认）
    - **hard=false**: 逻辑删除
    """
    success = await ApplicationService.delete_with_related(
        db, record_id=record_id, hard=hard
    )
    if not success:
        raise HTTPException(status_code=404, detail="应用不存在")
    return ResponseModel(message="删除成功")
