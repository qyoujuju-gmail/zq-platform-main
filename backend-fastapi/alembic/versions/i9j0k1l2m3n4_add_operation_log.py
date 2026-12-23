"""add operation log table

Revision ID: i9j0k1l2m3n4
Revises: h8i9j0k1l2m3
Create Date: 2026-06-16 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from app.db_dialect import server_default_now

revision: str = 'i9j0k1l2m3n4'
down_revision: Union[str, None] = 'h8i9j0k1l2m3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'core_operation_log',
        sa.Column('operator_id', sa.String(length=21), nullable=True, comment='操作人ID'),
        sa.Column('operator_name', sa.String(length=150), nullable=True, comment='操作人用户名'),
        sa.Column('dept_id', sa.String(length=21), nullable=True, comment='操作人部门ID'),
        sa.Column('module', sa.String(length=50), nullable=True, comment='模块'),
        sa.Column('title', sa.String(length=200), nullable=True, comment='操作标题'),
        sa.Column('business_type', sa.String(length=20), nullable=True, comment='业务动作类型'),
        sa.Column('method', sa.String(length=10), nullable=False, comment='HTTP方法'),
        sa.Column('request_url', sa.String(length=500), nullable=False, comment='请求URL'),
        sa.Column('request_params', sa.JSON(), nullable=True, comment='请求参数(JSON)'),
        sa.Column('response_code', sa.Integer(), nullable=True, comment='HTTP响应状态码'),
        sa.Column('status', sa.Integer(), nullable=True, comment='操作状态: 0-失败, 1-成功'),
        sa.Column('error_msg', sa.String(length=500), nullable=True, comment='错误信息'),
        sa.Column('cost_time', sa.Integer(), nullable=True, comment='耗时(毫秒)'),
        sa.Column('client_ip', sa.String(length=50), nullable=True, comment='客户端IP'),
        sa.Column('ip_location', sa.String(length=100), nullable=True, comment='IP属地'),
        sa.Column('user_agent', sa.Text(), nullable=True, comment='用户代理'),
        sa.Column('browser_type', sa.String(length=50), nullable=True, comment='浏览器类型'),
        sa.Column('os_type', sa.String(length=50), nullable=True, comment='操作系统'),
        sa.Column('device_type', sa.String(length=20), nullable=True, comment='设备类型'),
        sa.Column('remark', sa.String(length=255), nullable=True, comment='备注'),
        sa.Column('id', sa.String(length=21), nullable=False, comment='主键ID(NanoId)'),
        sa.Column('sort', sa.Integer(), nullable=True, comment='排序'),
        sa.Column('is_deleted', sa.Boolean(), nullable=True, comment='是否删除'),
        sa.Column('sys_create_datetime', sa.DateTime(), server_default=server_default_now(), nullable=True, comment='创建时间'),
        sa.Column('sys_update_datetime', sa.DateTime(), server_default=server_default_now(), nullable=True, comment='更新时间'),
        sa.Column('sys_creator_id', sa.String(length=21), nullable=True, comment='创建人ID'),
        sa.Column('sys_modifier_id', sa.String(length=21), nullable=True, comment='修改人ID'),
        sa.Column('sys_dept_id', sa.String(length=21), nullable=True, comment='部门ID'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_core_operation_log_operator_id', 'core_operation_log', ['operator_id'])
    op.create_index('ix_core_operation_log_operator_name', 'core_operation_log', ['operator_name'])
    op.create_index('ix_core_operation_log_dept_id', 'core_operation_log', ['dept_id'])
    op.create_index('ix_core_operation_log_module', 'core_operation_log', ['module'])
    op.create_index('ix_core_operation_log_business_type', 'core_operation_log', ['business_type'])
    op.create_index('ix_core_operation_log_method', 'core_operation_log', ['method'])
    op.create_index('ix_core_operation_log_status', 'core_operation_log', ['status'])
    op.create_index('ix_core_operation_log_client_ip', 'core_operation_log', ['client_ip'])
    op.create_index('ix_core_operation_log_is_deleted', 'core_operation_log', ['is_deleted'])
    op.create_index('ix_core_operation_log_sys_create_datetime', 'core_operation_log', ['sys_create_datetime'])
    op.create_index('ix_op_log_operator_datetime', 'core_operation_log', ['operator_id', 'sys_create_datetime'])
    op.create_index('ix_op_log_module_type_datetime', 'core_operation_log', ['module', 'business_type', 'sys_create_datetime'])
    op.create_index('ix_op_log_status_datetime', 'core_operation_log', ['status', 'sys_create_datetime'])


def downgrade() -> None:
    op.drop_index('ix_op_log_status_datetime', table_name='core_operation_log')
    op.drop_index('ix_op_log_module_type_datetime', table_name='core_operation_log')
    op.drop_index('ix_op_log_operator_datetime', table_name='core_operation_log')
    op.drop_index('ix_core_operation_log_sys_create_datetime', table_name='core_operation_log')
    op.drop_index('ix_core_operation_log_is_deleted', table_name='core_operation_log')
    op.drop_index('ix_core_operation_log_client_ip', table_name='core_operation_log')
    op.drop_index('ix_core_operation_log_status', table_name='core_operation_log')
    op.drop_index('ix_core_operation_log_method', table_name='core_operation_log')
    op.drop_index('ix_core_operation_log_business_type', table_name='core_operation_log')
    op.drop_index('ix_core_operation_log_module', table_name='core_operation_log')
    op.drop_index('ix_core_operation_log_dept_id', table_name='core_operation_log')
    op.drop_index('ix_core_operation_log_operator_name', table_name='core_operation_log')
    op.drop_index('ix_core_operation_log_operator_id', table_name='core_operation_log')
    op.drop_table('core_operation_log')
