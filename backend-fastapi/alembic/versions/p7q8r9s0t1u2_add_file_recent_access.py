"""add file recent access table

Revision ID: p7q8r9s0t1u2
Revises: o6p7q8r9s0t1
Create Date: 2026-08-01 23:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "p7q8r9s0t1u2"
down_revision: Union[str, None] = "o6p7q8r9s0t1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "core_file_recent_access",
        sa.Column("id", sa.String(length=21), primary_key=True, comment="主键ID(NanoId)"),
        sa.Column("sort", sa.Integer(), server_default="0", comment="排序"),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), comment="是否删除"),
        sa.Column(
            "sys_create_datetime",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            comment="创建时间",
        ),
        sa.Column(
            "sys_update_datetime",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            comment="更新时间",
        ),
        sa.Column("sys_creator_id", sa.String(length=21), nullable=True, comment="创建人ID"),
        sa.Column("sys_modifier_id", sa.String(length=21), nullable=True, comment="修改人ID"),
        sa.Column("sys_dept_id", sa.String(length=21), nullable=True, comment="部门ID"),
        sa.Column("user_id", sa.String(length=36), nullable=False, comment="用户ID"),
        sa.Column("file_id", sa.String(length=36), nullable=False, comment="文件ID"),
        sa.Column("last_accessed_at", sa.DateTime(), nullable=False, comment="最后访问时间"),
        sa.Column(
            "access_count",
            sa.Integer(),
            nullable=False,
            server_default="1",
            comment="访问次数",
        ),
    )
    op.create_index(
        "ix_core_file_recent_access_is_deleted",
        "core_file_recent_access",
        ["is_deleted"],
    )
    op.create_index(
        "ix_core_file_recent_access_sys_create_datetime",
        "core_file_recent_access",
        ["sys_create_datetime"],
    )
    op.create_index(
        "ix_core_file_recent_access_sys_update_datetime",
        "core_file_recent_access",
        ["sys_update_datetime"],
    )
    op.create_index(
        "ix_core_file_recent_access_sys_creator_id",
        "core_file_recent_access",
        ["sys_creator_id"],
    )
    op.create_index(
        "ix_core_file_recent_access_sys_dept_id",
        "core_file_recent_access",
        ["sys_dept_id"],
    )
    op.create_unique_constraint(
        "uq_file_recent_user_file",
        "core_file_recent_access",
        ["user_id", "file_id"],
    )
    op.create_index(
        "ix_file_recent_user_accessed",
        "core_file_recent_access",
        ["user_id", "last_accessed_at"],
    )
    op.create_index(
        "ix_file_recent_file_id",
        "core_file_recent_access",
        ["file_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_file_recent_file_id", table_name="core_file_recent_access")
    op.drop_index("ix_file_recent_user_accessed", table_name="core_file_recent_access")
    op.drop_constraint(
        "uq_file_recent_user_file", "core_file_recent_access", type_="unique"
    )
    op.drop_table("core_file_recent_access")
