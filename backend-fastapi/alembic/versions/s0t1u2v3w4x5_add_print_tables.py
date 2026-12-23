"""add print_template and print_log tables

Revision ID: s0t1u2v3w4x5
Revises: r9s0t1u2v3w4
Create Date: 2026-08-04 11:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from app.db_dialect import server_default_now

revision: str = "s0t1u2v3w4x5"
down_revision: Union[str, None] = "r9s0t1u2v3w4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_BASE_COLS = [
    sa.Column("id", sa.String(length=21), nullable=False, comment="主键ID(NanoId)"),
    sa.Column("sort", sa.Integer(), nullable=True, comment="排序"),
    sa.Column("is_deleted", sa.Boolean(), nullable=True, comment="是否删除"),
    sa.Column(
        "sys_create_datetime",
        sa.DateTime(),
        server_default=server_default_now(),
        nullable=True,
        comment="创建时间",
    ),
    sa.Column(
        "sys_update_datetime",
        sa.DateTime(),
        server_default=server_default_now(),
        nullable=True,
        comment="更新时间",
    ),
    sa.Column("sys_creator_id", sa.String(length=21), nullable=True, comment="创建人ID"),
    sa.Column("sys_modifier_id", sa.String(length=21), nullable=True, comment="修改人ID"),
    sa.Column("sys_dept_id", sa.String(length=21), nullable=True, comment="部门ID"),
]


def upgrade() -> None:
    op.create_table(
        "print_template",
        sa.Column("application_id", sa.String(length=21), nullable=True, comment="所属应用ID"),
        sa.Column("name", sa.String(length=100), nullable=False, comment="模板名称"),
        sa.Column("code", sa.String(length=100), nullable=False, comment="模板编码"),
        sa.Column("category", sa.String(length=50), nullable=True, comment="分类"),
        sa.Column("description", sa.Text(), nullable=True, comment="描述"),
        sa.Column("form_code", sa.String(length=100), nullable=True, comment="关联表单编码"),
        sa.Column("page_code", sa.String(length=100), nullable=True, comment="关联页面编码"),
        sa.Column("template_content", sa.Text(), nullable=True, comment="模板内容(JSON)"),
        sa.Column("variable_schema", sa.JSON(), nullable=True, comment="变量 schema"),
        sa.Column(
            "status",
            sa.String(length=20),
            nullable=True,
            server_default="draft",
            comment="状态",
        ),
        sa.Column("version", sa.Integer(), nullable=True, server_default="1", comment="版本号"),
        *_BASE_COLS,
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index("ix_print_template_application_id", "print_template", ["application_id"])
    op.create_index("ix_print_template_form_code", "print_template", ["form_code"])
    op.create_index("ix_print_template_page_code", "print_template", ["page_code"])
    op.create_index("ix_print_template_status", "print_template", ["status"])
    op.create_index("ix_print_template_is_deleted", "print_template", ["is_deleted"])
    op.create_index("ix_print_template_code", "print_template", ["code"])

    op.create_table(
        "print_log",
        sa.Column("template_id", sa.String(length=36), nullable=False, comment="模板ID"),
        sa.Column("template_code", sa.String(length=100), nullable=True, comment="模板编码"),
        sa.Column("form_code", sa.String(length=100), nullable=True, comment="表单编码"),
        sa.Column("form_data_id", sa.String(length=36), nullable=True, comment="表单数据ID"),
        sa.Column("page_code", sa.String(length=100), nullable=True, comment="页面编码"),
        sa.Column(
            "print_action",
            sa.String(length=20),
            nullable=True,
            server_default="print",
            comment="动作",
        ),
        sa.Column("operator_id", sa.String(length=36), nullable=True, comment="操作人ID"),
        sa.Column("operator_name", sa.String(length=100), nullable=True, comment="操作人姓名"),
        *_BASE_COLS,
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_print_log_template_id", "print_log", ["template_id"])
    op.create_index("ix_print_log_form_code", "print_log", ["form_code"])
    op.create_index("ix_print_log_form_data_id", "print_log", ["form_data_id"])
    op.create_index("ix_print_log_is_deleted", "print_log", ["is_deleted"])


def downgrade() -> None:
    op.drop_index("ix_print_log_is_deleted", table_name="print_log")
    op.drop_index("ix_print_log_form_data_id", table_name="print_log")
    op.drop_index("ix_print_log_form_code", table_name="print_log")
    op.drop_index("ix_print_log_template_id", table_name="print_log")
    op.drop_table("print_log")
    op.drop_index("ix_print_template_code", table_name="print_template")
    op.drop_index("ix_print_template_is_deleted", table_name="print_template")
    op.drop_index("ix_print_template_status", table_name="print_template")
    op.drop_index("ix_print_template_page_code", table_name="print_template")
    op.drop_index("ix_print_template_form_code", table_name="print_template")
    op.drop_index("ix_print_template_application_id", table_name="print_template")
    op.drop_table("print_template")
