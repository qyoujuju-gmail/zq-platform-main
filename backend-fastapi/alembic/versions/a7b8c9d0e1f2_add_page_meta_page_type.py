"""add page_meta page_type column

Revision ID: a7b8c9d0e1f2
Revises: z6a7b8c9d0e1
Create Date: 2026-07-20 16:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'a7b8c9d0e1f2'
down_revision: Union[str, None] = 'z6a7b8c9d0e1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'page_meta',
        sa.Column(
            'page_type',
            sa.String(length=20),
            nullable=False,
            server_default='dashboard',
            comment='页面类型: dashboard/custom',
        ),
    )
    op.create_index('ix_page_meta_page_type', 'page_meta', ['page_type'])


def downgrade() -> None:
    op.drop_index('ix_page_meta_page_type', table_name='page_meta')
    op.drop_column('page_meta', 'page_type')
