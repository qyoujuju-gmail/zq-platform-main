"""
工作流引擎 — 数据模型
8 张表全部继承 BaseModel，使用 SmartJSON 兼容 PostgreSQL JSONB / SQLite JSON。
"""
import enum

from sqlalchemy import (
    Column, String, Text, Boolean, Integer,
    JSON, Index, DateTime, CheckConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB

from app.base_model import BaseModel

# ---------- JSON 兼容层 ----------
SmartJSON = JSON().with_variant(JSONB(), "postgresql")


# ---------- 枚举常量（应用层 Enum + DB CHECK 双重校验） ----------

class DefStatus(str, enum.Enum):
    """流程定义状态"""
    draft = "draft"
    published = "published"
    disabled = "disabled"


class InstStatus(str, enum.Enum):
    """流程实例状态"""
    running = "running"
    approved = "approved"
    rejected = "rejected"
    cancelled = "cancelled"
    returned = "returned"


class TaskStatus(str, enum.Enum):
    """任务状态"""
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    transferred = "transferred"
    delegated = "delegated"
    read = "read"
    cancelled = "cancelled"
    superseded = "superseded"  # 驳回后旧任务标记


class TaskType(str, enum.Enum):
    """任务类型"""
    approval = "approval"
    handle = "handle"
    copy = "copy"
    add_sign = "add_sign"


class MatrixMatchStrategy(str, enum.Enum):
    """矩阵匹配策略"""
    first_match = "first_match"


class MatrixNoMatchAction(str, enum.Enum):
    """矩阵无匹配处理"""
    default_approver = "default_approver"
    auto_pass = "auto_pass"
    reject = "reject"


# ======================================================================
# 1. workflow_definition — 流程定义
# ======================================================================
class WorkflowDefinition(BaseModel):
    """流程定义"""
    __tablename__ = "workflow_definition"

    name = Column(String(100), nullable=False, comment="流程名称")
    code = Column(String(100), nullable=False, unique=True, comment="流程编码")
    icon = Column(String(100), nullable=True, comment="图标")
    icon_bg_color = Column(String(200), nullable=True, comment="图标背景色")
    form_code = Column(String(100), nullable=True, comment="关联表单编码")
    status = Column(String(20), nullable=False, default=DefStatus.draft.value,
                    comment="状态: draft/published/disabled")
    category = Column(String(50), nullable=True, comment="分类")
    version = Column(Integer, nullable=False, default=1, comment="当前草稿版本号")
    published_version = Column(Integer, nullable=True, comment="已发布版本号")
    published_at = Column(DateTime, nullable=True, comment="最后发布时间")
    definition = Column(SmartJSON, nullable=True, comment="流程节点树定义（草稿）")
    published_definition = Column(SmartJSON, nullable=True, comment="已发布版本定义")
    has_unpublished_changes = Column(Boolean, default=False, comment="是否有未发布的变更")
    application_id = Column(String(21), nullable=True, index=True, comment="所属应用ID")
    is_global = Column(Boolean, default=True, comment="是否全局可见")

    __table_args__ = (
        CheckConstraint("status IN ('draft','published','disabled')", name="ck_wf_def_status"),
    )


# ======================================================================
# 2. workflow_definition_version — 版本历史
# ======================================================================
class WorkflowDefinitionVersion(BaseModel):
    """流程版本历史"""
    __tablename__ = "workflow_definition_version"

    workflow_id = Column(String(21), nullable=False, index=True, comment="关联流程定义")
    version = Column(Integer, nullable=False, comment="版本号")
    definition = Column(SmartJSON, nullable=False, comment="该版本定义快照")
    form_code = Column(String(100), nullable=True, comment="该版本关联表单")
    description = Column(Text, nullable=True, comment="版本说明")
    published_by_id = Column(String(21), nullable=True, comment="发布人")
    published_at = Column(DateTime, nullable=True, comment="发布时间")

    __table_args__ = (
        Index("ix_wf_def_version_wf_ver", "workflow_id", "version", unique=True),
    )


# ======================================================================
# 3. workflow_instance — 流程实例
# ======================================================================
class WorkflowInstance(BaseModel):
    """流程实例"""
    __tablename__ = "workflow_instance"

    instance_no = Column(String(50), nullable=False, unique=True, comment="实例编号")
    title = Column(String(200), nullable=False, comment="流程标题")
    workflow_id = Column(String(21), nullable=False, index=True, comment="关联流程定义")
    workflow_code = Column(String(100), nullable=True, comment="流程编码（冗余）")
    workflow_name = Column(String(100), nullable=True, comment="流程名称（冗余）")
    workflow_version = Column(Integer, nullable=False, comment="执行时的版本号")
    definition_snapshot = Column(SmartJSON, nullable=True, comment="执行时节点定义快照")
    form_code = Column(String(100), nullable=True, comment="关联表单编码")
    form_data_id = Column(String(500), nullable=True, comment="表单数据主键ID")
    form_data_snapshot = Column(SmartJSON, nullable=True, comment="提交时的表单数据快照")
    status = Column(String(20), nullable=False, default=InstStatus.running.value,
                    comment="状态: running/approved/rejected/cancelled/returned")
    initiator_id = Column(String(21), nullable=False, index=True, comment="发起人ID")
    initiator_name = Column(String(100), nullable=True, comment="发起人姓名（冗余）")
    current_node_id = Column(String(64), nullable=True, comment="当前节点ID")
    current_node_name = Column(String(200), nullable=True, comment="当前节点名称")
    started_at = Column(DateTime, nullable=True, comment="开始时间")
    completed_at = Column(DateTime, nullable=True, comment="完成时间")
    # 串行审批追踪（approveMode='sequential' 时使用）
    pending_sequential_approvers = Column(SmartJSON, nullable=True, comment="串行审批待处理人列表（字符串数组，按顺序排列）")
    sequential_index = Column(Integer, nullable=True, default=0, comment="串行审批当前层级索引（从 0 开始）")
    # 并行分支追踪（parallel 节点 fork 后使用）
    parallel_context = Column(SmartJSON, nullable=True, comment="并行分支运行状态：{active_branches: [node_id...], merge_node_id: str}")
    # 数据节点运行上下文（data_* 节点共享）
    node_context = Column(SmartJSON, nullable=True, comment="节点间传值上下文（data_read_single 读出的记录供后续节点使用）")
    # 审批节点权限快照（approval_handler 执行时写入，任务创建时读取并复制到 WorkflowTask）
    field_auth_snapshot = Column(SmartJSON, nullable=True, comment="当前节点字段权限快照：{fieldKey: editable/readonly/hidden}")
    operation_auth_snapshot = Column(SmartJSON, nullable=True, comment="当前节点操作按钮快照：{approve: true, reject: false, ...}")
    application_id = Column(String(21), nullable=True, index=True, comment="所属应用ID")

    __table_args__ = (
        Index("ix_wf_instance_initiator_status", "initiator_id", "status"),
        Index("ix_wf_instance_status", "status"),
        CheckConstraint(
            "status IN ('running','approved','rejected','cancelled','returned')",
            name="ck_wf_inst_status",
        ),
    )


# ======================================================================
# 4. workflow_instance_return — 驳回跳转记录
# ======================================================================
class WorkflowInstanceReturn(BaseModel):
    """驳回跳转记录（自增主键，覆盖 BaseModel 的 String 主键）"""
    __tablename__ = "workflow_instance_return"

    # ⚠️ 覆盖主键：自增 Integer（P0-2.6，同一实例可多次驳回）
    id = Column(Integer, primary_key=True, autoincrement=True, comment="自增主键")
    instance_id = Column(String(21), nullable=False, index=True, comment="关联实例")
    from_node_id = Column(String(64), nullable=False, comment="驳回来源节点")
    from_node_name = Column(String(200), nullable=True, comment="驳回来源节点名")
    to_node_id = Column(String(64), nullable=False, comment="目标节点")
    to_node_name = Column(String(200), nullable=True, comment="目标节点名")
    operator_id = Column(String(21), nullable=False, comment="驳回人")
    operator_name = Column(String(100), nullable=True, comment="驳回人姓名")
    reason = Column(Text, nullable=True, comment="驳回原因")

    __table_args__ = (
        Index("ix_wf_return_instance", "instance_id", "sys_create_datetime"),
    )


# ======================================================================
# 5. workflow_task — 任务（待办/已办）
# ======================================================================
class WorkflowTask(BaseModel):
    """任务"""
    __tablename__ = "workflow_task"

    instance_id = Column(String(21), nullable=False, index=True, comment="所属实例")
    node_id = Column(String(64), nullable=False, comment="关联节点ID")
    node_name = Column(String(200), nullable=True, comment="节点名称")
    task_type = Column(String(20), nullable=False, default=TaskType.approval.value,
                       comment="任务类型: approval/handle/copy/add_sign")
    status = Column(String(20), nullable=False, default=TaskStatus.pending.value,
                    comment="状态: pending/approved/rejected/.../superseded")
    assignee_id = Column(String(21), nullable=True, index=True, comment="处理人ID")
    assignee_name = Column(String(100), nullable=True, comment="处理人姓名")
    comment = Column(Text, nullable=True, comment="处理意见")
    form_data_snapshot = Column(SmartJSON, nullable=True, comment="处理时的表单数据")
    handled_at = Column(DateTime, nullable=True, comment="处理时间")
    deadline_at = Column(DateTime, nullable=True, comment="截止时间")
    parent_task_id = Column(String(21), nullable=True, comment="父任务ID（加签用）")
    definition_version = Column(Integer, nullable=True, comment="流程定义版本（P0-2.3）")
    preferred_next_node_ids = Column(SmartJSON, nullable=True, comment="条件分支选中的下一个节点ID列表（完成后推进用）")

    # --- 缓存配置（从节点 config 快照） ---
    need_opinion_reject = Column(Boolean, default=False, comment="拒绝时是否必填意见")
    need_opinion_pass = Column(Boolean, default=False, comment="通过时是否必填意见")
    need_sign = Column(Boolean, default=False, comment="是否需要手写签名")
    field_auth_json = Column(SmartJSON, nullable=True, comment="字段权限缓存")
    operation_auth_json = Column(SmartJSON, nullable=True, comment="操作按钮缓存")

    __table_args__ = (
        # P0-2.1: 待办查询最高频
        Index("ix_wf_task_assignee_pending", "assignee_id", "status"),
        # P0-2.1: 会签按实例+节点查
        Index("ix_wf_task_instance_node", "instance_id", "node_id", "status"),
    )


# ======================================================================
# 6. workflow_task_actor — 任务参与者（加签/转交）
# ======================================================================
class WorkflowTaskActor(BaseModel):
    """任务参与者"""
    __tablename__ = "workflow_task_actor"

    task_id = Column(String(21), nullable=False, index=True, comment="关联任务")
    actor_type = Column(String(20), nullable=False,
                        comment="类型: add_sign_before/after/parallel/transfer/delegate")
    from_user_id = Column(String(21), nullable=True, comment="原处理人（转交/委派时）")
    to_user_id = Column(String(21), nullable=False, comment="目标人")
    status = Column(String(20), nullable=False, default=TaskStatus.pending.value,
                    comment="状态: pending/approved/rejected")
    comment = Column(Text, nullable=True, comment="备注")
    handled_at = Column(DateTime, nullable=True, comment="处理时间")


# ======================================================================
# 7. workflow_log — 操作日志
# ======================================================================
class WorkflowLog(BaseModel):
    """操作日志"""
    __tablename__ = "workflow_log"

    instance_id = Column(String(21), nullable=False, index=True, comment="关联实例")
    node_id = Column(String(64), nullable=True, comment="关联节点")
    node_name = Column(String(200), nullable=True, comment="节点名称")
    action = Column(String(30), nullable=False,
                    comment="操作: submit/approve/reject/return/.../copy_read")
    operator_id = Column(String(21), nullable=True, comment="操作人")
    operator_name = Column(String(100), nullable=True, comment="操作人姓名")
    comment = Column(Text, nullable=True, comment="操作意见")
    extra_data = Column(SmartJSON, nullable=True, comment="附加数据")

    __table_args__ = (
        Index("ix_wf_log_instance_time", "instance_id", "sys_create_datetime"),
    )


# ======================================================================
# 8. workflow_matrix — 审批矩阵
# ======================================================================
class WorkflowMatrix(BaseModel):
    """审批矩阵"""
    __tablename__ = "workflow_matrix"

    name = Column(String(100), nullable=False, comment="矩阵名称")
    code = Column(String(100), nullable=False, unique=True, comment="编码")
    description = Column(Text, nullable=True, comment="描述")
    status = Column(String(20), nullable=False, default=DefStatus.draft.value,
                    comment="状态: draft/published/disabled")
    version = Column(Integer, nullable=False, default=1, comment="版本号")
    rules = Column(SmartJSON, nullable=False, default=list, comment="规则列表")
    grid_view = Column(SmartJSON, nullable=True, comment="矩阵视图配置")
    match_strategy = Column(String(20), nullable=False, default=MatrixMatchStrategy.first_match.value,
                            comment="匹配策略: first_match")
    no_match_action = Column(String(20), nullable=False, default=MatrixNoMatchAction.default_approver.value,
                             comment="无匹配处理: default_approver/auto_pass/reject")
    fallback = Column(SmartJSON, nullable=True, comment="兜底审批人配置")
    application_id = Column(String(21), nullable=True, index=True, comment="所属应用ID")

    __table_args__ = (
        CheckConstraint("status IN ('draft','published','disabled')", name="ck_wf_matrix_status"),
        CheckConstraint(
            "match_strategy IN ('first_match')",
            name="ck_wf_matrix_match",
        ),
        CheckConstraint(
            "no_match_action IN ('default_approver','auto_pass','reject')",
            name="ck_wf_matrix_nomatch",
        ),
    )
