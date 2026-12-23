"""print_dataset support online_form source type

Revision ID: x5y6z7a8b9c0
Revises: w4x5y6z7a8b9
Create Date: 2026-08-05 15:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "x5y6z7a8b9c0"
down_revision: Union[str, None] = "w4x5y6z7a8b9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "print_dataset",
        sa.Column(
            "source_type",
            sa.String(length=20),
            nullable=False,
            server_default="data_source",
            comment="来源类型: data_source/online_form",
        ),
    )
    op.add_column(
        "print_dataset",
        sa.Column(
            "form_code",
            sa.String(length=100),
            nullable=True,
            comment="在线表单编码",
        ),
    )
    op.add_column(
        "print_dataset",
        sa.Column(
            "pk_param",
            sa.String(length=50),
            nullable=True,
            comment="表单主键参数名（默认 formRecordId）",
        ),
    )
    op.alter_column(
        "print_dataset",
        "data_source_id",
        existing_type=sa.String(length=21),
        nullable=True,
        comment="数据源ID",
    )
    op.create_index(
        "ix_print_dataset_form_code", "print_dataset", ["form_code"]
    )


def downgrade() -> None:
    # online_form 行 data_source_id 为空，需先清理再恢复 NOT NULL
    op.execute(
        "DELETE FROM print_dataset WHERE source_type = 'online_form' OR data_source_id IS NULL"
    )
    op.drop_index("ix_print_dataset_form_code", table_name="print_dataset")
    op.alter_column(
        "print_dataset",
        "data_source_id",
        existing_type=sa.String(length=21),
        nullable=False,
        comment="数据源ID",
    )
    op.drop_column("print_dataset", "pk_param")
    op.drop_column("print_dataset", "form_code")
    op.drop_column("print_dataset", "source_type")
