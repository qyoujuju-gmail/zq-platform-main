"""add workflow form_data_id indexes for reverse lookup

Revision ID: a8b9c0d1e2f3
Revises: z7a8b9c0d1e2
Create Date: 2026-08-06 11:50:00.000000

"""
from typing import Sequence, Union

from alembic import op

revision: str = "a8b9c0d1e2f3"
down_revision: Union[str, None] = "z7a8b9c0d1e2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_workflow_instance_form_data_id",
        "workflow_instance",
        ["form_data_id"],
    )
    op.create_index(
        "ix_workflow_instance_form_code_data",
        "workflow_instance",
        ["form_code", "form_data_id"],
    )
    op.create_index(
        "ix_wifb_form_data_id",
        "workflow_instance_form_binding",
        ["form_data_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_wifb_form_data_id", table_name="workflow_instance_form_binding")
    op.drop_index("ix_workflow_instance_form_code_data", table_name="workflow_instance")
    op.drop_index("ix_workflow_instance_form_data_id", table_name="workflow_instance")
