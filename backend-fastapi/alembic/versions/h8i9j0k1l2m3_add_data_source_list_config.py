"""add data source list_config column

Revision ID: h8i9j0k1l2m3
Revises: g7h8i9j0k1l2
Create Date: 2026-06-05 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'h8i9j0k1l2m3'
down_revision: Union[str, None] = 'g7h8i9j0k1l2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'core_data_source',
        sa.Column(
            'list_config',
            sa.JSON(),
            nullable=True,
            comment='列表后处理: sort_field/sort_order/limit',
        ),
    )
    op.execute("UPDATE core_data_source SET list_config = '{}' WHERE list_config IS NULL")


def downgrade() -> None:
    op.drop_column('core_data_source', 'list_config')
