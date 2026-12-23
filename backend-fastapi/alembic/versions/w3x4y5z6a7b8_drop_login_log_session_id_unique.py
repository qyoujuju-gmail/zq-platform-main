"""drop core_login_log session_id unique constraint

Revision ID: w3x4y5z6a7b8
Revises: v2w3x4y5z6a7
Create Date: 2026-07-14 22:50:00.000000

SQL Server 对 UNIQUE 列中的 NULL 视为重复值（仅允许一条 NULL），
而登录日志写入时 session_id 通常为空，会导致第二次登录失败。
PostgreSQL / MySQL 允许多个 NULL，不受影响。
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from app.db_dialect import is_sqlserver
from sqlalchemy import text

revision: str = 'w3x4y5z6a7b8'
down_revision: Union[str, None] = 'v2w3x4y5z6a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _drop_session_id_unique() -> None:
    if is_sqlserver():
        op.execute(text("""
            DECLARE @name nvarchar(200);
            SELECT @name = kc.name
            FROM sys.key_constraints kc
            JOIN sys.index_columns ic
              ON ic.object_id = kc.parent_object_id AND ic.index_id = kc.unique_index_id
            JOIN sys.columns c
              ON c.object_id = ic.object_id AND c.column_id = ic.column_id
            WHERE kc.parent_object_id = OBJECT_ID('core_login_log')
              AND kc.type = 'UQ'
              AND c.name = 'session_id';
            IF @name IS NOT NULL
                EXEC('ALTER TABLE core_login_log DROP CONSTRAINT [' + @name + ']');
        """))
        return

    bind = op.get_bind()
    inspector = sa.inspect(bind)
    for uc in inspector.get_unique_constraints('core_login_log'):
        if uc.get('column_names') == ['session_id']:
            op.drop_constraint(uc['name'], 'core_login_log', type_='unique')
            return


def upgrade() -> None:
    _drop_session_id_unique()
    # 保留普通索引，便于按 session_id 查询（若不存在则创建）
    existing_indexes = {
        idx['name']
        for idx in sa.inspect(op.get_bind()).get_indexes('core_login_log')
    }
    if 'ix_core_login_log_session_id' not in existing_indexes:
        op.create_index(
            'ix_core_login_log_session_id',
            'core_login_log',
            ['session_id'],
            unique=False,
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    index_names = {idx['name'] for idx in inspector.get_indexes('core_login_log')}
    if 'ix_core_login_log_session_id' in index_names:
        op.drop_index('ix_core_login_log_session_id', table_name='core_login_log')

    op.create_unique_constraint(
        'uq_core_login_log_session_id',
        'core_login_log',
        ['session_id'],
    )
