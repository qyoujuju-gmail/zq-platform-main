"""add excel parse template table

Revision ID: q7r8s9t0u1v2
Revises: p6q7r8s9t0u1
Create Date: 2026-07-07 16:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from app.db_dialect import server_default_now

revision: str = 'q7r8s9t0u1v2'
down_revision: Union[str, None] = 'p6q7r8s9t0u1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'ai_excel_parse_template',
        sa.Column('name', sa.String(length=100), nullable=False, comment='模板名称'),
        sa.Column('code', sa.String(length=100), nullable=False, comment='模板编码'),
        sa.Column('description', sa.Text(), nullable=True, comment='描述'),
        sa.Column('config', sa.JSON(), nullable=True, comment='解析配置 JSON'),
        sa.Column('sample_file_id', sa.String(length=36), nullable=True, comment='样例文件 ID'),
        sa.Column('id', sa.String(length=21), nullable=False, comment='主键ID(NanoId)'),
        sa.Column('sort', sa.Integer(), nullable=True, comment='排序'),
        sa.Column('is_deleted', sa.Boolean(), nullable=True, comment='是否删除'),
        sa.Column('sys_create_datetime', sa.DateTime(), server_default=server_default_now(), nullable=True, comment='创建时间'),
        sa.Column('sys_update_datetime', sa.DateTime(), server_default=server_default_now(), nullable=True, comment='更新时间'),
        sa.Column('sys_creator_id', sa.String(length=21), nullable=True, comment='创建人ID'),
        sa.Column('sys_modifier_id', sa.String(length=21), nullable=True, comment='修改人ID'),
        sa.Column('sys_dept_id', sa.String(length=21), nullable=True, comment='部门ID'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('code'),
    )
    op.create_index('ix_ai_excel_parse_template_is_deleted', 'ai_excel_parse_template', ['is_deleted'])
    op.create_index('ix_ai_excel_parse_template_sys_create_datetime', 'ai_excel_parse_template', ['sys_create_datetime'])
    op.create_index('ix_ai_excel_parse_template_sys_creator_id', 'ai_excel_parse_template', ['sys_creator_id'])
    op.create_index('ix_ai_excel_parse_template_sys_dept_id', 'ai_excel_parse_template', ['sys_dept_id'])


def downgrade() -> None:
    op.drop_index('ix_ai_excel_parse_template_sys_dept_id', table_name='ai_excel_parse_template')
    op.drop_index('ix_ai_excel_parse_template_sys_creator_id', table_name='ai_excel_parse_template')
    op.drop_index('ix_ai_excel_parse_template_sys_create_datetime', table_name='ai_excel_parse_template')
    op.drop_index('ix_ai_excel_parse_template_is_deleted', table_name='ai_excel_parse_template')
    op.drop_table('ai_excel_parse_template')
