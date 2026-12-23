"""add print_template.param_schema

Revision ID: w4x5y6z7a8b9
Revises: v3w4x5y6z7a8
Create Date: 2026-08-04 21:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "w4x5y6z7a8b9"
down_revision: Union[str, None] = "v3w4x5y6z7a8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "print_template",
        sa.Column(
            "param_schema",
            sa.JSON(),
            nullable=True,
            comment="参数 schema（绑定数据源 params 汇总快照）",
        ),
    )


def downgrade() -> None:
    op.drop_column("print_template", "param_schema")
