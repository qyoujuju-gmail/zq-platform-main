"""create workflow tables

Revision ID: wf001
Revises: a2c8e4f1b0d3
Create Date: 2026-08-31 22:30:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = "wf001"
down_revision = "a2c8e4f1b0d3"
branch_labels = None
depends_on = None

# JSONB 类型辅助
jsonb_col = sa.Text().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    # ==================================================================
    # 1. workflow_definition — 流程定义
    # ==================================================================
    op.create_table(
        "workflow_definition",
        sa.Column("id", sa.String(21), nullable=False),
        sa.Column("sort", sa.Integer(), server_default="0", nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default="false", nullable=True),
        sa.Column("sys_create_datetime", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("sys_update_datetime", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("sys_creator_id", sa.String(21), nullable=True),
        sa.Column("sys_modifier_id", sa.String(21), nullable=True),
        sa.Column("sys_dept_id", sa.String(21), nullable=True),
        sa.Column("name", sa.String(100), nullable=False, comment="流程名称"),
        sa.Column("code", sa.String(100), nullable=False, unique=True, comment="流程编码"),
        sa.Column("icon", sa.String(100), nullable=True, comment="图标"),
        sa.Column("icon_bg_color", sa.String(200), nullable=True, comment="图标背景色"),
        sa.Column("form_code", sa.String(100), nullable=True, comment="关联表单编码"),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft", comment="状态: draft/published/disabled"),
        sa.Column("category", sa.String(50), nullable=True, comment="分类"),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1", comment="当前草稿版本号"),
        sa.Column("published_version", sa.Integer(), nullable=True, comment="已发布版本号"),
        sa.Column("published_at", sa.DateTime(), nullable=True, comment="最后发布时间"),
        sa.Column("definition", jsonb_col, nullable=True, comment="流程节点树定义（草稿）"),
        sa.Column("published_definition", jsonb_col, nullable=True, comment="已发布版本定义"),
        sa.Column("has_unpublished_changes", sa.Boolean(), server_default="false", nullable=True, comment="是否有未发布的变更"),
        sa.Column("application_id", sa.String(21), nullable=True, comment="所属应用ID"),
        sa.Column("is_global", sa.Boolean(), server_default="true", nullable=True, comment="是否全局可见"),
        sa.CheckConstraint("status IN ('draft','published','disabled')", name="ck_wf_def_status"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_wf_def_app", "workflow_definition", ["application_id"], unique=False)

    # ==================================================================
    # 2. workflow_definition_version — 版本历史
    # ==================================================================
    op.create_table(
        "workflow_definition_version",
        sa.Column("id", sa.String(21), nullable=False),
        sa.Column("sort", sa.Integer(), server_default="0", nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default="false", nullable=True),
        sa.Column("sys_create_datetime", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("sys_update_datetime", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("sys_creator_id", sa.String(21), nullable=True),
        sa.Column("sys_modifier_id", sa.String(21), nullable=True),
        sa.Column("sys_dept_id", sa.String(21), nullable=True),
        sa.Column("workflow_id", sa.String(21), nullable=False, comment="关联流程定义"),
        sa.Column("version", sa.Integer(), nullable=False, comment="版本号"),
        sa.Column("definition", jsonb_col, nullable=False, comment="该版本定义快照"),
        sa.Column("form_code", sa.String(100), nullable=True, comment="该版本关联表单"),
        sa.Column("description", sa.Text(), nullable=True, comment="版本说明"),
        sa.Column("published_by_id", sa.String(21), nullable=True, comment="发布人"),
        sa.Column("published_at", sa.DateTime(), nullable=True, comment="发布时间"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_wf_def_version_wf", "workflow_definition_version", ["workflow_id"], unique=False)
    op.create_index("ix_wf_def_version_wf_ver", "workflow_definition_version", ["workflow_id", "version"], unique=True)

    # ==================================================================
    # 3. workflow_instance — 流程实例
    # ==================================================================
    op.create_table(
        "workflow_instance",
        sa.Column("id", sa.String(21), nullable=False),
        sa.Column("sort", sa.Integer(), server_default="0", nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default="false", nullable=True),
        sa.Column("sys_create_datetime", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("sys_update_datetime", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("sys_creator_id", sa.String(21), nullable=True),
        sa.Column("sys_modifier_id", sa.String(21), nullable=True),
        sa.Column("sys_dept_id", sa.String(21), nullable=True),
        sa.Column("instance_no", sa.String(50), nullable=False, unique=True, comment="实例编号"),
        sa.Column("title", sa.String(200), nullable=False, comment="流程标题"),
        sa.Column("workflow_id", sa.String(21), nullable=False, comment="关联流程定义"),
        sa.Column("workflow_code", sa.String(100), nullable=True, comment="流程编码（冗余）"),
        sa.Column("workflow_name", sa.String(100), nullable=True, comment="流程名称（冗余）"),
        sa.Column("workflow_version", sa.Integer(), nullable=False, comment="执行时的版本号"),
        sa.Column("definition_snapshot", jsonb_col, nullable=True, comment="执行时节点定义快照"),
        sa.Column("form_code", sa.String(100), nullable=True, comment="关联表单编码"),
        sa.Column("form_data_id", sa.String(500), nullable=True, comment="表单数据主键ID"),
        sa.Column("form_data_snapshot", jsonb_col, nullable=True, comment="提交时的表单数据快照"),
        sa.Column("status", sa.String(20), nullable=False, server_default="running", comment="状态: running/approved/rejected/cancelled/returned"),
        sa.Column("initiator_id", sa.String(21), nullable=False, comment="发起人ID"),
        sa.Column("initiator_name", sa.String(100), nullable=True, comment="发起人姓名（冗余）"),
        sa.Column("current_node_id", sa.String(64), nullable=True, comment="当前节点ID"),
        sa.Column("current_node_name", sa.String(200), nullable=True, comment="当前节点名称"),
        sa.Column("started_at", sa.DateTime(), nullable=True, comment="开始时间"),
        sa.Column("completed_at", sa.DateTime(), nullable=True, comment="完成时间"),
        # 最后更新时间由 sys_update_datetime(onupdate) 自动维护（P0-2.2）
        # 串行审批追踪（approveMode='sequential' 时使用）
        sa.Column("pending_sequential_approvers", jsonb_col, nullable=True, comment="串行审批待处理人列表"),
        sa.Column("sequential_index", sa.Integer(), server_default="0", nullable=True, comment="串行审批当前层级索引"),
        # 并行分支追踪（parallel 节点 fork 后使用）
        sa.Column("parallel_context", jsonb_col, nullable=True, comment="并行分支运行状态：{active_branches, merge_node_id}"),
        # 节点间传值上下文（data_read_single 等数据节点共享）
        sa.Column("node_context", jsonb_col, nullable=True, comment="节点间传值上下文"),
        # 审批节点权限快照（handler 写入，任务创建时读取）
        sa.Column("field_auth_snapshot", jsonb_col, nullable=True, comment="当前节点字段权限快照"),
        sa.Column("operation_auth_snapshot", jsonb_col, nullable=True, comment="当前节点操作按钮快照"),
        sa.Column("application_id", sa.String(21), nullable=True, comment="所属应用ID"),
        sa.CheckConstraint(
            "status IN ('running','approved','rejected','cancelled','returned')",
            name="ck_wf_inst_status",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_wf_instance_wf", "workflow_instance", ["workflow_id"], unique=False)
    op.create_index("ix_wf_instance_initiator", "workflow_instance", ["initiator_id"], unique=False)
    op.create_index("ix_wf_instance_initiator_status", "workflow_instance", ["initiator_id", "status"], unique=False)
    op.create_index("ix_wf_instance_status", "workflow_instance", ["status"], unique=False)
    op.create_index("ix_wf_instance_app", "workflow_instance", ["application_id"], unique=False)

    # ==================================================================
    # 4. workflow_instance_return — 驳回跳转记录
    # ==================================================================
    op.create_table(
        "workflow_instance_return",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False, comment="自增主键"),
        sa.Column("instance_id", sa.String(21), nullable=False, comment="关联实例"),
        sa.Column("from_node_id", sa.String(64), nullable=False, comment="驳回来源节点"),
        sa.Column("from_node_name", sa.String(200), nullable=True, comment="驳回来源节点名"),
        sa.Column("to_node_id", sa.String(64), nullable=False, comment="目标节点"),
        sa.Column("to_node_name", sa.String(200), nullable=True, comment="目标节点名"),
        sa.Column("operator_id", sa.String(21), nullable=False, comment="驳回人"),
        sa.Column("operator_name", sa.String(100), nullable=True, comment="驳回人姓名"),
        sa.Column("reason", sa.Text(), nullable=True, comment="驳回原因"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_wf_return_instance", "workflow_instance_return", ["instance_id"], unique=False)
    op.create_index("ix_wf_return_instance_time", "workflow_instance_return", ["instance_id", "sys_create_datetime"], unique=False)

    # ==================================================================
    # 5. workflow_task — 任务（待办/已办）
    # ==================================================================
    op.create_table(
        "workflow_task",
        sa.Column("id", sa.String(21), nullable=False),
        sa.Column("sort", sa.Integer(), server_default="0", nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default="false", nullable=True),
        sa.Column("sys_create_datetime", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("sys_update_datetime", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("sys_creator_id", sa.String(21), nullable=True),
        sa.Column("sys_modifier_id", sa.String(21), nullable=True),
        sa.Column("sys_dept_id", sa.String(21), nullable=True),
        sa.Column("instance_id", sa.String(21), nullable=False, comment="所属实例"),
        sa.Column("node_id", sa.String(64), nullable=False, comment="关联节点ID"),
        sa.Column("node_name", sa.String(200), nullable=True, comment="节点名称"),
        sa.Column("task_type", sa.String(20), nullable=False, server_default="approval", comment="任务类型: approval/handle/copy/add_sign"),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending", comment="状态: pending/approved/rejected/.../superseded"),
        sa.Column("assignee_id", sa.String(21), nullable=True, comment="处理人ID"),
        sa.Column("assignee_name", sa.String(100), nullable=True, comment="处理人姓名"),
        sa.Column("comment", sa.Text(), nullable=True, comment="处理意见"),
        sa.Column("form_data_snapshot", jsonb_col, nullable=True, comment="处理时的表单数据"),
        sa.Column("handled_at", sa.DateTime(), nullable=True, comment="处理时间"),
        sa.Column("deadline_at", sa.DateTime(), nullable=True, comment="截止时间"),
        sa.Column("parent_task_id", sa.String(21), nullable=True, comment="父任务ID（加签用）"),
        sa.Column("definition_version", sa.Integer(), nullable=True, comment="流程定义版本（P0-2.3）"),
        sa.Column("preferred_next_node_ids", jsonb_col, nullable=True, comment="条件分支选中的下一个节点ID列表（完成后推进用）"),
        sa.Column("need_opinion_reject", sa.Boolean(), server_default="false", nullable=True, comment="拒绝时是否必填意见"),
        sa.Column("need_opinion_pass", sa.Boolean(), server_default="false", nullable=True, comment="通过时是否必填意见"),
        sa.Column("need_sign", sa.Boolean(), server_default="false", nullable=True, comment="是否需要手写签名"),
        sa.Column("field_auth_json", jsonb_col, nullable=True, comment="字段权限缓存"),
        sa.Column("operation_auth_json", jsonb_col, nullable=True, comment="操作按钮缓存"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_wf_task_instance", "workflow_task", ["instance_id"], unique=False)
    op.create_index("ix_wf_task_assignee", "workflow_task", ["assignee_id"], unique=False)
    op.create_index("ix_wf_task_assignee_pending", "workflow_task", ["assignee_id", "status"], unique=False)
    op.create_index("ix_wf_task_instance_node", "workflow_task", ["instance_id", "node_id", "status"], unique=False)

    # ==================================================================
    # 6. workflow_task_actor — 任务参与者（加签/转交）
    # ==================================================================
    op.create_table(
        "workflow_task_actor",
        sa.Column("id", sa.String(21), nullable=False),
        sa.Column("sort", sa.Integer(), server_default="0", nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default="false", nullable=True),
        sa.Column("sys_create_datetime", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("sys_update_datetime", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("sys_creator_id", sa.String(21), nullable=True),
        sa.Column("sys_modifier_id", sa.String(21), nullable=True),
        sa.Column("sys_dept_id", sa.String(21), nullable=True),
        sa.Column("task_id", sa.String(21), nullable=False, comment="关联任务"),
        sa.Column("actor_type", sa.String(20), nullable=False, comment="类型: add_sign_before/after/parallel/transfer/delegate"),
        sa.Column("from_user_id", sa.String(21), nullable=True, comment="原处理人（转交/委派时）"),
        sa.Column("to_user_id", sa.String(21), nullable=False, comment="目标人"),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending", comment="状态: pending/approved/rejected"),
        sa.Column("comment", sa.Text(), nullable=True, comment="备注"),
        sa.Column("handled_at", sa.DateTime(), nullable=True, comment="处理时间"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_wf_actor_task", "workflow_task_actor", ["task_id"], unique=False)

    # ==================================================================
    # 7. workflow_log — 操作日志
    # ==================================================================
    op.create_table(
        "workflow_log",
        sa.Column("id", sa.String(21), nullable=False),
        sa.Column("sort", sa.Integer(), server_default="0", nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default="false", nullable=True),
        sa.Column("sys_create_datetime", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("sys_update_datetime", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("sys_creator_id", sa.String(21), nullable=True),
        sa.Column("sys_modifier_id", sa.String(21), nullable=True),
        sa.Column("sys_dept_id", sa.String(21), nullable=True),
        sa.Column("instance_id", sa.String(21), nullable=False, comment="关联实例"),
        sa.Column("node_id", sa.String(64), nullable=True, comment="关联节点"),
        sa.Column("node_name", sa.String(200), nullable=True, comment="节点名称"),
        sa.Column("action", sa.String(30), nullable=False, comment="操作: submit/approve/reject/return/.../copy_read"),
        sa.Column("operator_id", sa.String(21), nullable=True, comment="操作人"),
        sa.Column("operator_name", sa.String(100), nullable=True, comment="操作人姓名"),
        sa.Column("comment", sa.Text(), nullable=True, comment="操作意见"),
        sa.Column("extra_data", jsonb_col, nullable=True, comment="附加数据"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_wf_log_instance", "workflow_log", ["instance_id"], unique=False)
    op.create_index("ix_wf_log_instance_time", "workflow_log", ["instance_id", "sys_create_datetime"], unique=False)

    # ==================================================================
    # 8. workflow_matrix — 审批矩阵
    # ==================================================================
    op.create_table(
        "workflow_matrix",
        sa.Column("id", sa.String(21), nullable=False),
        sa.Column("sort", sa.Integer(), server_default="0", nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default="false", nullable=True),
        sa.Column("sys_create_datetime", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("sys_update_datetime", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("sys_creator_id", sa.String(21), nullable=True),
        sa.Column("sys_modifier_id", sa.String(21), nullable=True),
        sa.Column("sys_dept_id", sa.String(21), nullable=True),
        sa.Column("name", sa.String(100), nullable=False, comment="矩阵名称"),
        sa.Column("code", sa.String(100), nullable=False, unique=True, comment="编码"),
        sa.Column("description", sa.Text(), nullable=True, comment="描述"),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft", comment="状态: draft/published/disabled"),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1", comment="版本号"),
        sa.Column("rules", jsonb_col, nullable=False, comment="规则列表"),
        sa.Column("grid_view", jsonb_col, nullable=True, comment="矩阵视图配置"),
        sa.Column("match_strategy", sa.String(20), nullable=False, server_default="first_match", comment="匹配策略: first_match"),
        sa.Column("no_match_action", sa.String(20), nullable=False, server_default="default_approver", comment="无匹配处理: default_approver/auto_pass/reject"),
        sa.Column("fallback", jsonb_col, nullable=True, comment="兜底审批人配置"),
        sa.Column("application_id", sa.String(21), nullable=True, comment="所属应用ID"),
        sa.CheckConstraint("status IN ('draft','published','disabled')", name="ck_wf_matrix_status"),
        sa.CheckConstraint("match_strategy IN ('first_match')", name="ck_wf_matrix_match"),
        sa.CheckConstraint("no_match_action IN ('default_approver','auto_pass','reject')", name="ck_wf_matrix_nomatch"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_wf_matrix_app", "workflow_matrix", ["application_id"], unique=False)


def downgrade() -> None:
    """手动编写的 downgrade，按创建逆序 DROP"""
    op.drop_table("workflow_matrix")
    op.drop_table("workflow_log")
    op.drop_table("workflow_task_actor")
    op.drop_table("workflow_task")
    op.drop_table("workflow_instance_return")
    op.drop_table("workflow_instance")
    op.drop_table("workflow_definition_version")
    op.drop_table("workflow_definition")
