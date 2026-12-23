"""workflow bind print templates

Revision ID: y6z7a8b9c0d1
Revises: x5y6z7a8b9c0
Create Date: 2026-08-05 16:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "y6z7a8b9c0d1"
down_revision: Union[str, None] = "x5y6z7a8b9c0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "workflow_definition",
        sa.Column(
            "print_template_ids",
            sa.JSON(),
            nullable=True,
            comment="关联打印模板ID列表（草稿）",
        ),
    )
    op.add_column(
        "workflow_definition",
        sa.Column(
            "published_print_template_ids",
            sa.JSON(),
            nullable=True,
            comment="已发布版本打印模板ID列表",
        ),
    )
    op.add_column(
        "workflow_definition",
        sa.Column(
            "print_visibility",
            sa.String(length=20),
            nullable=False,
            server_default="always",
            comment="打印可见性: always/after_approved/never（草稿）",
        ),
    )
    op.add_column(
        "workflow_definition",
        sa.Column(
            "published_print_visibility",
            sa.String(length=20),
            nullable=False,
            server_default="always",
            comment="已发布打印可见性",
        ),
    )
    op.add_column(
        "workflow_instance",
        sa.Column(
            "print_template_ids_snapshot",
            sa.JSON(),
            nullable=True,
            comment="发起时打印模板ID快照",
        ),
    )
    op.add_column(
        "workflow_instance",
        sa.Column(
            "print_visibility_snapshot",
            sa.String(length=20),
            nullable=False,
            server_default="always",
            comment="发起时打印可见性快照",
        ),
    )
    op.add_column(
        "workflow_definition_version",
        sa.Column(
            "print_template_ids",
            sa.JSON(),
            nullable=True,
            comment="该版本打印模板ID列表",
        ),
    )
    op.add_column(
        "workflow_definition_version",
        sa.Column(
            "print_visibility",
            sa.String(length=20),
            nullable=False,
            server_default="always",
            comment="该版本打印可见性",
        ),
    )

    # 回填空列表，避免 published_* 为 NULL 时被误读成草稿配置
    op.execute(
        "UPDATE workflow_definition SET print_template_ids = '[]' "
        "WHERE print_template_ids IS NULL"
    )
    op.execute(
        "UPDATE workflow_definition SET published_print_template_ids = '[]' "
        "WHERE published_print_template_ids IS NULL"
    )
    op.execute(
        "UPDATE workflow_definition_version SET print_template_ids = '[]' "
        "WHERE print_template_ids IS NULL"
    )


def downgrade() -> None:
    op.drop_column("workflow_definition_version", "print_visibility")
    op.drop_column("workflow_definition_version", "print_template_ids")
    op.drop_column("workflow_instance", "print_visibility_snapshot")
    op.drop_column("workflow_instance", "print_template_ids_snapshot")
    op.drop_column("workflow_definition", "published_print_visibility")
    op.drop_column("workflow_definition", "print_visibility")
    op.drop_column("workflow_definition", "published_print_template_ids")
    op.drop_column("workflow_definition", "print_template_ids")
