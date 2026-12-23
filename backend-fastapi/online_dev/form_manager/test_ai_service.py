"""FormAIService 辅助函数单元测试"""
from online_dev.form_manager.ai_service import (
    _append_missing_sub_tables,
    _collect_sub_table_fields,
    _convert_grid_layout_to_grid,
    _dedupe_sub_tables,
    _ensure_foreign_key_field,
    _merge_table_meta,
    _normalize_form_item_tree,
    _normalize_form_items_for_designer,
    _strip_foreign_key_from_fields,
)
from core.database_manager.ddl_builder import (
    business_fields_only,
    normalize_foreign_key_name,
    sanitize_field_comment,
)


def test_normalize_foreign_key_name():
    assert normalize_foreign_key_name('purchase_apply') == 'purchase_apply_id'


def test_sanitize_field_comment_removes_meta_terms():
    assert sanitize_field_comment('学号，主键', fallback='学号') == '学号'
    assert sanitize_field_comment('商品编码(外键)', fallback='商品编码') == '商品编码'


def test_ensure_foreign_key_field_uses_main_table_id():
    table = {
        'type': 'sub',
        'tableName': 'purchase_detail',
        'foreignKey': 'custom_fk',
        'fields': [
            {'name': 'purchase_apply_id', 'type': 'varchar', 'comment': '外键'},
            {'name': 'item_name', 'type': 'varchar', 'comment': '品名'},
        ],
    }
    _ensure_foreign_key_field(table, 'purchase_apply')

    field_names = [f['name'] for f in table['fields']]
    assert field_names == ['item_name', 'purchase_apply_id']
    assert table['foreignKey'] == 'purchase_apply_id'
    fk_field = table['fields'][-1]
    assert fk_field['comment'] == ''


def test_business_fields_only_excludes_foreign_key():
    fields = business_fields_only(
        [
            {'name': 'purchase_apply_id', 'type': 'varchar', 'comment': '外键'},
            {'name': 'item_name', 'type': 'varchar', 'comment': '品名'},
        ],
        foreign_key='purchase_apply_id',
    )
    assert [f['name'] for f in fields] == ['item_name']


def test_strip_foreign_key_from_fields():
    fields = _strip_foreign_key_from_fields(
        [
            {'name': 'purchase_apply_id', 'type': 'varchar'},
            {'name': 'item_name', 'type': 'varchar'},
        ],
        'purchase_apply_id',
    )
    assert [f['name'] for f in fields] == ['item_name']


def test_ensure_foreign_key_field_adds_missing_column():
    table = {
        'type': 'sub',
        'tableName': 'purchase_detail',
        'fields': [
            {'name': 'item_name', 'type': 'varchar', 'comment': '品名'},
        ],
    }
    _ensure_foreign_key_field(table, 'purchase_apply')

    field_names = [f['name'] for f in table['fields']]
    assert 'purchase_apply_id' in field_names
    assert table['foreignKey'] == 'purchase_apply_id'


def test_ensure_foreign_key_field_skips_existing():
    table = {
        'type': 'sub',
        'foreignKey': 'purchase_apply_id',
        'fields': [
            {'name': 'purchase_apply_id', 'type': 'varchar'},
            {'name': 'item_name', 'type': 'varchar'},
        ],
    }
    _ensure_foreign_key_field(table, 'purchase_apply')
    assert len(table['fields']) == 2


def test_merge_table_meta():
    table = {'meta': {}}
    _merge_table_meta(
        table,
        db_connection='default',
        db_type='postgresql',
        database='mydb',
        schema_name='public',
    )
    assert table['meta']['dbName'] == 'default'
    assert table['meta']['dbType'] == 'postgresql'
    assert table['meta']['database'] == 'mydb'
    assert table['meta']['schema'] == 'public'


def test_normalize_form_item_tree_sets_props_required():
    items = [
        {
            'type': 'input',
            'field': 'title',
            'props': {},
            'rules': [{'required': True, 'message': '必填'}],
            'children': [
                {
                    'type': 'input',
                    'field': 'sub',
                    'props': {},
                    'rules': [{'required': True}],
                },
            ],
        },
    ]
    _normalize_form_item_tree(items)
    assert items[0]['props']['required'] is True
    assert items[0]['children'][0]['props']['required'] is True


def test_convert_grid_layout_to_grid_double_column():
    items = [
        {
            'id': 'grid1',
            'type': 'grid-layout',
            'props': {'columns': 2, 'gap': 16},
            'children': [
                {'id': 'f1', 'type': 'input', 'field': 'name', 'colSpan': 12},
                {'id': 'f2', 'type': 'input', 'field': 'code', 'colSpan': 12},
                {'id': 'f3', 'type': 'textarea', 'field': 'remark', 'colSpan': 24},
            ],
        },
    ]
    normalized = _normalize_form_items_for_designer(items)

    assert len(normalized) == 2
    assert normalized[0]['type'] == 'grid'
    assert len(normalized[0]['columns']) == 2
    assert normalized[0]['columns'][0]['children'][0]['field'] == 'name'
    assert normalized[0]['columns'][1]['children'][0]['field'] == 'code'
    assert normalized[1]['type'] == 'textarea'
    assert 'colSpan' not in normalized[1]


def test_convert_flat_colspan_triple_column():
    items = [
        {'id': 'f1', 'type': 'input', 'field': 'a', 'label': 'A', 'colSpan': 8},
        {'id': 'f2', 'type': 'input', 'field': 'b', 'label': 'B', 'colSpan': 8},
        {'id': 'f3', 'type': 'input', 'field': 'c', 'label': 'C', 'colSpan': 8},
        {'id': 'f4', 'type': 'textarea', 'field': 'remark', 'label': '备注', 'colSpan': 24},
    ]
    normalized = _normalize_form_items_for_designer(items)

    assert len(normalized) == 2
    assert normalized[0]['type'] == 'grid'
    assert len(normalized[0]['columns']) == 3
    assert all(col['span'] == 8 for col in normalized[0]['columns'])
    assert normalized[0]['columns'][0]['children'][0]['field'] == 'a'
    assert normalized[0]['columns'][1]['children'][0]['field'] == 'b'
    assert normalized[0]['columns'][2]['children'][0]['field'] == 'c'
    assert normalized[1]['type'] == 'textarea'
    assert 'colSpan' not in normalized[1]


def test_convert_grid_layout_passthrough_non_grid():
    item = {'id': 'sub1', 'type': 'sub-table', 'children': []}
    result = _convert_grid_layout_to_grid(item)
    assert result == [item]


def test_collect_sub_table_fields_recursive():
    items = [
        {
            'type': 'grid',
            'columns': [
                {
                    'span': 24,
                    'children': [
                        {
                            'type': 'sub-table',
                            'field': 'order_detail',
                            'children': [],
                        },
                    ],
                },
            ],
        },
        {'type': 'sub-table', 'field': 'order_detail', 'children': []},
    ]
    assert _collect_sub_table_fields(items) == {'order_detail'}


def test_dedupe_sub_tables_keeps_first():
    items = [
        {
            'type': 'grid',
            'columns': [
                {
                    'span': 24,
                    'children': [
                        {
                            'type': 'sub-table',
                            'field': 'order_detail',
                            'label': '明细',
                            'children': [{'type': 'input', 'field': 'name'}],
                        },
                    ],
                },
            ],
        },
        {
            'type': 'sub-table',
            'field': 'order_detail',
            'label': '重复明细',
            'children': [],
        },
    ]
    _dedupe_sub_tables(items)
    assert len(items) == 1
    assert items[0]['type'] == 'grid'
    nested = items[0]['columns'][0]['children'][0]
    assert nested['label'] == '明细'


def test_normalize_form_items_dedupes_nested_sub_table():
    items = [
        {
            'type': 'grid',
            'columns': [
                {
                    'span': 24,
                    'children': [
                        {
                            'type': 'sub-table',
                            'field': 'order_detail',
                            'children': [],
                        },
                    ],
                },
            ],
        },
        {
            'type': 'sub-table',
            'field': 'order_detail',
            'children': [],
        },
    ]
    normalized = _normalize_form_items_for_designer(items)
    assert _collect_sub_table_fields(normalized) == {'order_detail'}
    assert len([item for item in normalized if item.get('type') == 'sub-table']) == 0
    assert normalized[0]['type'] == 'grid'


def test_append_missing_sub_tables_skips_existing_nested():
    items = [
        {
            'type': 'grid',
            'columns': [
                {
                    'span': 24,
                    'children': [
                        {
                            'type': 'sub-table',
                            'field': 'order_detail',
                            'children': [{'type': 'input', 'field': 'name'}],
                        },
                    ],
                },
            ],
        },
    ]
    table_configs = [
        {
            'type': 'sub',
            'tableName': 'order_detail',
            'alias': '订单明细',
            'fields': [
                {'name': 'name', 'type': 'varchar', 'comment': '名称'},
            ],
        },
    ]
    _append_missing_sub_tables(items, table_configs)
    assert len(items) == 1
    assert items[0]['type'] == 'grid'
