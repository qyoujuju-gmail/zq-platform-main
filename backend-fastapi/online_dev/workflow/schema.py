"""
工作流引擎 — Pydantic Schema
请求/响应模型，对齐 workflow.ts 前端契约。
"""
from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, ConfigDict, Field

from app.base_schema import PaginatedResponse, CSTDatetime


# ---------- 公共响应基类（所有 Response 继承） ----------
# 对齐 BaseModel 的固定字段，建立项目级 Schema 约定

class WorkflowBaseResponse(BaseModel):
    """所有工作流 Response 类的基类，暴露 BaseModel 公共字段"""
    model_config = ConfigDict(from_attributes=True)

    id: str
    sort: int = 0
    is_deleted: bool = False
    sys_create_datetime: Optional[CSTDatetime] = None
    sys_update_datetime: Optional[CSTDatetime] = None
    sys_creator_id: Optional[str] = None
    sys_modifier_id: Optional[str] = None
    sys_dept_id: Optional[str] = None


# ---------- 流程定义 ----------

class WorkflowDefinitionCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="流程名称")
    code: str = Field(..., min_length=1, max_length=100, description="流程编码")
    form_code: Optional[str] = Field(None, max_length=100)
    icon: Optional[str] = None
    icon_bg_color: Optional[str] = None
    category: Optional[str] = None
    application_id: Optional[str] = None


class WorkflowDefinitionUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    form_code: Optional[str] = None
    icon: Optional[str] = None
    icon_bg_color: Optional[str] = None
    category: Optional[str] = None
    definition: Optional[Dict[str, Any]] = None


class WorkflowDefinitionResponse(WorkflowBaseResponse):
    name: str
    code: str
    form_code: Optional[str] = None
    status: str
    version: int
    published_version: Optional[int] = None
    definition: Optional[Dict[str, Any]] = None
    published_definition: Optional[Dict[str, Any]] = None
    has_unpublished_changes: bool = False


# ---------- 流程实例 ----------

class WorkflowInstanceStart(BaseModel):
    workflow_code: str = Field(..., description="流程编码")
    title: str = Field(..., min_length=1, max_length=200, description="流程标题")
    form_data: Optional[Dict[str, Any]] = Field(None, description="表单数据")
    form_data_id: Optional[str] = None


class WorkflowInstanceResponse(WorkflowBaseResponse):
    instance_no: str
    title: str
    workflow_id: str
    workflow_code: Optional[str] = None
    workflow_name: Optional[str] = None
    workflow_version: int
    status: str
    initiator_id: str
    initiator_name: Optional[str] = None
    current_node_id: Optional[str] = None
    current_node_name: Optional[str] = None
    started_at: Optional[CSTDatetime] = None
    completed_at: Optional[CSTDatetime] = None
    # 最后更新时间使用基类 sys_update_datetime（P0-2.2），不再单独暴露 updated_at


# ---------- 任务 ----------

class WorkflowTaskApprove(BaseModel):
    action: str = Field(..., description="approve / reject / return")
    comment: Optional[str] = None
    form_data: Optional[Dict[str, Any]] = None
    return_to: Optional[str] = Field(None, description="驳回目标: initiator / node_id")
    signature: Optional[str] = None
    idempotency_key: Optional[str] = Field(None, description="幂等键(UUID)，防重复提交")
    updated_at: Optional[datetime] = Field(None, description="任务详情返回的 sys_update_datetime，乐观锁校验")


class WorkflowTaskResponse(WorkflowBaseResponse):
    instance_id: str
    node_id: str
    node_name: Optional[str] = None
    task_type: str
    status: str
    assignee_id: Optional[str] = None
    assignee_name: Optional[str] = None
    comment: Optional[str] = None
    handled_at: Optional[CSTDatetime] = None
    deadline_at: Optional[CSTDatetime] = None


class WorkflowTaskDetailResponse(WorkflowTaskResponse):
    form_data_snapshot: Optional[Dict[str, Any]] = None
    field_auth_json: Optional[Dict[str, Any]] = None
    operation_auth_json: Optional[Dict[str, Any]] = None
    need_opinion_reject: bool = False
    need_opinion_pass: bool = False
    need_sign: bool = False
    definition_version: Optional[int] = None


# ---------- 审批矩阵 ----------

class WorkflowMatrixCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    code: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    rules: List[Dict[str, Any]] = Field(default_factory=list, description="规则列表")
    match_strategy: str = "first_match"
    no_match_action: str = "default_approver"
    fallback: Optional[Dict[str, Any]] = None
    application_id: Optional[str] = None


class WorkflowMatrixUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    rules: Optional[List[Dict[str, Any]]] = None
    match_strategy: Optional[str] = None
    no_match_action: Optional[str] = None
    fallback: Optional[Dict[str, Any]] = None


class WorkflowMatrixResponse(WorkflowBaseResponse):
    name: str
    code: str
    description: Optional[str] = None
    status: str
    version: int
    rules: List[Dict[str, Any]]
    match_strategy: str
    no_match_action: str
    fallback: Optional[Dict[str, Any]] = None


# ---------- 通用 ----------

class WorkflowValidateRequest(BaseModel):
    definition: Dict[str, Any] = Field(..., description="流程节点树定义")


class WorkflowPublishRequest(BaseModel):
    description: Optional[str] = Field(None, description="版本说明")


class WorkflowValidateResponse(BaseModel):
    valid: bool
    errors: List[str] = []


class PaginatedWorkflowList(PaginatedResponse):
    pass
