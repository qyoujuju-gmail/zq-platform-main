"""add file version history and activity log

Revision ID: m4n5o6p7q8r9
Revises: l3m4n5o6p7q8
Create Date: 2026-08-01 11:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "m4n5o6p7q8r9"
down_revision: Union[str, None] = "l3m4n5o6p7q8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "core_file_version",
        sa.Column("id", sa.String(length=21), primary_key=True, comment="主键ID(NanoId)"),
        sa.Column("sort", sa.Integer(), server_default="0", comment="排序"),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), comment="是否删除"),
        sa.Column("sys_create_datetime", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), comment="创建时间"),
        sa.Column("sys_update_datetime", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), comment="更新时间"),
        sa.Column("sys_creator_id", sa.String(length=21), nullable=True, comment="创建人ID"),
        sa.Column("sys_modifier_id", sa.String(length=21), nullable=True, comment="修改人ID"),
        sa.Column("sys_dept_id", sa.String(length=21), nullable=True, comment="部门ID"),
        sa.Column("file_id", sa.String(length=36), nullable=False, comment="文件ID"),
        sa.Column("version", sa.Integer(), nullable=False, comment="版本号"),
        sa.Column("name", sa.String(length=255), nullable=False, comment="快照时文件名"),
        sa.Column("storage_type", sa.String(length=20), server_default="local", comment="存储类型"),
        sa.Column("storage_path", sa.Text(), nullable=False, comment="存储路径"),
        sa.Column("size", sa.BigInteger(), server_default="0", comment="文件大小"),
        sa.Column("md5", sa.String(length=32), nullable=True, comment="MD5"),
        sa.Column("mime_type", sa.String(length=200), nullable=True, comment="MIME"),
        sa.Column("file_ext", sa.String(length=50), nullable=True, comment="扩展名"),
        sa.Column("source", sa.String(length=30), nullable=False, server_default="onlyoffice", comment="来源"),
        sa.Column("change_summary", sa.String(length=500), nullable=True, comment="变更摘要"),
        sa.Column("operator_id", sa.String(length=36), nullable=True, comment="操作人ID"),
    )
    op.create_index("ix_core_file_version_is_deleted", "core_file_version", ["is_deleted"])
    op.create_index("ix_core_file_version_sys_create_datetime", "core_file_version", ["sys_create_datetime"])
    op.create_index("ix_core_file_version_sys_update_datetime", "core_file_version", ["sys_update_datetime"])
    op.create_index("ix_core_file_version_sys_creator_id", "core_file_version", ["sys_creator_id"])
    op.create_index("ix_core_file_version_sys_dept_id", "core_file_version", ["sys_dept_id"])
    op.create_index("ix_file_version_file_created", "core_file_version", ["file_id", "sys_create_datetime"])
    op.create_index("ix_file_version_storage_path", "core_file_version", ["storage_path"])
    op.create_unique_constraint("uq_file_version_file_ver", "core_file_version", ["file_id", "version"])

    op.create_table(
        "core_file_activity",
        sa.Column("id", sa.String(length=21), primary_key=True, comment="主键ID(NanoId)"),
        sa.Column("sort", sa.Integer(), server_default="0", comment="排序"),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), comment="是否删除"),
        sa.Column("sys_create_datetime", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), comment="创建时间"),
        sa.Column("sys_update_datetime", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), comment="更新时间"),
        sa.Column("sys_creator_id", sa.String(length=21), nullable=True, comment="创建人ID"),
        sa.Column("sys_modifier_id", sa.String(length=21), nullable=True, comment="修改人ID"),
        sa.Column("sys_dept_id", sa.String(length=21), nullable=True, comment="部门ID"),
        sa.Column("file_id", sa.String(length=36), nullable=False, comment="文件/文件夹ID"),
        sa.Column("action", sa.String(length=40), nullable=False, comment="操作类型"),
        sa.Column("operator_id", sa.String(length=36), nullable=True, comment="操作人ID"),
        sa.Column("operator_name", sa.String(length=100), nullable=True, server_default="", comment="操作人名称"),
        sa.Column("comment", sa.Text(), server_default="", comment="备注"),
        sa.Column("extra_data", sa.JSON(), nullable=True, comment="额外数据"),
        sa.Column("ip_address", sa.String(length=50), server_default="", comment="IP地址"),
    )
    op.create_index("ix_core_file_activity_is_deleted", "core_file_activity", ["is_deleted"])
    op.create_index("ix_core_file_activity_sys_create_datetime", "core_file_activity", ["sys_create_datetime"])
    op.create_index("ix_core_file_activity_sys_update_datetime", "core_file_activity", ["sys_update_datetime"])
    op.create_index("ix_core_file_activity_sys_creator_id", "core_file_activity", ["sys_creator_id"])
    op.create_index("ix_core_file_activity_sys_dept_id", "core_file_activity", ["sys_dept_id"])
    op.create_index("ix_file_activity_file_created", "core_file_activity", ["file_id", "sys_create_datetime"])
    op.create_index("ix_file_activity_operator_created", "core_file_activity", ["operator_id", "sys_create_datetime"])
    op.create_index("ix_file_activity_action", "core_file_activity", ["action"])


def downgrade() -> None:
    op.drop_table("core_file_activity")
    op.drop_table("core_file_version")
