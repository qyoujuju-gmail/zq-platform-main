"""add data source page_config column

Revision ID: c9d0e1f2g3h4
Revises: b8c9d0e1f2g3
Create Date: 2026-07-27 15:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'c9d0e1f2g3h4'
down_revision: Union[str, None] = 'b8c9d0e1f2g3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'core_data_source',
        sa.Column(
            'page_config',
            sa.JSON(),
            nullable=True,
            comment='分页配置: page_param/page_size_param/list_path/total_path/count_sql',
        ),
    )
    op.execute("UPDATE core_data_source SET page_config = '{}' WHERE page_config IS NULL")


def downgrade() -> None:
    op.drop_column('core_data_source', 'page_config')
