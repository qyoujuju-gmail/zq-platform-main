"""fix knowledge term base model columns

Revision ID: t0u1v2w3x4y5
Revises: s9t0u1v2w3x4
Create Date: 2026-07-10 07:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 't0u1v2w3x4y5'
down_revision: Union[str, None] = 's9t0u1v2w3x4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _index_exists(inspector, table_name: str, index_name: str) -> bool:
    return any(index['name'] == index_name for index in inspector.get_indexes(table_name))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column['name'] for column in inspector.get_columns('ai_knowledge_term')}

    if 'sys_dept_id' not in columns:
        op.add_column(
            'ai_knowledge_term',
            sa.Column('sys_dept_id', sa.String(length=21), nullable=True, comment='部门ID'),
        )

    indexes = {
        'ix_ai_knowledge_term_is_deleted': ['is_deleted'],
        'ix_ai_knowledge_term_sys_create_datetime': ['sys_create_datetime'],
        'ix_ai_knowledge_term_sys_update_datetime': ['sys_update_datetime'],
        'ix_ai_knowledge_term_sys_creator_id': ['sys_creator_id'],
        'ix_ai_knowledge_term_sys_dept_id': ['sys_dept_id'],
    }
    for index_name, columns in indexes.items():
        if not _index_exists(inspector, 'ai_knowledge_term', index_name):
            op.create_index(index_name, 'ai_knowledge_term', columns, unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    for index_name in (
        'ix_ai_knowledge_term_sys_dept_id',
        'ix_ai_knowledge_term_sys_creator_id',
        'ix_ai_knowledge_term_sys_update_datetime',
        'ix_ai_knowledge_term_sys_create_datetime',
        'ix_ai_knowledge_term_is_deleted',
    ):
        if _index_exists(inspector, 'ai_knowledge_term', index_name):
            op.drop_index(index_name, table_name='ai_knowledge_term')

    columns = {column['name'] for column in inspector.get_columns('ai_knowledge_term')}
    if 'sys_dept_id' in columns:
        op.drop_column('ai_knowledge_term', 'sys_dept_id')
