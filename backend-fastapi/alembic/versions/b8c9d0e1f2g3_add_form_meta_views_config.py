"""add form_meta views_config column

Revision ID: b8c9d0e1f2g3
Revises: a7b8c9d0e1f2
Create Date: 2026-07-21 22:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'b8c9d0e1f2g3'
down_revision: Union[str, None] = 'a7b8c9d0e1f2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'form_meta',
        sa.Column(
            'views_config',
            sa.JSON(),
            nullable=True,
            comment='视图设计配置',
        ),
    )


def downgrade() -> None:
    op.drop_column('form_meta', 'views_config')
