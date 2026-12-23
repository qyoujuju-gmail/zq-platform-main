"""add workflow definition versioning

Revision ID: l2m3n4o5p6q7
Revises: k1l2m3n4o5p6
Create Date: 2026-06-21 16:00:00.000000

"""
import json
from datetime import datetime
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from app.db_dialect import (
    server_default_bool,
    server_default_now,
    sql_bool_literal,
    sql_json_text_cast,
)
from nanoid import generate
from sqlalchemy import text

revision: str = 'l2m3n4o5p6q7'
down_revision: Union[str, None] = 'k1l2m3n4o5p6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _as_json(value):
    """从数据库读出 JSON 列后规范为 Python 对象"""
    if value is None:
        return {}
    if isinstance(value, str):
        return json.loads(value)
    return value


def _json_bind(value):
    """asyncpg 执行 text() 时，JSON 列参数需传 JSON 字符串"""
    if value is None:
        return None
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return value


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    wf_columns = {col['name'] for col in inspector.get_columns('workflow_definition')}
    if 'published_version' not in wf_columns:
        op.add_column('workflow_definition', sa.Column('published_version', sa.Integer(), nullable=True, comment='当前已发布版本号'))
        op.add_column('workflow_definition', sa.Column('published_at', sa.DateTime(), nullable=True, comment='最后发布时间'))
        op.add_column('workflow_definition', sa.Column('published_by_id', sa.String(length=21), nullable=True, comment='最后发布人ID'))
        op.add_column('workflow_definition', sa.Column('published_flow_definition', sa.JSON(), nullable=True, comment='已发布流程定义'))
        op.add_column('workflow_definition', sa.Column('published_form_code', sa.String(length=100), nullable=True, server_default='', comment='已发布版本关联表单编码'))
        op.add_column('workflow_definition', sa.Column('published_document_template_codes', sa.JSON(), nullable=True, comment='已发布版本文档模板编码列表'))
        op.add_column('workflow_definition', sa.Column('has_unpublished_changes', sa.Boolean(), nullable=False, server_default=server_default_bool(False), comment='草稿相对已发布是否有未发布修改'))

    inst_columns = {col['name'] for col in inspector.get_columns('workflow_instance')}
    if 'workflow_version' not in inst_columns:
        op.add_column('workflow_instance', sa.Column('workflow_version', sa.Integer(), nullable=True, comment='发起时绑定的发布版本号'))
        op.add_column('workflow_instance', sa.Column('flow_definition_snapshot', sa.JSON(), nullable=True, comment='发起时流程定义快照'))
        op.add_column('workflow_instance', sa.Column('document_template_codes_snapshot', sa.JSON(), nullable=True, comment='发起时文档模板快照'))

    if 'workflow_definition_version' not in inspector.get_table_names():
        op.create_table(
            'workflow_definition_version',
            sa.Column('id', sa.String(length=21), nullable=False, comment='主键ID(NanoId)'),
            sa.Column('sort', sa.Integer(), nullable=True, comment='排序'),
            sa.Column('is_deleted', sa.Boolean(), nullable=True, comment='是否删除'),
            sa.Column('sys_create_datetime', sa.DateTime(), server_default=server_default_now(), nullable=True, comment='创建时间'),
            sa.Column('sys_update_datetime', sa.DateTime(), server_default=server_default_now(), nullable=True, comment='更新时间'),
            sa.Column('sys_creator_id', sa.String(length=21), nullable=True, comment='创建人ID'),
            sa.Column('sys_modifier_id', sa.String(length=21), nullable=True, comment='修改人ID'),
            sa.Column('sys_dept_id', sa.String(length=21), nullable=True, comment='部门ID'),
            sa.Column('workflow_id', sa.String(length=21), nullable=False, comment='流程定义ID'),
            sa.Column('version', sa.Integer(), nullable=False, comment='版本号'),
            sa.Column('flow_definition', sa.JSON(), nullable=True, comment='该版本流程定义'),
            sa.Column('form_code', sa.String(length=100), nullable=False, comment='该版本关联表单编码'),
            sa.Column('document_template_codes', sa.JSON(), nullable=True, comment='该版本文档模板编码列表'),
            sa.Column('description', sa.Text(), nullable=True, comment='版本说明'),
            sa.Column('published_by_id', sa.String(length=21), nullable=True, comment='发布人ID'),
            sa.Column('published_at', sa.DateTime(), nullable=True, comment='发布时间'),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index('ix_workflow_definition_version_workflow_id', 'workflow_definition_version', ['workflow_id'])
        op.create_index(
            'ix_workflow_definition_version_workflow_version',
            'workflow_definition_version',
            ['workflow_id', 'version'],
            unique=True,
        )

    _backfill_data(bind)


def _backfill_data(bind) -> None:
    """回填已发布流程与实例快照"""
    now = datetime.now()
    false_lit = sql_bool_literal(False)
    json_text = sql_json_text_cast('flow_definition_snapshot')
    workflows = bind.execute(text(
        f"""
        SELECT id, status, version, flow_definition, form_code, document_template_codes,
               published_version, sys_creator_id
        FROM workflow_definition
        WHERE is_deleted = {false_lit}
        """
    )).mappings().all()

    for wf in workflows:
        wf_id = wf['id']
        status = wf['status']
        old_version = wf['version'] or 1
        flow_def = _as_json(wf['flow_definition'])
        form_code = wf['form_code'] or ''
        doc_codes = _as_json(wf['document_template_codes']) or []

        if wf['published_version'] is not None:
            continue

        if status == 'published' and isinstance(flow_def, dict) and flow_def.get('nodes'):
            published_version = max(old_version - 1, 1)
            next_version = published_version + 1

            bind.execute(
                text(f"""
                    UPDATE workflow_definition
                    SET published_version = :published_version,
                        published_at = :published_at,
                        published_by_id = :published_by_id,
                        published_flow_definition = :published_flow_definition,
                        published_form_code = :published_form_code,
                        published_document_template_codes = :published_document_template_codes,
                        has_unpublished_changes = {false_lit},
                        version = :next_version
                    WHERE id = :wf_id
                """),
                {
                    'published_version': published_version,
                    'published_at': now,
                    'published_by_id': wf['sys_creator_id'],
                    'published_flow_definition': _json_bind(flow_def),
                    'published_form_code': form_code,
                    'published_document_template_codes': _json_bind(doc_codes),
                    'next_version': next_version,
                    'wf_id': wf_id,
                },
            )

            existing_version = bind.execute(
                text(f"""
                    SELECT id FROM workflow_definition_version
                    WHERE workflow_id = :wf_id AND version = :version AND is_deleted = {false_lit}
                """),
                {'wf_id': wf_id, 'version': published_version},
            ).first()
            if not existing_version:
                bind.execute(
                    text(f"""
                        INSERT INTO workflow_definition_version
                        (id, sort, is_deleted, sys_create_datetime, sys_update_datetime,
                         workflow_id, version, flow_definition, form_code,
                         document_template_codes, description, published_by_id, published_at)
                        VALUES
                        (:id, 0, {false_lit}, :now, :now,
                         :workflow_id, :version, :flow_definition, :form_code,
                         :document_template_codes, :description, :published_by_id, :published_at)
                    """),
                    {
                        'id': generate(size=21),
                        'now': now,
                        'workflow_id': wf_id,
                        'version': published_version,
                        'flow_definition': _json_bind(flow_def),
                        'form_code': form_code,
                        'document_template_codes': _json_bind(doc_codes),
                        'description': '系统迁移',
                        'published_by_id': wf['sys_creator_id'],
                        'published_at': now,
                    },
                )

            published_flow = flow_def
            published_docs = doc_codes
            published_ver = published_version
        else:
            published_flow = None
            published_docs = None
            published_ver = None

        instances = bind.execute(
            text(f"""
                SELECT id FROM workflow_instance
                WHERE workflow_id = :wf_id AND is_deleted = {false_lit}
                  AND (
                    flow_definition_snapshot IS NULL
                    OR {json_text} = 'null'
                    OR {json_text} = '{{}}'
                  )
            """),
            {'wf_id': wf_id},
        ).scalars().all()

        if status == 'published' and published_flow:
            for inst_id in instances:
                bind.execute(
                    text("""
                        UPDATE workflow_instance
                        SET workflow_version = :workflow_version,
                            flow_definition_snapshot = :flow_definition_snapshot,
                            document_template_codes_snapshot = :document_template_codes_snapshot
                        WHERE id = :inst_id
                    """),
                    {
                        'workflow_version': published_ver,
                        'flow_definition_snapshot': _json_bind(published_flow),
                        'document_template_codes_snapshot': _json_bind(published_docs or []),
                        'inst_id': inst_id,
                    },
                )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if 'workflow_definition_version' in inspector.get_table_names():
        op.drop_index('ix_workflow_definition_version_workflow_version', table_name='workflow_definition_version')
        op.drop_index('ix_workflow_definition_version_workflow_id', table_name='workflow_definition_version')
        op.drop_table('workflow_definition_version')

    inst_columns = {col['name'] for col in inspector.get_columns('workflow_instance')}
    for col in ('document_template_codes_snapshot', 'flow_definition_snapshot', 'workflow_version'):
        if col in inst_columns:
            op.drop_column('workflow_instance', col)

    wf_columns = {col['name'] for col in inspector.get_columns('workflow_definition')}
    for col in (
        'has_unpublished_changes',
        'published_document_template_codes',
        'published_form_code',
        'published_flow_definition',
        'published_by_id',
        'published_at',
        'published_version',
    ):
        if col in wf_columns:
            op.drop_column('workflow_definition', col)
