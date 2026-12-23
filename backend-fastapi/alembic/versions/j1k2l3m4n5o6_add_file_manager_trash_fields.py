"""add file manager trash fields

Revision ID: j1k2l3m4n5o6
Revises: a0b1c2d3e4f5
Create Date: 2026-07-30 20:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'j1k2l3m4n5o6'
down_revision: Union[str, None] = 'a0b1c2d3e4f5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'core_file_manager',
        sa.Column('deleted_at', sa.DateTime(), nullable=True, comment='软删除时间'),
    )
    op.add_column(
        'core_file_manager',
        sa.Column('original_parent_id', sa.String(length=36), nullable=True, comment='软删除前的父文件夹ID'),
    )
    op.create_index('ix_file_manager_deleted_at', 'core_file_manager', ['deleted_at'])

    # 回填历史软删记录，使其可出现在回收站（根目录用 '' 标记）
    op.execute(
        """
        UPDATE core_file_manager
        SET deleted_at = COALESCE(sys_update_datetime, sys_create_datetime, CURRENT_TIMESTAMP),
            original_parent_id = CASE
                WHEN parent_id IS NULL THEN ''
                ELSE parent_id
            END
        WHERE is_deleted = true
          AND deleted_at IS NULL
        """
    )


def downgrade() -> None:
    op.drop_index('ix_file_manager_deleted_at', table_name='core_file_manager')
    op.drop_column('core_file_manager', 'original_parent_id')
    op.drop_column('core_file_manager', 'deleted_at')
