"""extend file collaborator for folder ACL (subject_type/subject_id)

Revision ID: n5o6p7q8r9s0
Revises: m4n5o6p7q8r9
Create Date: 2026-08-01 21:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "n5o6p7q8r9s0"
down_revision: Union[str, None] = "m4n5o6p7q8r9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "core_file_collaborator",
        sa.Column(
            "subject_type",
            sa.String(length=20),
            nullable=True,
            server_default="user",
            comment="授权对象类型: user/dept",
        ),
    )
    op.add_column(
        "core_file_collaborator",
        sa.Column(
            "subject_id",
            sa.String(length=36),
            nullable=True,
            comment="授权对象ID（用户/部门）",
        ),
    )

    # 回填：旧 user_id → subject_id
    op.execute(
        sa.text(
            "UPDATE core_file_collaborator "
            "SET subject_type = 'user', subject_id = user_id "
            "WHERE subject_id IS NULL"
        )
    )

    op.alter_column(
        "core_file_collaborator",
        "subject_type",
        existing_type=sa.String(length=20),
        nullable=False,
        server_default="user",
    )
    op.alter_column(
        "core_file_collaborator",
        "subject_id",
        existing_type=sa.String(length=36),
        nullable=False,
    )

    op.drop_constraint(
        "uq_file_collaborator_file_user",
        "core_file_collaborator",
        type_="unique",
    )
    op.drop_index("ix_file_collaborator_user_id", table_name="core_file_collaborator")
    op.drop_column("core_file_collaborator", "user_id")

    op.create_unique_constraint(
        "uq_file_collaborator_file_subject",
        "core_file_collaborator",
        ["file_id", "subject_type", "subject_id"],
    )
    op.create_index(
        "ix_file_collaborator_subject",
        "core_file_collaborator",
        ["subject_type", "subject_id"],
    )

    # 更新 permission 注释语义（列本身不变，仅文档）
    op.alter_column(
        "core_file_collaborator",
        "permission",
        existing_type=sa.String(length=10),
        comment="权限: view/edit/manage",
        existing_nullable=False,
        existing_server_default="view",
    )
    op.alter_column(
        "core_file_collaborator",
        "file_id",
        existing_type=sa.String(length=36),
        comment="节点ID（文件或文件夹）",
        existing_nullable=False,
    )


def downgrade() -> None:
    op.add_column(
        "core_file_collaborator",
        sa.Column(
            "user_id",
            sa.String(length=36),
            nullable=True,
            comment="协作者用户ID",
        ),
    )
    op.execute(
        sa.text(
            "UPDATE core_file_collaborator "
            "SET user_id = subject_id "
            "WHERE subject_type = 'user'"
        )
    )
    # 部门授权在降级时无法映射为 user，删除以免违反非空
    op.execute(
        sa.text(
            "DELETE FROM core_file_collaborator WHERE subject_type <> 'user' OR user_id IS NULL"
        )
    )
    op.alter_column(
        "core_file_collaborator",
        "user_id",
        existing_type=sa.String(length=36),
        nullable=False,
    )

    op.drop_index("ix_file_collaborator_subject", table_name="core_file_collaborator")
    op.drop_constraint(
        "uq_file_collaborator_file_subject",
        "core_file_collaborator",
        type_="unique",
    )
    op.drop_column("core_file_collaborator", "subject_id")
    op.drop_column("core_file_collaborator", "subject_type")

    op.create_index(
        "ix_file_collaborator_user_id",
        "core_file_collaborator",
        ["user_id"],
    )
    op.create_unique_constraint(
        "uq_file_collaborator_file_user",
        "core_file_collaborator",
        ["file_id", "user_id"],
    )
