"""add data source sql_ai_config column

Revision ID: z6a7b8c9d0e1
Revises: y5z6a7b8c9d0
Create Date: 2026-07-20 13:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'z6a7b8c9d0e1'
down_revision: Union[str, None] = 'y5z6a7b8c9d0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'core_data_source',
        sa.Column(
            'sql_ai_config',
            sa.JSON(),
            nullable=True,
            server_default=sa.text("'{}'"),
            comment='SQL AI助手上下文：选表/字段/关系',
        ),
    )
    op.execute("UPDATE core_data_source SET sql_ai_config = '{}' WHERE sql_ai_config IS NULL")


def downgrade() -> None:
    op.drop_column('core_data_source', 'sql_ai_config')
