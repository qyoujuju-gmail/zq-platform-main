"""extend code_sequence and add code_reserved_number

Revision ID: m3n4o5p6q7r8
Revises: l2m3n4o5p6q7
Create Date: 2026-06-28 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from app.db_dialect import server_default_now

revision: str = 'm3n4o5p6q7r8'
down_revision: Union[str, None] = 'l2m3n4o5p6q7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'code_sequence',
        sa.Column('form_code', sa.String(length=100), server_default='', nullable=True, comment='表单编码'),
    )
    op.add_column(
        'code_sequence',
        sa.Column('field_code', sa.String(length=100), server_default='', nullable=True, comment='编码字段名'),
    )
    op.add_column(
        'code_sequence',
        sa.Column('composition_key', sa.String(length=500), server_default='', nullable=True, comment='编号组成键'),
    )
    op.create_index(
        'idx_code_seq_v2',
        'code_sequence',
        ['form_code', 'field_code', 'composition_key', 'date_key'],
        unique=False,
    )

    op.create_table(
        'code_reserved_number',
        sa.Column('id', sa.String(length=21), nullable=False, comment='主键ID(NanoId)'),
        sa.Column('sort', sa.Integer(), nullable=True, comment='排序'),
        sa.Column('is_deleted', sa.Boolean(), nullable=True, comment='是否删除'),
        sa.Column('sys_create_datetime', sa.DateTime(), server_default=server_default_now(), nullable=True, comment='创建时间'),
        sa.Column('sys_update_datetime', sa.DateTime(), server_default=server_default_now(), nullable=True, comment='更新时间'),
        sa.Column('sys_creator_id', sa.String(length=21), nullable=True, comment='创建人ID'),
        sa.Column('sys_modifier_id', sa.String(length=21), nullable=True, comment='修改人ID'),
        sa.Column('sys_dept_id', sa.String(length=21), nullable=True, comment='部门ID'),
        sa.Column('form_code', sa.String(length=100), nullable=False, comment='表单编码'),
        sa.Column('field_code', sa.String(length=100), nullable=False, comment='编码字段名'),
        sa.Column('composition_key', sa.String(length=500), nullable=False, comment='编号组成键'),
        sa.Column('reserved_numbers', sa.Text(), nullable=False, comment='预留流水号'),
        sa.Column('description', sa.Text(), nullable=True, comment='描述'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('idx_code_reserved_lookup', 'code_reserved_number', ['form_code', 'field_code', 'composition_key'], unique=False)
    op.create_index(op.f('ix_code_reserved_number_is_deleted'), 'code_reserved_number', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_code_reserved_number_sys_create_datetime'), 'code_reserved_number', ['sys_create_datetime'], unique=False)
    op.create_index(op.f('ix_code_reserved_number_sys_creator_id'), 'code_reserved_number', ['sys_creator_id'], unique=False)
    op.create_index(op.f('ix_code_reserved_number_sys_dept_id'), 'code_reserved_number', ['sys_dept_id'], unique=False)
    op.create_index(op.f('ix_code_reserved_number_sys_update_datetime'), 'code_reserved_number', ['sys_update_datetime'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_code_reserved_number_sys_update_datetime'), table_name='code_reserved_number')
    op.drop_index(op.f('ix_code_reserved_number_sys_dept_id'), table_name='code_reserved_number')
    op.drop_index(op.f('ix_code_reserved_number_sys_creator_id'), table_name='code_reserved_number')
    op.drop_index(op.f('ix_code_reserved_number_sys_create_datetime'), table_name='code_reserved_number')
    op.drop_index(op.f('ix_code_reserved_number_is_deleted'), table_name='code_reserved_number')
    op.drop_index('idx_code_reserved_lookup', table_name='code_reserved_number')
    op.drop_table('code_reserved_number')

    op.drop_index('idx_code_seq_v2', table_name='code_sequence')
    op.drop_column('code_sequence', 'composition_key')
    op.drop_column('code_sequence', 'field_code')
    op.drop_column('code_sequence', 'form_code')
