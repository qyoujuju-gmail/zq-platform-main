"""add file manager search indexes

Revision ID: o6p7q8r9s0t1
Revises: n5o6p7q8r9s0
Create Date: 2026-08-01 22:50:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = "o6p7q8r9s0t1"
down_revision: Union[str, None] = "n5o6p7q8r9s0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_fm_creator_deleted",
        "core_file_manager",
        ["sys_creator_id", "is_deleted"],
    )
    op.create_index(
        "ix_fm_update_datetime",
        "core_file_manager",
        ["sys_update_datetime"],
    )


def downgrade() -> None:
    op.drop_index("ix_fm_update_datetime", table_name="core_file_manager")
    op.drop_index("ix_fm_creator_deleted", table_name="core_file_manager")
