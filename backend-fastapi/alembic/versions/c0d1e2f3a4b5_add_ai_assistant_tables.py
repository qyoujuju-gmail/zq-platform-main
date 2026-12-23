"""add ai assistant conversation tables

Revision ID: c0d1e2f3a4b5
Revises: b9c0d1e2f3a4
Create Date: 2026-08-10 21:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "c0d1e2f3a4b5"
down_revision: Union[str, None] = "b9c0d1e2f3a4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ai_assistant_conversation",
        sa.Column("id", sa.String(length=21), primary_key=True, comment="主键ID(NanoId)"),
        sa.Column("sort", sa.Integer(), server_default="0", comment="排序"),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), comment="是否删除"),
        sa.Column("sys_create_datetime", sa.DateTime(), comment="创建时间"),
        sa.Column("sys_update_datetime", sa.DateTime(), comment="更新时间"),
        sa.Column(
            "sys_creator_id",
            sa.String(length=21),
            nullable=True,
            comment="创建人ID（逻辑外键关联core_user）",
        ),
        sa.Column(
            "sys_modifier_id",
            sa.String(length=21),
            nullable=True,
            comment="修改人ID（逻辑外键关联core_user）",
        ),
        sa.Column(
            "sys_dept_id",
            sa.String(length=21),
            nullable=True,
            comment="部门ID（逻辑外键关联core_dept）",
        ),
        sa.Column("user_id", sa.String(length=21), nullable=False, comment="用户ID"),
        sa.Column("title", sa.String(length=200), server_default="", comment="对话标题"),
        sa.Column(
            "agent_id",
            sa.String(length=100),
            server_default="builtin.platform",
            comment="Agent 实现 ID",
        ),
        sa.Column("model_id", sa.String(length=21), nullable=True, comment="使用的模型ID"),
        sa.Column("extra_data", sa.JSON(), comment="元数据"),
        sa.Column("message_count", sa.Integer(), server_default="0", comment="消息数量"),
        sa.Column("total_tokens", sa.Integer(), server_default="0", comment="总 Token"),
    )
    op.create_index(
        "ix_ai_assistant_conversation_user",
        "ai_assistant_conversation",
        ["user_id"],
    )
    op.create_index(
        "ix_ai_assistant_conversation_is_deleted",
        "ai_assistant_conversation",
        ["is_deleted"],
    )
    op.create_index(
        "ix_ai_assistant_conversation_sys_creator_id",
        "ai_assistant_conversation",
        ["sys_creator_id"],
    )
    op.create_index(
        "ix_ai_assistant_conversation_sys_dept_id",
        "ai_assistant_conversation",
        ["sys_dept_id"],
    )

    op.create_table(
        "ai_assistant_message",
        sa.Column("id", sa.String(length=21), primary_key=True, comment="主键ID(NanoId)"),
        sa.Column("sort", sa.Integer(), server_default="0", comment="排序"),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), comment="是否删除"),
        sa.Column("sys_create_datetime", sa.DateTime(), comment="创建时间"),
        sa.Column("sys_update_datetime", sa.DateTime(), comment="更新时间"),
        sa.Column(
            "sys_creator_id",
            sa.String(length=21),
            nullable=True,
            comment="创建人ID（逻辑外键关联core_user）",
        ),
        sa.Column(
            "sys_modifier_id",
            sa.String(length=21),
            nullable=True,
            comment="修改人ID（逻辑外键关联core_user）",
        ),
        sa.Column(
            "sys_dept_id",
            sa.String(length=21),
            nullable=True,
            comment="部门ID（逻辑外键关联core_dept）",
        ),
        sa.Column("conversation_id", sa.String(length=21), nullable=False, comment="对话ID"),
        sa.Column("role", sa.String(length=20), nullable=False, comment="角色"),
        sa.Column("content", sa.Text(), comment="消息内容"),
        sa.Column("status", sa.String(length=20), server_default="completed", comment="状态"),
        sa.Column("reasoning_steps", sa.JSON(), comment="推理/工具步骤"),
        sa.Column("tool_calls", sa.JSON(), comment="工具调用记录"),
        sa.Column("prompt_tokens", sa.Integer(), server_default="0", comment="提示 Token"),
        sa.Column("completion_tokens", sa.Integer(), server_default="0", comment="生成 Token"),
        sa.Column("total_tokens", sa.Integer(), server_default="0", comment="总 Token"),
        sa.Column("elapsed_time", sa.Integer(), server_default="0", comment="耗时毫秒"),
        sa.Column("error_message", sa.Text(), comment="错误信息"),
    )
    op.create_index(
        "ix_ai_assistant_message_conversation_id",
        "ai_assistant_message",
        ["conversation_id"],
    )
    op.create_index(
        "ix_ai_assistant_message_conversation_role",
        "ai_assistant_message",
        ["conversation_id", "role"],
    )
    op.create_index(
        "ix_ai_assistant_message_sys_creator_id",
        "ai_assistant_message",
        ["sys_creator_id"],
    )
    op.create_index(
        "ix_ai_assistant_message_sys_dept_id",
        "ai_assistant_message",
        ["sys_dept_id"],
    )
    op.create_index(
        "ix_ai_assistant_message_is_deleted",
        "ai_assistant_message",
        ["is_deleted"],
    )


def downgrade() -> None:
    op.drop_index("ix_ai_assistant_message_sys_dept_id", table_name="ai_assistant_message")
    op.drop_index("ix_ai_assistant_message_sys_creator_id", table_name="ai_assistant_message")
    op.drop_index("ix_ai_assistant_message_is_deleted", table_name="ai_assistant_message")
    op.drop_index(
        "ix_ai_assistant_message_conversation_role",
        table_name="ai_assistant_message",
    )
    op.drop_index(
        "ix_ai_assistant_message_conversation_id",
        table_name="ai_assistant_message",
    )
    op.drop_table("ai_assistant_message")
    op.drop_index(
        "ix_ai_assistant_conversation_sys_dept_id",
        table_name="ai_assistant_conversation",
    )
    op.drop_index(
        "ix_ai_assistant_conversation_sys_creator_id",
        table_name="ai_assistant_conversation",
    )
    op.drop_index(
        "ix_ai_assistant_conversation_is_deleted",
        table_name="ai_assistant_conversation",
    )
    op.drop_index(
        "ix_ai_assistant_conversation_user",
        table_name="ai_assistant_conversation",
    )
    op.drop_table("ai_assistant_conversation")
