"""drop form columns from print_template and print_log

Revision ID: t1u2v3w4x5y6
Revises: s0t1u2v3w4x5
Create Date: 2026-08-04 13:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "t1u2v3w4x5y6"
down_revision: Union[str, None] = "s0t1u2v3w4x5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index("ix_print_template_form_code", table_name="print_template")
    op.drop_column("print_template", "form_code")

    op.drop_index("ix_print_log_form_data_id", table_name="print_log")
    op.drop_index("ix_print_log_form_code", table_name="print_log")
    op.drop_column("print_log", "form_data_id")
    op.drop_column("print_log", "form_code")


def downgrade() -> None:
    op.add_column(
        "print_log",
        sa.Column("form_code", sa.String(length=100), nullable=True, comment="表单编码"),
    )
    op.add_column(
        "print_log",
        sa.Column(
            "form_data_id", sa.String(length=36), nullable=True, comment="表单数据ID"
        ),
    )
    op.create_index("ix_print_log_form_code", "print_log", ["form_code"])
    op.create_index("ix_print_log_form_data_id", "print_log", ["form_data_id"])

    op.add_column(
        "print_template",
        sa.Column(
            "form_code", sa.String(length=100), nullable=True, comment="关联表单编码"
        ),
    )
    op.create_index("ix_print_template_form_code", "print_template", ["form_code"])
