"""add workflow approval matrix table

Revision ID: j0k1l2m3n4o5
Revises: i9j0k1l2m3n4
Create Date: 2026-06-21 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'j0k1l2m3n4o5'
down_revision: Union[str, None] = 'i9j0k1l2m3n4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'workflow_approval_matrix',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('sort', sa.Integer(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=True),
        sa.Column('sys_create_datetime', sa.DateTime(), nullable=True),
        sa.Column('sys_update_datetime', sa.DateTime(), nullable=True),
        sa.Column('sys_creator_id', sa.String(length=36), nullable=True),
        sa.Column('sys_modifier_id', sa.String(length=36), nullable=True),
        sa.Column('sys_dept_id', sa.String(length=21), nullable=True, comment='部门ID'),
        sa.Column('application_id', sa.String(length=21), nullable=True),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('code', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=True),
        sa.Column('version', sa.Integer(), nullable=True),
        sa.Column('rules', sa.JSON(), nullable=True),
        sa.Column('grid_view', sa.JSON(), nullable=True),
        sa.Column('match_strategy', sa.String(length=20), nullable=True),
        sa.Column('no_match_action', sa.String(length=20), nullable=True),
        sa.Column('fallback', sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('code'),
    )
    op.create_index('ix_workflow_approval_matrix_code', 'workflow_approval_matrix', ['code'])
    op.create_index('ix_workflow_approval_matrix_status', 'workflow_approval_matrix', ['status'])
    op.create_index(
        op.f('ix_workflow_approval_matrix_application_id'),
        'workflow_approval_matrix',
        ['application_id'],
    )


def downgrade() -> None:
    op.drop_index(op.f('ix_workflow_approval_matrix_application_id'), table_name='workflow_approval_matrix')
    op.drop_index('ix_workflow_approval_matrix_status', table_name='workflow_approval_matrix')
    op.drop_index('ix_workflow_approval_matrix_code', table_name='workflow_approval_matrix')
    op.drop_table('workflow_approval_matrix')
