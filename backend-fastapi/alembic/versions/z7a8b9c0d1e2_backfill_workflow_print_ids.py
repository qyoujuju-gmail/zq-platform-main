"""backfill workflow print template published ids

Revision ID: z7a8b9c0d1e2
Revises: y6z7a8b9c0d1
Create Date: 2026-08-05 16:40:00.000000

"""
from typing import Sequence, Union

from alembic import op

revision: str = "z7a8b9c0d1e2"
down_revision: Union[str, None] = "y6z7a8b9c0d1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 兼容已执行 y6z7 但未回填的环境；禁止 published_* 长期为 NULL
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
    pass
