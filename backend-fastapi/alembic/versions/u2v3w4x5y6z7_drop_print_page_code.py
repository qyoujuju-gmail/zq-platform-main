"""drop page_code from print_template and print_log

Revision ID: u2v3w4x5y6z7
Revises: t1u2v3w4x5y6
Create Date: 2026-08-04 13:25:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "u2v3w4x5y6z7"
down_revision: Union[str, None] = "t1u2v3w4x5y6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index("ix_print_template_page_code", table_name="print_template")
    op.drop_column("print_template", "page_code")
    op.drop_column("print_log", "page_code")


def downgrade() -> None:
    op.add_column(
        "print_log",
        sa.Column("page_code", sa.String(length=100), nullable=True, comment="页面编码"),
    )
    op.add_column(
        "print_template",
        sa.Column(
            "page_code", sa.String(length=100), nullable=True, comment="关联页面编码"
        ),
    )
    op.create_index("ix_print_template_page_code", "print_template", ["page_code"])
