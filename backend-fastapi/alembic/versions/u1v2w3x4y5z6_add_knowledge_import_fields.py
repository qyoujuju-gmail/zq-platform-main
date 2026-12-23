"""add knowledge import fields

Revision ID: u1v2w3x4y5z6
Revises: t0u1v2w3x4y5
Create Date: 2026-07-10 08:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'u1v2w3x4y5z6'
down_revision: Union[str, None] = 't0u1v2w3x4y5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'ai_knowledge_base',
        sa.Column('knowledge_type', sa.String(length=20), nullable=True, server_default='general', comment='知识库类型: general/web'),
    )
    op.add_column(
        'ai_knowledge_document',
        sa.Column('source_type', sa.String(length=20), nullable=True, server_default='file', comment='来源类型: file/web/qa/table'),
    )
    op.add_column(
        'ai_knowledge_document',
        sa.Column('source_meta', sa.JSON(), nullable=True, comment='来源元数据'),
    )


def downgrade() -> None:
    op.drop_column('ai_knowledge_document', 'source_meta')
    op.drop_column('ai_knowledge_document', 'source_type')
    op.drop_column('ai_knowledge_base', 'knowledge_type')
