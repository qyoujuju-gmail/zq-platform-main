#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""跨库导入建表：tableConfigs + build_create_table_ddl 单测"""
from core.database_manager.ddl_builder import build_create_table_ddl
from core.database_manager.sql_utils import split_sql_statements
from online_dev.form_manager.table_create_service import (
    FormTableCreateService,
    apply_rename_mappings_to_table_configs,
    extract_table_configs,
    is_table_schema_ready,
    validate_import_binding_coverage,
    validate_table_configs_for_create,
)


def _sample_main_config():
    return {
        'id': '1',
        'type': 'main',
        'tableName': 'demo_order',
        'alias': 'demo_order',
        'fields': [
            {
                'name': 'order_no',
                'type': 'varchar',
                'maxLength': 64,
                'comment': '订单号',
                'nullable': False,
                'isPrimaryKey': False,
            },
            {
                'name': 'amount',
                'type': 'decimal',
                'precision': 18,
                'scale': 2,
                'comment': '金额',
                'nullable': True,
                'isPrimaryKey': False,
            },
        ],
        'meta': {'dbName': 'default', 'dbType': 'postgresql', 'schema': 'public'},
    }


def test_extract_and_validate_table_configs():
    data = {'form_config': {'tableConfigs': [_sample_main_config()]}}
    configs = extract_table_configs(data)
    assert len(configs) == 1
    ok, reasons = validate_table_configs_for_create(configs)
    assert ok is True
    assert reasons == []
    assert is_table_schema_ready(configs) is True


def test_validate_rejects_empty_fields():
    bad = [{'type': 'main', 'tableName': 't1', 'fields': []}]
    ok, reasons = validate_table_configs_for_create(bad)
    assert ok is False
    assert any('t1' in r for r in reasons)


def test_apply_rename_mappings():
    configs = [_sample_main_config()]
    apply_rename_mappings_to_table_configs(
        configs,
        [{'original_name': 'demo_order', 'new_name': 'demo_order_copy', 'new_schema': 'app'}],
    )
    assert configs[0]['tableName'] == 'demo_order_copy'
    assert configs[0]['meta']['schema'] == 'app'


def test_build_create_table_ddl_cross_dialect():
    table = _sample_main_config()
    table.pop('type', None)
    table.pop('id', None)

    pg = build_create_table_ddl(table, db_type='postgresql', effective_schema='public')
    mysql = build_create_table_ddl(table, db_type='mysql', effective_schema='')
    mssql = build_create_table_ddl(table, db_type='sqlserver', effective_schema='dbo')
    oracle = build_create_table_ddl(table, db_type='oracle', effective_schema='APP')

    assert 'CREATE TABLE' in pg.create_sql
    assert 'TIMESTAMP' in pg.create_sql or 'timestamp' in pg.create_sql.lower()
    assert 'CREATE TABLE' in mysql.create_sql
    assert 'DATETIME' in mysql.create_sql or 'datetime' in mysql.create_sql.lower()
    assert 'NVARCHAR' in mssql.create_sql
    assert 'CREATE TABLE' in oracle.create_sql
    assert 'VARCHAR2' in oracle.create_sql


def test_build_create_table_ddl_skip_mode_index_checks_column_postgresql():
    table = _sample_main_config()
    table.pop('type', None)
    table.pop('id', None)

    result = build_create_table_ddl(
        table,
        db_type='postgresql',
        if_exists='skip',
        effective_schema='ems',
    )
    assert 'CREATE TABLE IF NOT EXISTS' in result.create_sql
    assert 'DO $$' in result.create_sql
    assert 'information_schema.columns' in result.create_sql
    assert "column_name = 'is_deleted'" in result.create_sql

    statements = split_sql_statements(result.create_sql)
    assert any('DO $$' in stmt for stmt in statements)


def test_ensure_target_database_exists_skips_when_present():
    class FakeDbService:
        async def get_databases(self):
            return [{'name': 'ems_import'}]

        async def create_database(self, name: str):
            raise AssertionError('should not create when exists')

    import asyncio

    asyncio.run(
        FormTableCreateService._ensure_target_database_exists(
            FakeDbService(),
            db_type='postgresql',
            database='ems_import',
            create_if_not_exists=True,
        )
    )


def test_split_sql_statements_oracle_plsql_block():
    sql = """
DECLARE
  v_count NUMBER;
BEGIN
  SELECT COUNT(*) INTO v_count FROM user_tables WHERE table_name = 'DEMO';
  IF v_count = 0 THEN
    EXECUTE IMMEDIATE 'CREATE TABLE demo (id VARCHAR2(36) PRIMARY KEY)';
  END IF;
END;
"""
    statements = split_sql_statements(sql)
    assert len(statements) == 1
    assert 'DECLARE' in statements[0]
    assert 'END' in statements[0]


def test_validate_import_binding_coverage():
    configs = [_sample_main_config()]
    ok, reasons = validate_import_binding_coverage(
        configs,
        'demo_order',
        [{'table_name': 'demo_order_line'}],
    )
    assert ok is False
    assert any('子表' in r for r in reasons)


def test_main_table_resolution_order():
    sub_first = [
        {
            'id': '2',
            'type': 'sub',
            'tableName': 'demo_order_line',
            'fields': [{'name': 'qty', 'type': 'int'}],
            'meta': {},
        },
        _sample_main_config(),
    ]
    prepared = FormTableCreateService._prepare_tables(sub_first)
    main_names = [t['tableName'] for t in prepared]
    assert 'demo_order' in main_names
    assert 'demo_order_line' in main_names
    fk_field = next(
        t for t in prepared if t['tableName'] == 'demo_order_line'
    )
    assert any(f['name'] == 'demo_order_id' for f in fk_field['fields'])


def test_prepare_tables_foreign_key_uses_renamed_main():
    from core.database_manager.ddl_builder import normalize_foreign_key_name

    configs = [
        {
            'id': '2',
            'type': 'sub',
            'tableName': 'demo_order_line',
            'fields': [{'name': 'qty', 'type': 'int'}],
            'meta': {},
        },
        _sample_main_config(),
    ]
    prepared = FormTableCreateService._prepare_tables(
        configs,
        rename_mappings=[
            {
                'original_name': 'demo_order',
                'new_name': 'demo_order_copy',
            },
        ],
    )
    sub_table = next(t for t in prepared if t['tableName'] == 'demo_order_line')
    expected_fk = normalize_foreign_key_name('demo_order_copy')
    assert sub_table.get('foreignKey') == expected_fk
    assert any(f['name'] == expected_fk for f in sub_table['fields'])


def test_split_sql_statements_sqlserver_begin_end():
    sql = """
IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'demo')
BEGIN
  CREATE TABLE [dbo].[demo] ([id] NVARCHAR(36) NOT NULL PRIMARY KEY);
END;
SELECT 1;
"""
    statements = split_sql_statements(sql)
    assert len(statements) == 2
    assert 'BEGIN' in statements[0]
    assert statements[1] == 'SELECT 1'
