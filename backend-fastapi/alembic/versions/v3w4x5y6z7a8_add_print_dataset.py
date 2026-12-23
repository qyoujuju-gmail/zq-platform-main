"""add print_dataset table

Revision ID: v3w4x5y6z7a8
Revises: u2v3w4x5y6z7
Create Date: 2026-08-04 13:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from app.db_dialect import server_default_now

revision: str = "v3w4x5y6z7a8"
down_revision: Union[str, None] = "u2v3w4x5y6z7"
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
        "print_dataset",
        sa.Column("template_id", sa.String(length=21), nullable=False, comment="打印模板ID"),
        sa.Column(
            "data_source_id", sa.String(length=21), nullable=False, comment="数据源ID"
        ),
        sa.Column("alias", sa.String(length=100), nullable=False, comment="设计器数据集别名"),
        sa.Column("field_mapping", sa.JSON(), nullable=True, comment="字段映射"),
        sa.Column("convert_config", sa.JSON(), nullable=True, comment="转换配置（预留）"),
        *_BASE_COLS,
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_print_dataset_template_id", "print_dataset", ["template_id"])
    op.create_index(
        "ix_print_dataset_data_source_id", "print_dataset", ["data_source_id"]
    )
    op.create_index("ix_print_dataset_is_deleted", "print_dataset", ["is_deleted"])


def downgrade() -> None:
    op.drop_index("ix_print_dataset_is_deleted", table_name="print_dataset")
    op.drop_index("ix_print_dataset_data_source_id", table_name="print_dataset")
    op.drop_index("ix_print_dataset_template_id", table_name="print_dataset")
    op.drop_table("print_dataset")
