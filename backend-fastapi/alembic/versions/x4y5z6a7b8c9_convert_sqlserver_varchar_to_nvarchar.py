"""convert sqlserver varchar columns to nvarchar for unicode

Revision ID: x4y5z6a7b8c9
Revises: w3x4y5z6a7b8
Create Date: 2026-07-14 23:00:00.000000

Alembic 初始迁移在 SQL Server 上创建了 VARCHAR / TEXT 列，无法存储中文（显示为 ?）。
本迁移将所有非 Unicode 字符列改为 NVARCHAR / NCHAR / NVARCHAR(MAX)。

注意：已写入的 ? 无法自动恢复，迁移后请重新执行 loaddata。
"""
from __future__ import annotations

from typing import List, Optional, Sequence, Union

from alembic import op
from app.db_dialect import is_sqlserver
from sqlalchemy import text

revision: str = 'x4y5z6a7b8c9'
down_revision: Union[str, None] = 'w3x4y5z6a7b8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


class ForeignKeyDef:
    def __init__(
        self,
        name: str,
        parent_schema: str,
        parent_table: str,
        referenced_schema: str,
        referenced_table: str,
        on_delete: str,
        on_update: str,
    ) -> None:
        self.name = name
        self.parent_schema = parent_schema
        self.parent_table = parent_table
        self.referenced_schema = referenced_schema
        self.referenced_table = referenced_table
        self.on_delete = on_delete
        self.on_update = on_update
        self.parent_columns: List[str] = []
        self.referenced_columns: List[str] = []


class IndexDef:
    def __init__(
        self,
        name: str,
        is_unique: bool,
        is_primary_key: bool,
        is_unique_constraint: bool,
        filter_definition: Optional[str],
    ) -> None:
        self.name = name
        self.is_unique = is_unique
        self.is_primary_key = is_primary_key
        self.is_unique_constraint = is_unique_constraint
        self.filter_definition = filter_definition
        self.key_columns: List[tuple[str, bool]] = []
        self.include_columns: List[str] = []


def _quote_ident(name: str) -> str:
    return f"[{name.replace(']', ']]')}]"


def _qualified_table(schema: str, table: str) -> str:
    return f"{_quote_ident(schema)}.{_quote_ident(table)}"


def _target_type(type_name: str, max_length: int) -> str:
    if type_name == 'text':
        return 'NVARCHAR(MAX)'
    if type_name == 'varchar':
        return 'NVARCHAR(MAX)' if max_length == -1 else f'NVARCHAR({max_length})'
    if type_name == 'char':
        return f'NCHAR({max_length})'
    raise ValueError(f'unsupported type: {type_name}')


def _fetch_legacy_columns(bind) -> list[dict]:
    rows = bind.execute(text("""
        SELECT
            s.name AS schema_name,
            t.name AS table_name,
            c.name AS column_name,
            ty.name AS type_name,
            c.max_length,
            c.is_nullable
        FROM sys.tables t
        INNER JOIN sys.schemas s ON s.schema_id = t.schema_id
        INNER JOIN sys.columns c ON c.object_id = t.object_id
        INNER JOIN sys.types ty ON c.user_type_id = ty.user_type_id
        WHERE t.is_ms_shipped = 0
          AND ty.name IN ('varchar', 'char', 'text')
        ORDER BY s.name, t.name, c.column_id
    """)).mappings().all()
    return [dict(row) for row in rows]


def _group_columns_by_table(columns: list[dict]) -> dict[tuple[str, str], list[dict]]:
    grouped: dict[tuple[str, str], list[dict]] = {}
    for col in columns:
        key = (col['schema_name'], col['table_name'])
        grouped.setdefault(key, []).append(col)
    return grouped


def _fetch_all_foreign_keys(bind) -> list[ForeignKeyDef]:
    rows = bind.execute(text("""
        SELECT
            fk.name AS fk_name,
            sch_p.name AS parent_schema,
            tp.name AS parent_table,
            sch_r.name AS referenced_schema,
            tr.name AS referenced_table,
            cp.name AS parent_column,
            cr.name AS referenced_column,
            fkc.constraint_column_id,
            fk.delete_referential_action_desc,
            fk.update_referential_action_desc
        FROM sys.foreign_keys fk
        INNER JOIN sys.foreign_key_columns fkc ON fkc.constraint_object_id = fk.object_id
        INNER JOIN sys.tables tp ON tp.object_id = fk.parent_object_id
        INNER JOIN sys.schemas sch_p ON sch_p.schema_id = tp.schema_id
        INNER JOIN sys.tables tr ON tr.object_id = fk.referenced_object_id
        INNER JOIN sys.schemas sch_r ON sch_r.schema_id = tr.schema_id
        INNER JOIN sys.columns cp
            ON cp.object_id = fkc.parent_object_id AND cp.column_id = fkc.parent_column_id
        INNER JOIN sys.columns cr
            ON cr.object_id = fkc.referenced_object_id AND cr.column_id = fkc.referenced_column_id
        ORDER BY fk.name, fkc.constraint_column_id
    """)).mappings().all()

    foreign_keys: dict[str, ForeignKeyDef] = {}
    for row in rows:
        fk = foreign_keys.get(row['fk_name'])
        if fk is None:
            fk = ForeignKeyDef(
                name=row['fk_name'],
                parent_schema=row['parent_schema'],
                parent_table=row['parent_table'],
                referenced_schema=row['referenced_schema'],
                referenced_table=row['referenced_table'],
                on_delete=row['delete_referential_action_desc'],
                on_update=row['update_referential_action_desc'],
            )
            foreign_keys[row['fk_name']] = fk
        fk.parent_columns.append(row['parent_column'])
        fk.referenced_columns.append(row['referenced_column'])
    return list(foreign_keys.values())


def _fk_action_clause(action: str, keyword: str) -> str:
    if not action or action in ('NO_ACTION', 'NO ACTION'):
        return ''
    normalized = action.replace('_', ' ')
    return f" {keyword} {normalized}"


def _drop_foreign_key(bind, fk: ForeignKeyDef) -> None:
    bind.execute(
        text(
            f"ALTER TABLE {_qualified_table(fk.parent_schema, fk.parent_table)} "
            f"DROP CONSTRAINT {_quote_ident(fk.name)}"
        )
    )


def _create_foreign_key(bind, fk: ForeignKeyDef) -> None:
    parent_cols = ', '.join(_quote_ident(c) for c in fk.parent_columns)
    ref_cols = ', '.join(_quote_ident(c) for c in fk.referenced_columns)
    on_delete = _fk_action_clause(fk.on_delete, 'ON DELETE')
    on_update = _fk_action_clause(fk.on_update, 'ON UPDATE')
    bind.execute(
        text(
            f"ALTER TABLE {_qualified_table(fk.parent_schema, fk.parent_table)} "
            f"ADD CONSTRAINT {_quote_ident(fk.name)} FOREIGN KEY ({parent_cols}) "
            f"REFERENCES {_qualified_table(fk.referenced_schema, fk.referenced_table)} ({ref_cols})"
            f"{on_delete}{on_update}"
        )
    )


def _fetch_index_defs(bind, schema: str, table: str) -> dict[str, IndexDef]:
    rows = bind.execute(
        text("""
            SELECT
                i.name AS index_name,
                i.is_unique,
                i.is_primary_key,
                i.is_unique_constraint,
                i.filter_definition,
                c.name AS column_name,
                ic.is_descending_key,
                ic.is_included_column,
                ic.key_ordinal
            FROM sys.indexes i
            INNER JOIN sys.index_columns ic
                ON ic.object_id = i.object_id AND ic.index_id = i.index_id
            INNER JOIN sys.columns c
                ON c.object_id = ic.object_id AND c.column_id = ic.column_id
            INNER JOIN sys.tables t ON t.object_id = i.object_id
            INNER JOIN sys.schemas s ON s.schema_id = t.schema_id
            WHERE s.name = :schema_name
              AND t.name = :table_name
              AND i.type > 0
            ORDER BY i.name, ic.is_included_column, ic.key_ordinal
        """),
        {'schema_name': schema, 'table_name': table},
    ).mappings().all()

    indexes: dict[str, IndexDef] = {}
    for row in rows:
        idx = indexes.get(row['index_name'])
        if idx is None:
            idx = IndexDef(
                name=row['index_name'],
                is_unique=bool(row['is_unique']),
                is_primary_key=bool(row['is_primary_key']),
                is_unique_constraint=bool(row['is_unique_constraint']),
                filter_definition=row['filter_definition'],
            )
            indexes[row['index_name']] = idx
        if row['is_included_column']:
            idx.include_columns.append(row['column_name'])
        else:
            idx.key_columns.append((row['column_name'], bool(row['is_descending_key'])))
    return indexes


def _index_touches_columns(index: IndexDef, columns: set[str]) -> bool:
    names = {name for name, _ in index.key_columns} | set(index.include_columns)
    return bool(names & columns)


def _drop_index(bind, schema: str, table: str, index: IndexDef) -> None:
    qualified = _qualified_table(schema, table)
    name = _quote_ident(index.name)
    if index.is_primary_key:
        bind.execute(text(f"ALTER TABLE {qualified} DROP CONSTRAINT {name}"))
    elif index.is_unique_constraint:
        bind.execute(text(f"ALTER TABLE {qualified} DROP CONSTRAINT {name}"))
    else:
        bind.execute(text(f"DROP INDEX {name} ON {qualified}"))


def _create_index(bind, schema: str, table: str, index: IndexDef) -> None:
    qualified = _qualified_table(schema, table)
    key_sql = ', '.join(
        f"{_quote_ident(name)}{' DESC' if desc else ''}"
        for name, desc in index.key_columns
    )
    include_sql = ''
    if index.include_columns:
        include_sql = ' INCLUDE (' + ', '.join(_quote_ident(c) for c in index.include_columns) + ')'
    filter_sql = ''
    if index.filter_definition:
        filter_sql = f" WHERE {index.filter_definition}"

    if index.is_primary_key:
        bind.execute(text(f"ALTER TABLE {qualified} ADD CONSTRAINT {_quote_ident(index.name)} PRIMARY KEY ({key_sql})"))
        return

    unique_sql = 'UNIQUE ' if index.is_unique else ''
    bind.execute(
        text(
            f"CREATE {unique_sql}INDEX {_quote_ident(index.name)} ON {qualified} "
            f"({key_sql}){include_sql}{filter_sql}"
        )
    )


def _drop_default_constraint(bind, schema: str, table: str, column: str) -> None:
    row = bind.execute(
        text("""
            SELECT dc.name AS constraint_name
            FROM sys.default_constraints dc
            INNER JOIN sys.columns c ON c.default_object_id = dc.object_id
            INNER JOIN sys.tables t ON t.object_id = c.object_id
            INNER JOIN sys.schemas s ON s.schema_id = t.schema_id
            WHERE t.name = :table_name
              AND s.name = :schema_name
              AND c.name = :column_name
        """),
        {
            'table_name': table,
            'schema_name': schema,
            'column_name': column,
        },
    ).first()
    if row and row.constraint_name:
        bind.execute(
            text(
                f"ALTER TABLE {_qualified_table(schema, table)} "
                f"DROP CONSTRAINT {_quote_ident(row.constraint_name)}"
            )
        )


def upgrade() -> None:
    if not is_sqlserver():
        return

    bind = op.get_bind()
    foreign_keys = _fetch_all_foreign_keys(bind)
    for fk in foreign_keys:
        _drop_foreign_key(bind, fk)

    grouped = _group_columns_by_table(_fetch_legacy_columns(bind))
    saved_indexes: list[tuple[str, str, IndexDef]] = []

    for (schema, table), columns in grouped.items():
        target_names = {col['column_name'] for col in columns}
        all_indexes = _fetch_index_defs(bind, schema, table)
        affected = {
            name: idx
            for name, idx in all_indexes.items()
            if _index_touches_columns(idx, target_names)
        }

        for index in affected.values():
            _drop_index(bind, schema, table, index)
            saved_indexes.append((schema, table, index))

        for col in columns:
            _drop_default_constraint(bind, schema, table, col['column_name'])
            nullable = 'NULL' if col['is_nullable'] else 'NOT NULL'
            new_type = _target_type(col['type_name'], int(col['max_length']))
            bind.execute(
                text(
                    f"ALTER TABLE {_qualified_table(schema, table)} "
                    f"ALTER COLUMN {_quote_ident(col['column_name'])} {new_type} {nullable}"
                )
            )

    for schema, table, index in saved_indexes:
        _create_index(bind, schema, table, index)

    for fk in foreign_keys:
        _create_foreign_key(bind, fk)


def downgrade() -> None:
    # 不回退：VARCHAR 会导致中文再次损坏
    pass
