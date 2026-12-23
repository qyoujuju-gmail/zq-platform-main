"""drop nullable unique constraints on dept and user oauth columns

Revision ID: y5z6a7b8c9d0
Revises: x4y5z6a7b8c9
Create Date: 2026-07-15 00:15:00.000000

SQL Server 对 UNIQUE 列中的 NULL 视为重复值（仅允许一条 NULL）。
部门/用户的 OAuth 同步字段大多为空，unique=True 会导致 loaddata 与多用户写入失败。
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from app.db_dialect import is_sqlserver
from sqlalchemy import text

revision: str = 'y5z6a7b8c9d0'
down_revision: Union[str, None] = 'x4y5z6a7b8c9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (table, column, non-unique index name)
_COLUMNS: list[tuple[str, str, str]] = [
    ('core_dept', 'code', 'ix_core_dept_code'),
    ('core_dept', 'dingtalk_dept_id', 'ix_core_dept_dingtalk_dept_id'),
    ('core_dept', 'wecom_dept_id', 'ix_core_dept_wecom_dept_id'),
    ('core_dept', 'feishu_dept_id', 'ix_core_dept_feishu_dept_id'),
    ('core_user', 'gitee_id', 'ix_core_user_gitee_id'),
    ('core_user', 'github_id', 'ix_core_user_github_id'),
    ('core_user', 'qq_id', 'ix_core_user_qq_id'),
    ('core_user', 'google_id', 'ix_core_user_google_id'),
    ('core_user', 'wechat_unionid', 'ix_core_user_wechat_unionid'),
    ('core_user', 'microsoft_id', 'ix_core_user_microsoft_id'),
    ('core_user', 'dingtalk_unionid', 'ix_core_user_dingtalk_unionid'),
    ('core_user', 'dingtalk_userid', 'ix_core_user_dingtalk_userid'),
    ('core_user', 'feishu_union_id', 'ix_core_user_feishu_union_id'),
    ('core_user', 'feishu_userid', 'ix_core_user_feishu_userid'),
    ('core_user', 'wecom_userid', 'ix_core_user_wecom_userid'),
]


def _drop_unique_on_column(table: str, column: str) -> None:
    if is_sqlserver():
        op.execute(text(f"""
            DECLARE @name nvarchar(200);
            DECLARE cur CURSOR FOR
                SELECT kc.name
                FROM sys.key_constraints kc
                JOIN sys.index_columns ic
                  ON ic.object_id = kc.parent_object_id AND ic.index_id = kc.unique_index_id
                JOIN sys.columns c
                  ON c.object_id = ic.object_id AND c.column_id = ic.column_id
                WHERE kc.parent_object_id = OBJECT_ID('{table}')
                  AND kc.type = 'UQ'
                  AND c.name = '{column}';
            OPEN cur;
            FETCH NEXT FROM cur INTO @name;
            WHILE @@FETCH_STATUS = 0
            BEGIN
                EXEC('ALTER TABLE {table} DROP CONSTRAINT [' + @name + ']');
                FETCH NEXT FROM cur INTO @name;
            END
            CLOSE cur;
            DEALLOCATE cur;

            DECLARE @idx nvarchar(200);
            SELECT @idx = i.name
            FROM sys.indexes i
            JOIN sys.index_columns ic ON ic.object_id = i.object_id AND ic.index_id = i.index_id
            JOIN sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id
            WHERE i.object_id = OBJECT_ID('{table}')
              AND i.is_unique = 1
              AND i.is_primary_key = 0
              AND c.name = '{column}';
            IF @idx IS NOT NULL
                EXEC('DROP INDEX [' + @idx + '] ON {table}');
        """))
        return

    bind = op.get_bind()
    inspector = sa.inspect(bind)
    for uc in inspector.get_unique_constraints(table):
        if uc.get('column_names') == [column]:
            op.drop_constraint(uc['name'], table, type_='unique')
            return
    for idx in inspector.get_indexes(table):
        if idx.get('column_names') == [column] and idx.get('unique'):
            op.drop_index(idx['name'], table_name=table)
            return


def _ensure_non_unique_index(table: str, column: str, index_name: str) -> None:
    existing = {idx['name'] for idx in sa.inspect(op.get_bind()).get_indexes(table)}
    if index_name not in existing:
        op.create_index(index_name, table, [column], unique=False)


def upgrade() -> None:
    for table, column, index_name in _COLUMNS:
        _drop_unique_on_column(table, column)
        _ensure_non_unique_index(table, column, index_name)


def downgrade() -> None:
    for table, column, index_name in _COLUMNS:
        bind = op.get_bind()
        inspector = sa.inspect(bind)
        index_names = {idx['name'] for idx in inspector.get_indexes(table)}
        if index_name in index_names:
            op.drop_index(index_name, table_name=table)
        op.create_index(f'uq_{table}_{column}', table, [column], unique=True)
