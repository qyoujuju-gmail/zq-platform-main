"""add sys_dept_id to workflow_approval_matrix

Revision ID: k1l2m3n4o5p6
Revises: j0k1l2m3n4o5
Create Date: 2026-06-21 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'k1l2m3n4o5p6'
down_revision: Union[str, None] = 'j0k1l2m3n4o5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {col['name'] for col in inspector.get_columns('workflow_approval_matrix')}
    if 'sys_dept_id' not in columns:
        op.add_column(
            'workflow_approval_matrix',
            sa.Column('sys_dept_id', sa.String(length=21), nullable=True, comment='部门ID'),
        )
        op.create_index(
            op.f('ix_workflow_approval_matrix_sys_dept_id'),
            'workflow_approval_matrix',
            ['sys_dept_id'],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {col['name'] for col in inspector.get_columns('workflow_approval_matrix')}
    if 'sys_dept_id' in columns:
        op.drop_index(
            op.f('ix_workflow_approval_matrix_sys_dept_id'),
            table_name='workflow_approval_matrix',
        )
        op.drop_column('workflow_approval_matrix', 'sys_dept_id')
