"""fix ai assistant BaseModel audit columns

Revision ID: d1e2f3a4b5c6
Revises: c0d1e2f3a4b5
Create Date: 2026-08-10 21:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d1e2f3a4b5c6"
down_revision: Union[str, None] = "c0d1e2f3a4b5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _index_exists(inspector, table_name: str, index_name: str) -> bool:
    return any(index["name"] == index_name for index in inspector.get_indexes(table_name))


def _add_audit_columns(table: str) -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns(table)}

    if "sys_creator_id" not in columns:
        op.add_column(
            table,
            sa.Column(
                "sys_creator_id",
                sa.String(length=21),
                nullable=True,
                comment="创建人ID（逻辑外键关联core_user）",
            ),
        )
    if "sys_modifier_id" not in columns:
        op.add_column(
            table,
            sa.Column(
                "sys_modifier_id",
                sa.String(length=21),
                nullable=True,
                comment="修改人ID（逻辑外键关联core_user）",
            ),
        )
    if "sys_dept_id" not in columns:
        op.add_column(
            table,
            sa.Column(
                "sys_dept_id",
                sa.String(length=21),
                nullable=True,
                comment="部门ID（逻辑外键关联core_dept）",
            ),
        )

    # inspector may be stale after add_column; re-inspect indexes
    inspector = sa.inspect(bind)
    for index_name, cols in (
        (f"ix_{table}_sys_creator_id", ["sys_creator_id"]),
        (f"ix_{table}_sys_dept_id", ["sys_dept_id"]),
    ):
        if not _index_exists(inspector, table, index_name):
            op.create_index(index_name, table, cols, unique=False)


def upgrade() -> None:
    _add_audit_columns("ai_assistant_conversation")
    _add_audit_columns("ai_assistant_message")


def downgrade() -> None:
    bind = op.get_bind()
    for table in ("ai_assistant_message", "ai_assistant_conversation"):
        inspector = sa.inspect(bind)
        for index_name in (
            f"ix_{table}_sys_dept_id",
            f"ix_{table}_sys_creator_id",
        ):
            if _index_exists(inspector, table, index_name):
                op.drop_index(index_name, table_name=table)

        columns = {column["name"] for column in inspector.get_columns(table)}
        for col in ("sys_dept_id", "sys_modifier_id", "sys_creator_id"):
            if col in columns:
                op.drop_column(table, col)
