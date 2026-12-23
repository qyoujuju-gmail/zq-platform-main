"""add file share link table

Revision ID: q8r9s0t1u2v3
Revises: p7q8r9s0t1u2
Create Date: 2026-08-02 09:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "q8r9s0t1u2v3"
down_revision: Union[str, None] = "p7q8r9s0t1u2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "core_file_share_link",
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
        sa.Column("token", sa.String(length=64), nullable=False, comment="分享链接令牌"),
        sa.Column("file_id", sa.String(length=36), nullable=False, comment="文件ID"),
        sa.Column("password_hash", sa.String(length=128), nullable=True, comment="提取码哈希"),
        sa.Column("expires_at", sa.DateTime(), nullable=True, comment="过期时间(NULL永不过期)"),
        sa.Column("max_access_count", sa.Integer(), nullable=True, comment="最大访问次数"),
        sa.Column(
            "access_count",
            sa.Integer(),
            nullable=False,
            server_default="0",
            comment="已访问次数",
        ),
        sa.Column(
            "revoked",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
            comment="是否已撤销",
        ),
        sa.Column("created_by", sa.String(length=36), nullable=True, comment="创建人用户ID"),
    )
    op.create_index(
        "ix_core_file_share_link_is_deleted",
        "core_file_share_link",
        ["is_deleted"],
    )
    op.create_index(
        "ix_core_file_share_link_sys_create_datetime",
        "core_file_share_link",
        ["sys_create_datetime"],
    )
    op.create_index(
        "ix_core_file_share_link_sys_update_datetime",
        "core_file_share_link",
        ["sys_update_datetime"],
    )
    op.create_index(
        "ix_core_file_share_link_sys_creator_id",
        "core_file_share_link",
        ["sys_creator_id"],
    )
    op.create_index(
        "ix_core_file_share_link_sys_dept_id",
        "core_file_share_link",
        ["sys_dept_id"],
    )
    op.create_index(
        "uq_file_share_link_token",
        "core_file_share_link",
        ["token"],
        unique=True,
    )
    op.create_index(
        "ix_file_share_link_file_id",
        "core_file_share_link",
        ["file_id"],
    )
    op.create_index(
        "ix_file_share_link_expires_at",
        "core_file_share_link",
        ["expires_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_file_share_link_expires_at", table_name="core_file_share_link")
    op.drop_index("ix_file_share_link_file_id", table_name="core_file_share_link")
    op.drop_index("uq_file_share_link_token", table_name="core_file_share_link")
    op.drop_table("core_file_share_link")
