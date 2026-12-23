"""extend core_permission name and code length to 225

Revision ID: p6q7r8s9t0u1
Revises: o5p6q7r8s9t0
Create Date: 2026-07-06 23:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'p6q7r8s9t0u1'
down_revision: Union[str, None] = 'o5p6q7r8s9t0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        'core_permission',
        'name',
        existing_type=sa.String(length=64),
        type_=sa.String(length=225),
        existing_nullable=False,
    )
    op.alter_column(
        'core_permission',
        'code',
        existing_type=sa.String(length=64),
        type_=sa.String(length=225),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        'core_permission',
        'code',
        existing_type=sa.String(length=225),
        type_=sa.String(length=64),
        existing_nullable=False,
    )
    op.alter_column(
        'core_permission',
        'name',
        existing_type=sa.String(length=225),
        type_=sa.String(length=64),
        existing_nullable=False,
    )
