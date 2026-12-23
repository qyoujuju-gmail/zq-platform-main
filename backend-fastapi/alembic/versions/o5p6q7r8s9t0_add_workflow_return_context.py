"""add workflow instance return context

Revision ID: o5p6q7r8s9t0
Revises: n4o5p6q7r8s9
Create Date: 2026-07-01 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'o5p6q7r8s9t0'
down_revision: Union[str, None] = 'n4o5p6q7r8s9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'workflow_instance',
        sa.Column('return_context', sa.JSON(), nullable=True, comment='驳回上下文（重提策略等）'),
    )


def downgrade() -> None:
    op.drop_column('workflow_instance', 'return_context')
