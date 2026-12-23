"""add knowledge term table

Revision ID: s9t0u1v2w3x4
Revises: r8s9t0u1v2w3
Create Date: 2026-07-09 23:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 's9t0u1v2w3x4'
down_revision: Union[str, None] = 'r8s9t0u1v2w3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'ai_knowledge_term',
        sa.Column('knowledge_base_id', sa.String(length=21), nullable=False, comment='所属知识库ID'),
        sa.Column('content', sa.String(length=256), nullable=False, comment='术语内容'),
        sa.Column('id', sa.String(length=21), nullable=False, comment='主键ID'),
        sa.Column('sort', sa.Integer(), nullable=True, comment='排序'),
        sa.Column('is_deleted', sa.Boolean(), nullable=True, comment='是否删除'),
        sa.Column('sys_create_datetime', sa.DateTime(), nullable=True, comment='创建时间'),
        sa.Column('sys_update_datetime', sa.DateTime(), nullable=True, comment='更新时间'),
        sa.Column('sys_creator_id', sa.String(length=21), nullable=True, comment='创建人ID'),
        sa.Column('sys_modifier_id', sa.String(length=21), nullable=True, comment='修改人ID'),
        sa.Column('sys_dept_id', sa.String(length=21), nullable=True, comment='部门ID'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('idx_knowledge_term_kb_content', 'ai_knowledge_term', ['knowledge_base_id', 'content'])
    op.create_index(op.f('ix_ai_knowledge_term_knowledge_base_id'), 'ai_knowledge_term', ['knowledge_base_id'])
    op.create_index(op.f('ix_ai_knowledge_term_is_deleted'), 'ai_knowledge_term', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_ai_knowledge_term_sys_create_datetime'), 'ai_knowledge_term', ['sys_create_datetime'], unique=False)
    op.create_index(op.f('ix_ai_knowledge_term_sys_update_datetime'), 'ai_knowledge_term', ['sys_update_datetime'], unique=False)
    op.create_index(op.f('ix_ai_knowledge_term_sys_creator_id'), 'ai_knowledge_term', ['sys_creator_id'], unique=False)
    op.create_index(op.f('ix_ai_knowledge_term_sys_dept_id'), 'ai_knowledge_term', ['sys_dept_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_ai_knowledge_term_sys_dept_id'), table_name='ai_knowledge_term')
    op.drop_index(op.f('ix_ai_knowledge_term_sys_creator_id'), table_name='ai_knowledge_term')
    op.drop_index(op.f('ix_ai_knowledge_term_sys_update_datetime'), table_name='ai_knowledge_term')
    op.drop_index(op.f('ix_ai_knowledge_term_sys_create_datetime'), table_name='ai_knowledge_term')
    op.drop_index(op.f('ix_ai_knowledge_term_is_deleted'), table_name='ai_knowledge_term')
    op.drop_index(op.f('ix_ai_knowledge_term_knowledge_base_id'), table_name='ai_knowledge_term')
    op.drop_index('idx_knowledge_term_kb_content', table_name='ai_knowledge_term')
    op.drop_table('ai_knowledge_term')
