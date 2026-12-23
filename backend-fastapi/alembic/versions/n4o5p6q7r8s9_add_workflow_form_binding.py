"""add workflow instance form binding

Revision ID: n4o5p6q7r8s9
Revises: m3n4o5p6q7r8
Create Date: 2026-07-01 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from app.db_dialect import is_sqlserver, server_default_now, sql_bool_literal, sql_now_expr

revision: str = 'n4o5p6q7r8s9'
down_revision: Union[str, None] = 'm3n4o5p6q7r8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'workflow_instance_form_binding',
        sa.Column('id', sa.String(length=21), nullable=False, comment='主键ID(NanoId)'),
        sa.Column('sort', sa.Integer(), nullable=True, comment='排序'),
        sa.Column('is_deleted', sa.Boolean(), nullable=True, comment='是否删除'),
        sa.Column('sys_create_datetime', sa.DateTime(), server_default=server_default_now(), nullable=True, comment='创建时间'),
        sa.Column('sys_update_datetime', sa.DateTime(), server_default=server_default_now(), nullable=True, comment='更新时间'),
        sa.Column('sys_creator_id', sa.String(length=21), nullable=True, comment='创建人ID'),
        sa.Column('sys_modifier_id', sa.String(length=21), nullable=True, comment='修改人ID'),
        sa.Column('sys_dept_id', sa.String(length=21), nullable=True, comment='部门ID'),
        sa.Column('instance_id', sa.String(length=21), nullable=False, comment='流程实例ID'),
        sa.Column('form_code', sa.String(length=100), nullable=False, comment='表单编码'),
        sa.Column('form_data_id', sa.String(length=36), nullable=False, comment='表单数据ID'),
        sa.Column('binding_type', sa.String(length=20), nullable=True, comment='绑定类型: primary/stage'),
        sa.Column('node_id', sa.String(length=50), nullable=True, comment='创建/归属节点ID'),
        sa.Column('link_to_binding_id', sa.String(length=21), nullable=True, comment='关联的主绑定ID'),
        sa.Column('link_rule', sa.JSON(), nullable=True, comment='关联规则'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_wifb_instance_id', 'workflow_instance_form_binding', ['instance_id'])
    op.create_index('ix_wifb_form_code', 'workflow_instance_form_binding', ['form_code'])
    op.create_index('ix_wifb_instance_node', 'workflow_instance_form_binding', ['instance_id', 'node_id'])
    op.create_index(
        op.f('ix_workflow_instance_form_binding_is_deleted'),
        'workflow_instance_form_binding',
        ['is_deleted'],
    )
    op.create_index(
        op.f('ix_workflow_instance_form_binding_sys_create_datetime'),
        'workflow_instance_form_binding',
        ['sys_create_datetime'],
    )
    op.create_index(
        op.f('ix_workflow_instance_form_binding_sys_creator_id'),
        'workflow_instance_form_binding',
        ['sys_creator_id'],
    )
    op.create_index(
        op.f('ix_workflow_instance_form_binding_sys_dept_id'),
        'workflow_instance_form_binding',
        ['sys_dept_id'],
    )

    op.add_column(
        'workflow_task',
        sa.Column('form_binding_id', sa.String(length=21), nullable=True, comment='关联表单绑定ID'),
    )
    op.create_index('ix_workflow_task_form_binding_id', 'workflow_task', ['form_binding_id'])

    # 为已有实例回填 primary binding
    false_lit = sql_bool_literal(False)
    now_expr = sql_now_expr()
    if is_sqlserver():
        id_expr = (
            "LEFT(LOWER(CONVERT(VARCHAR(32), HASHBYTES('MD5', "
            "CAST(NEWID() AS VARCHAR(36)) + wi.id), 2)), 21)"
        )
        json_empty = "'{}'"
    else:
        id_expr = "substr(md5(random()::text || wi.id), 1, 21)"
        json_empty = "'{}'::json"

    op.execute(f"""
        INSERT INTO workflow_instance_form_binding (
            id, sort, is_deleted, sys_create_datetime, sys_update_datetime,
            instance_id, form_code, form_data_id, binding_type, node_id, link_rule
        )
        SELECT
            {id_expr},
            0, {false_lit}, COALESCE(wi.started_at, {now_expr}), COALESCE(wi.started_at, {now_expr}),
            wi.id, wi.form_code, wi.form_data_id, 'primary', 'start', {json_empty}
        FROM workflow_instance wi
        WHERE wi.is_deleted = {false_lit}
          AND wi.form_code IS NOT NULL
          AND wi.form_code != ''
          AND wi.form_data_id IS NOT NULL
          AND wi.form_data_id != ''
          AND NOT EXISTS (
              SELECT 1 FROM workflow_instance_form_binding b
              WHERE b.instance_id = wi.id AND b.binding_type = 'primary' AND b.is_deleted = {false_lit}
          )
    """)


def downgrade() -> None:
    op.drop_index('ix_workflow_task_form_binding_id', table_name='workflow_task')
    op.drop_column('workflow_task', 'form_binding_id')
    op.drop_index(op.f('ix_workflow_instance_form_binding_sys_dept_id'), table_name='workflow_instance_form_binding')
    op.drop_index(op.f('ix_workflow_instance_form_binding_sys_creator_id'), table_name='workflow_instance_form_binding')
    op.drop_index(op.f('ix_workflow_instance_form_binding_sys_create_datetime'), table_name='workflow_instance_form_binding')
    op.drop_index(op.f('ix_workflow_instance_form_binding_is_deleted'), table_name='workflow_instance_form_binding')
    op.drop_index('ix_wifb_instance_node', table_name='workflow_instance_form_binding')
    op.drop_index('ix_wifb_form_code', table_name='workflow_instance_form_binding')
    op.drop_index('ix_wifb_instance_id', table_name='workflow_instance_form_binding')
    op.drop_table('workflow_instance_form_binding')
