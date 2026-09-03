"""
工作流引擎 — API 路由
定义类路由（Agent C 创建）+ 矩阵路由（Agent H 追加）+ 实例/任务路由（Agent D 追加）。
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.base_schema import PaginatedResponse, ResponseModel
from utils.context import get_current_user_id_from_context
from online_dev.workflow.schema import (
    WorkflowDefinitionCreate, WorkflowDefinitionUpdate,
    WorkflowDefinitionResponse,
    WorkflowPublishRequest,
    WorkflowValidateRequest, WorkflowValidateResponse,
    PaginatedWorkflowList,
    WorkflowMatrixCreate, WorkflowMatrixUpdate, WorkflowMatrixResponse,
    WorkflowInstanceStart, WorkflowInstanceResponse,
    WorkflowTaskApprove, WorkflowTaskResponse, WorkflowTaskDetailResponse,
)
from online_dev.workflow.definition_service import DefinitionService
from online_dev.workflow.matrix_service import MatrixService
from online_dev.workflow.instance_service import InstanceService

router = APIRouter(tags=["工作流"])


# ==================== 定义 CRUD ====================

@router.get("/definitions", response_model=PaginatedWorkflowList, summary="流程定义列表")
async def list_definitions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    items, total = await DefinitionService.list_definitions(db, page, page_size, status, keyword)
    return PaginatedWorkflowList(items=items, total=total)


@router.post("/definitions", response_model=WorkflowDefinitionResponse, summary="创建流程定义")
async def create_definition(
    data: WorkflowDefinitionCreate,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id_from_context),
):
    existing = await DefinitionService.get_by_code(db, data.code)
    if existing:
        raise HTTPException(status_code=400, detail="流程编码已存在")
    return await DefinitionService.create(db, data, user_id)


@router.get("/definitions/{wf_id}", response_model=WorkflowDefinitionResponse, summary="流程定义详情")
async def get_definition(wf_id: str, db: AsyncSession = Depends(get_db)):
    wf = await DefinitionService.get_by_id(db, wf_id)
    if not wf:
        raise HTTPException(status_code=404, detail="流程定义不存在")
    return wf


@router.put("/definitions/{wf_id}", response_model=WorkflowDefinitionResponse, summary="更新流程定义")
async def update_definition(
    wf_id: str,
    data: WorkflowDefinitionUpdate,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id_from_context),
):
    try:
        wf = await DefinitionService.update(db, wf_id, data, user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not wf:
        raise HTTPException(status_code=404, detail="流程定义不存在")
    return wf


@router.delete("/definitions/{wf_id}", response_model=ResponseModel, summary="删除流程定义")
async def delete_definition(wf_id: str, db: AsyncSession = Depends(get_db)):
    ok = await DefinitionService.delete(db, wf_id)
    if not ok:
        raise HTTPException(status_code=404, detail="流程定义不存在")
    return ResponseModel(message="删除成功")


# ==================== 发布 / 停用 ====================

@router.post("/definitions/{wf_id}/publish", response_model=WorkflowDefinitionResponse, summary="发布流程")
async def publish_definition(
    wf_id: str,
    data: WorkflowPublishRequest = WorkflowPublishRequest(),
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id_from_context),
):
    try:
        return await DefinitionService.publish(db, wf_id, data.description or "", user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/definitions/{wf_id}/disable", response_model=WorkflowDefinitionResponse, summary="停用流程")
async def disable_definition(wf_id: str, db: AsyncSession = Depends(get_db)):
    try:
        return await DefinitionService.disable(db, wf_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== 版本 ====================

@router.get("/definitions/{wf_id}/versions", summary="版本历史")
async def list_versions(wf_id: str, db: AsyncSession = Depends(get_db)):
    return await DefinitionService.get_versions(db, wf_id)


@router.post("/definitions/{wf_id}/rollback/{version}", response_model=WorkflowDefinitionResponse, summary="回滚版本")
async def rollback_version(
    wf_id: str, version: int,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id_from_context),
):
    try:
        return await DefinitionService.rollback_version(db, wf_id, version)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== 校验 ====================

@router.post("/validate", response_model=WorkflowValidateResponse, summary="校验流程定义")
async def validate_definition(data: WorkflowValidateRequest):
    return await DefinitionService.validate(data.definition)


# --- 实例/任务路由由 Agent D 追加 ---


# ==================== 流程实例 ====================

@router.post("/instance/start", response_model=WorkflowInstanceResponse, summary="发起流程")
async def start_instance(
    data: WorkflowInstanceStart,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id_from_context),
):
    wf = await DefinitionService.get_by_code(db, data.workflow_code)
    if not wf:
        raise HTTPException(status_code=404, detail="流程不存在")
    if wf.status != "published":
        raise HTTPException(status_code=400, detail="流程未发布")
    try:
        return await InstanceService.start(db, data, wf, user_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/instance/{instance_id}/progress", summary="进度树")
async def get_progress(
    instance_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id_from_context),
):
    try:
        return await InstanceService.get_progress(db, instance_id, user_id)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ==================== 任务 ====================

@router.get("/task/pending", summary="我的待办")
async def get_pending_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id_from_context),
):
    items, total = await InstanceService.get_pending_tasks(db, user_id, page, page_size)
    return PaginatedWorkflowList(items=items, total=total)


@router.get("/task/handled", summary="我的已办")
async def get_handled_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id_from_context),
):
    items, total = await InstanceService.get_handled_tasks(db, user_id, page, page_size)
    return PaginatedWorkflowList(items=items, total=total)


# ⚠ 路由顺序：/task/{task_id} 必须放在 /task/pending、/task/handled 之后
@router.get("/task/{task_id}", response_model=WorkflowTaskDetailResponse, summary="任务详情")
async def get_task_detail(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id_from_context),
):
    try:
        return await InstanceService.get_task_detail(db, task_id, user_id)
    except ValueError as e:
        detail = str(e)
        if "任务不存在" in detail:
            raise HTTPException(status_code=404, detail=detail)
        raise HTTPException(status_code=403, detail=detail)


@router.post("/task/{task_id}/approve", response_model=WorkflowTaskResponse, summary="审批操作")
async def approve_task(
    task_id: str,
    data: WorkflowTaskApprove,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id_from_context),
):
    try:
        return await InstanceService.approve(db, task_id, data, user_id)
    except ValueError as e:
        detail = str(e)
        if "任务不存在" in detail:
            raise HTTPException(status_code=404, detail=detail)
        if "无权操作此任务" in detail:
            raise HTTPException(status_code=403, detail=detail)
        raise HTTPException(status_code=400, detail=detail)


# ==================== 审批矩阵 CRUD ====================

@router.get("/matrix/list", summary="矩阵列表")
async def list_matrices(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    items, total = await MatrixService.list_matrices(db, page, page_size, keyword)
    return PaginatedWorkflowList(items=items, total=total)


@router.get("/matrix/published", summary="已发布矩阵列表")
async def list_published_matrices(
    application_id: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    return await MatrixService.list_published(db, application_id)


@router.get("/matrix/{matrix_id}", response_model=WorkflowMatrixResponse, summary="矩阵详情")
async def get_matrix(matrix_id: str, db: AsyncSession = Depends(get_db)):
    matrix = await MatrixService.get_by_id(db, matrix_id)
    if not matrix:
        raise HTTPException(status_code=404, detail="矩阵不存在")
    return matrix


@router.post("/matrix", response_model=WorkflowMatrixResponse, summary="创建矩阵")
async def create_matrix(
    data: WorkflowMatrixCreate,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id_from_context),
):
    try:
        return await MatrixService.create(db, data, user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/matrix/{matrix_id}", response_model=WorkflowMatrixResponse, summary="更新矩阵")
async def update_matrix(
    matrix_id: str,
    data: WorkflowMatrixUpdate,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id_from_context),
):
    try:
        matrix = await MatrixService.update(db, matrix_id, data, user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not matrix:
        raise HTTPException(status_code=404, detail="矩阵不存在")
    return matrix


@router.delete("/matrix/{matrix_id}", response_model=ResponseModel, summary="删除矩阵")
async def delete_matrix(matrix_id: str, db: AsyncSession = Depends(get_db)):
    ok = await MatrixService.delete(db, matrix_id)
    if not ok:
        raise HTTPException(status_code=404, detail="矩阵不存在")
    return ResponseModel(message="删除成功")


@router.post("/matrix/{matrix_id}/publish", response_model=WorkflowMatrixResponse, summary="发布矩阵")
async def publish_matrix(matrix_id: str, db: AsyncSession = Depends(get_db)):
    try:
        return await MatrixService.publish(db, matrix_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/matrix/{matrix_id}/disable", response_model=WorkflowMatrixResponse, summary="停用矩阵")
async def disable_matrix(matrix_id: str, db: AsyncSession = Depends(get_db)):
    try:
        return await MatrixService.disable(db, matrix_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- 矩阵路由由 Agent H 追加 ---
