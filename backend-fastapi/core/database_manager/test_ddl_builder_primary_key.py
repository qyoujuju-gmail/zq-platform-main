"""DDL 主键规范化测试"""
from core.database_manager.ddl_builder import (
    _generate_field_definition,
    business_fields_only,
    build_create_table_ddl,
    ensure_system_fields,
    preview_fields_for_frontend,
    sanitize_field_primary_key,
)


def test_sanitize_field_primary_key_only_id():
    assert sanitize_field_primary_key({'name': 'student_no', 'isPrimaryKey': True})['isPrimaryKey'] is False
    assert sanitize_field_primary_key({'name': 'id', 'isPrimaryKey': False})['isPrimaryKey'] is True


def test_ensure_system_fields_adds_id_and_clears_business_pk():
    fields = ensure_system_fields([
        {'name': 'student_no', 'type': 'varchar', 'maxLength': 32, 'comment': '学号', 'isPrimaryKey': True},
    ])
    names = [f['name'] for f in fields]
    assert names[0] == 'id'
    assert 'student_no' in names
    student = next(f for f in fields if f['name'] == 'student_no')
    assert student['isPrimaryKey'] is False
    id_field = next(f for f in fields if f['name'] == 'id')
    assert id_field['isPrimaryKey'] is True


def test_preview_fields_for_frontend_includes_system_fields():
    fields = preview_fields_for_frontend([
        {'name': 'username', 'type': 'varchar', 'maxLength': 50, 'comment': '用户名', 'nullable': False},
    ])
    names = [f['name'] for f in fields]
    assert names[0] == 'id'
    assert 'username' in names
    assert 'sys_create_datetime' in names
    assert 'sys_update_datetime' in names
    assert 'sort' in names
    id_field = next(f for f in fields if f['name'] == 'id')
    assert id_field['isPrimaryKey'] is True


def test_business_fields_only_excludes_system_columns():
    fields = business_fields_only(ensure_system_fields([
        {'name': 'title', 'type': 'varchar', 'maxLength': 100, 'comment': '标题'},
    ]))
    assert [f['name'] for f in fields] == ['title']
    assert all('isPrimaryKey' not in f for f in fields)


def test_generate_field_definition_skips_business_primary_key():
    sql = _generate_field_definition(
        {'name': 'code', 'type': 'varchar', 'maxLength': 50, 'isPrimaryKey': True},
        'postgresql',
    )
    assert 'PRIMARY KEY' not in sql


def test_build_create_table_ddl_single_primary_key():
    ddl = build_create_table_ddl(
        {
            'tableName': 'student',
            'fields': [
                {'name': 'student_no', 'type': 'varchar', 'maxLength': 32, 'comment': '学号', 'isPrimaryKey': True},
            ],
            'meta': {'schema': 'public'},
        },
        db_type='postgresql',
        if_exists='skip',
        effective_schema='public',
    )
    assert ddl.create_sql
    assert ddl.create_sql.count('PRIMARY KEY') == 1
    assert '"id"' in ddl.create_sql or 'id' in ddl.create_sql
