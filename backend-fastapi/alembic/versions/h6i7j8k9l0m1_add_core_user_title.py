"""add core_user.title (DingTalk 职位)

Revision ID: h6i7j8k9l0m1
Revises: g4h5i6j7k8l9
Create Date: 2026-12-19 23:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "h6i7j8k9l0m1"
down_revision: Union[str, None] = "g4h5i6j7k8l9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "core_user",
        sa.Column("title", sa.String(length=128), nullable=True, comment="职位"),
    )


def downgrade() -> None:
    op.drop_column("core_user", "title")
