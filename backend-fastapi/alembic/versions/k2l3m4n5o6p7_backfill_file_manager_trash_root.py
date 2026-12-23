"""backfill file manager trash root markers

Revision ID: k2l3m4n5o6p7
Revises: j1k2l3m4n5o6
Create Date: 2026-07-30 21:05:00.000000

已执行过 j1k2l3m4n5o6 的环境：回填根目录软删标记，并将历史软删写入 deleted_at。
"""
from typing import Sequence, Union

from alembic import op

revision: str = 'k2l3m4n5o6p7'
down_revision: Union[str, None] = 'j1k2l3m4n5o6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 历史软删且尚未写入 deleted_at
    op.execute(
        """
        UPDATE core_file_manager
        SET deleted_at = COALESCE(sys_update_datetime, sys_create_datetime, CURRENT_TIMESTAMP),
            original_parent_id = CASE
                WHEN parent_id IS NULL THEN ''
                ELSE COALESCE(original_parent_id, parent_id)
            END
        WHERE is_deleted = true
          AND deleted_at IS NULL
        """
    )
    # 已有 deleted_at、位于根目录、但 original_parent_id 仍为 NULL 的直接删除项
    op.execute(
        """
        UPDATE core_file_manager
        SET original_parent_id = ''
        WHERE is_deleted = true
          AND deleted_at IS NOT NULL
          AND parent_id IS NULL
          AND original_parent_id IS NULL
        """
    )


def downgrade() -> None:
    # 数据回填不回滚
    pass
