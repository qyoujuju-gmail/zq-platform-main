"""add mcp design and schema write gates

Revision ID: f3a4b5c6d7e8
Revises: e2f3a4b5c6d7
Create Date: 2026-08-14 11:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.db_dialect import server_default_bool

revision: str = "f3a4b5c6d7e8"
down_revision: Union[str, None] = "e2f3a4b5c6d7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "ai_mcp_endpoint",
        sa.Column(
            "allow_design",
            sa.Boolean(),
            server_default=server_default_bool(False),
            nullable=True,
            comment="是否允许设计预览工具（risk=design）",
        ),
    )
    op.add_column(
        "ai_mcp_endpoint",
        sa.Column(
            "allow_schema_write",
            sa.Boolean(),
            server_default=server_default_bool(False),
            nullable=True,
            comment="是否允许设计落库工具（risk=schema）",
        ),
    )


def downgrade() -> None:
    op.drop_column("ai_mcp_endpoint", "allow_schema_write")
    op.drop_column("ai_mcp_endpoint", "allow_design")
