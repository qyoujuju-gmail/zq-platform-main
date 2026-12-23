"""add knowledge paragraph table and paragraph_id

Revision ID: r8s9t0u1v2w3
Revises: q7r8s9t0u1v2
Create Date: 2026-07-09 22:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'r8s9t0u1v2w3'
down_revision: Union[str, None] = 'q7r8s9t0u1v2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'ai_knowledge_paragraph',
        sa.Column('knowledge_base_id', sa.String(length=21), nullable=False, comment='所属知识库ID'),
        sa.Column('document_id', sa.String(length=21), nullable=False, comment='所属文档ID'),
        sa.Column('position', sa.Integer(), nullable=True, comment='在文档中的位置序号'),
        sa.Column('title', sa.String(length=512), nullable=True, comment='段落标题（Markdown 标题等）'),
        sa.Column('content', sa.Text(), nullable=False, comment='段落完整文本内容'),
        sa.Column('token_count', sa.Integer(), nullable=True, comment='Token 数'),
        sa.Column('char_count', sa.Integer(), nullable=True, comment='字符数'),
        sa.Column('word_count', sa.Integer(), nullable=True, comment='词数'),
        sa.Column('segment_count', sa.Integer(), nullable=True, comment='下属检索块数量'),
        sa.Column('page_number', sa.Integer(), nullable=True, comment='来源页码（PDF/PPT）'),
        sa.Column('extra_metadata', sa.JSON(), nullable=True, comment='元数据（标题层级/来源等）'),
        sa.Column('enabled', sa.Boolean(), nullable=True, comment='是否启用'),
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
    op.create_index('idx_paragraph_kb_doc', 'ai_knowledge_paragraph', ['knowledge_base_id', 'document_id'], unique=False)
    op.create_index('idx_paragraph_kb_enabled', 'ai_knowledge_paragraph', ['knowledge_base_id', 'enabled'], unique=False)
    op.create_index(op.f('ix_ai_knowledge_paragraph_document_id'), 'ai_knowledge_paragraph', ['document_id'], unique=False)
    op.create_index(op.f('ix_ai_knowledge_paragraph_knowledge_base_id'), 'ai_knowledge_paragraph', ['knowledge_base_id'], unique=False)

    op.add_column(
        'ai_knowledge_segment',
        sa.Column('paragraph_id', sa.String(length=21), nullable=True, comment='所属逻辑段ID（Paragraph）'),
    )
    op.create_index(op.f('ix_ai_knowledge_segment_paragraph_id'), 'ai_knowledge_segment', ['paragraph_id'], unique=False)

    op.add_column(
        'ai_knowledge_base',
        sa.Column('paragraph_size', sa.Integer(), nullable=True, comment='逻辑段大小（字符数）'),
    )
    op.add_column(
        'ai_knowledge_base',
        sa.Column('paragraph_count', sa.Integer(), nullable=True, comment='逻辑段数量'),
    )
    op.add_column(
        'ai_knowledge_document',
        sa.Column('paragraph_count', sa.Integer(), nullable=True, comment='逻辑段数量'),
    )

    op.execute("UPDATE ai_knowledge_base SET paragraph_size = 4096 WHERE paragraph_size IS NULL")
    op.execute("UPDATE ai_knowledge_base SET paragraph_count = 0 WHERE paragraph_count IS NULL")
    op.execute("UPDATE ai_knowledge_document SET paragraph_count = 0 WHERE paragraph_count IS NULL")


def downgrade() -> None:
    op.drop_column('ai_knowledge_document', 'paragraph_count')
    op.drop_column('ai_knowledge_base', 'paragraph_count')
    op.drop_column('ai_knowledge_base', 'paragraph_size')
    op.drop_index(op.f('ix_ai_knowledge_segment_paragraph_id'), table_name='ai_knowledge_segment')
    op.drop_column('ai_knowledge_segment', 'paragraph_id')
    op.drop_index(op.f('ix_ai_knowledge_paragraph_knowledge_base_id'), table_name='ai_knowledge_paragraph')
    op.drop_index(op.f('ix_ai_knowledge_paragraph_document_id'), table_name='ai_knowledge_paragraph')
    op.drop_index('idx_paragraph_kb_enabled', table_name='ai_knowledge_paragraph')
    op.drop_index('idx_paragraph_kb_doc', table_name='ai_knowledge_paragraph')
    op.drop_table('ai_knowledge_paragraph')
