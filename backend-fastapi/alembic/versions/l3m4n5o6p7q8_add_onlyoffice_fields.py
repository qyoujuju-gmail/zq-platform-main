"""add onlyoffice fields and file collaborator

Revision ID: l3m4n5o6p7q8
Revises: k2l3m4n5o6p7
Create Date: 2026-07-30 21:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'l3m4n5o6p7q8'
down_revision: Union[str, None] = 'k2l3m4n5o6p7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'core_file_manager',
        sa.Column('office_key_version', sa.Integer(), nullable=False, server_default='0', comment='OnlyOffice document.key 版本'),
    )
    op.add_column(
        'core_file_manager',
        sa.Column('office_last_callback_at', sa.DateTime(), nullable=True, comment='OnlyOffice 最近回调时间'),
    )

    op.add_column(
        'core_file_access_token',
        sa.Column('purpose', sa.String(length=20), nullable=True, server_default='stream', comment='用途: stream/onlyoffice'),
    )

    op.create_table(
        'core_file_collaborator',
        sa.Column('id', sa.String(length=21), primary_key=True, comment='主键ID(NanoId)'),
        sa.Column('sort', sa.Integer(), nullable=True, server_default='0', comment='排序'),
        sa.Column('is_deleted', sa.Boolean(), nullable=True, server_default=sa.text('false'), comment='是否删除'),
        sa.Column('sys_create_datetime', sa.DateTime(), nullable=True, comment='创建时间'),
        sa.Column('sys_update_datetime', sa.DateTime(), nullable=True, comment='更新时间'),
        sa.Column('sys_creator_id', sa.String(length=21), nullable=True, comment='创建人ID'),
        sa.Column('sys_modifier_id', sa.String(length=21), nullable=True, comment='修改人ID'),
        sa.Column('sys_dept_id', sa.String(length=21), nullable=True, comment='部门ID'),
        sa.Column('file_id', sa.String(length=36), nullable=False, comment='文件ID'),
        sa.Column('user_id', sa.String(length=36), nullable=False, comment='协作者用户ID'),
        sa.Column('permission', sa.String(length=10), nullable=False, server_default='view', comment='权限: view/edit'),
        sa.UniqueConstraint('file_id', 'user_id', name='uq_file_collaborator_file_user'),
    )
    op.create_index('ix_file_collaborator_file_id', 'core_file_collaborator', ['file_id'])
    op.create_index('ix_file_collaborator_user_id', 'core_file_collaborator', ['user_id'])
    op.create_index(op.f('ix_core_file_collaborator_is_deleted'), 'core_file_collaborator', ['is_deleted'])
    op.create_index(op.f('ix_core_file_collaborator_sys_create_datetime'), 'core_file_collaborator', ['sys_create_datetime'])
    op.create_index(op.f('ix_core_file_collaborator_sys_creator_id'), 'core_file_collaborator', ['sys_creator_id'])
    op.create_index(op.f('ix_core_file_collaborator_sys_dept_id'), 'core_file_collaborator', ['sys_dept_id'])
    op.create_index(op.f('ix_core_file_collaborator_sys_update_datetime'), 'core_file_collaborator', ['sys_update_datetime'])


def downgrade() -> None:
    op.drop_index(op.f('ix_core_file_collaborator_sys_update_datetime'), table_name='core_file_collaborator')
    op.drop_index(op.f('ix_core_file_collaborator_sys_dept_id'), table_name='core_file_collaborator')
    op.drop_index(op.f('ix_core_file_collaborator_sys_creator_id'), table_name='core_file_collaborator')
    op.drop_index(op.f('ix_core_file_collaborator_sys_create_datetime'), table_name='core_file_collaborator')
    op.drop_index(op.f('ix_core_file_collaborator_is_deleted'), table_name='core_file_collaborator')
    op.drop_index('ix_file_collaborator_user_id', table_name='core_file_collaborator')
    op.drop_index('ix_file_collaborator_file_id', table_name='core_file_collaborator')
    op.drop_table('core_file_collaborator')

    op.drop_column('core_file_access_token', 'purpose')
    op.drop_column('core_file_manager', 'office_last_callback_at')
    op.drop_column('core_file_manager', 'office_key_version')
