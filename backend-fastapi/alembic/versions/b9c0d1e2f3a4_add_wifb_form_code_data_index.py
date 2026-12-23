"""add composite index on workflow_instance_form_binding form_code+form_data_id

Revision ID: b9c0d1e2f3a4
Revises: a8b9c0d1e2f3
Create Date: 2026-08-06 12:10:00.000000

"""
from typing import Sequence, Union

from alembic import op

revision: str = "b9c0d1e2f3a4"
down_revision: Union[str, None] = "a8b9c0d1e2f3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_wifb_form_code_data",
        "workflow_instance_form_binding",
        ["form_code", "form_data_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_wifb_form_code_data", table_name="workflow_instance_form_binding")
