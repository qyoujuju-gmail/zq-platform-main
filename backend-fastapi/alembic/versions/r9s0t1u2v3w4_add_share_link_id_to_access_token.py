"""add share_link_id to file access token

Revision ID: r9s0t1u2v3w4
Revises: q8r9s0t1u2v3
Create Date: 2026-08-02 09:55:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "r9s0t1u2v3w4"
down_revision: Union[str, None] = "q8r9s0t1u2v3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "core_file_access_token",
        sa.Column(
            "share_link_id",
            sa.String(length=36),
            nullable=True,
            comment="关联的文件分享链接ID",
        ),
    )
    op.create_index(
        "ix_file_access_token_share_link_id",
        "core_file_access_token",
        ["share_link_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_file_access_token_share_link_id",
        table_name="core_file_access_token",
    )
    op.drop_column("core_file_access_token", "share_link_id")
