"""TextToFormUINode 归一化逻辑单元测试"""
from ai_platform.nodes.builtin.text_to_form_ui_node import TextToFormUINode


def _normalize_items(items):
    node = TextToFormUINode()
    node._normalize_form_items(items)
    return items


def test_normalize_zq_tabs_moves_orphan_children_to_first_tab():
    items = [
        {
            'type': 'zq-tabs',
            'label': '',
            'props': {},
            'children': [
                {'type': 'input', 'field': 'name', 'label': '姓名', 'props': {}},
            ],
        },
    ]
    _normalize_items(items)
    zq_tabs = items[0]
    assert zq_tabs['type'] == 'zq-tabs'
    assert 'children' not in zq_tabs
    assert len(zq_tabs['items']) == 1
    assert zq_tabs['items'][0]['label'] == '页签1'
    assert zq_tabs['items'][0]['name'] == '1'
    assert zq_tabs['items'][0]['icon'] == ''
    assert zq_tabs['items'][0]['children'][0]['field'] == 'name'
    assert zq_tabs['props']['vertical'] is False
    assert zq_tabs['props']['width'] == 'fit-content'


def test_normalize_zq_tabs_fills_tab_defaults_and_icon_prefix():
    items = [
        {
            'type': 'zq-tabs',
            'label': '',
            'props': {'vertical': True, 'width': '240px', 'tabPosition': 'left'},
            'items': [
                {
                    'title': '基本信息',
                    'icon': 'user',
                    'children': [],
                },
                {
                    'label': '明细',
                    'name': 'detail',
                    'children': [],
                },
            ],
        },
    ]
    _normalize_items(items)
    tabs = items[0]['items']
    assert tabs[0]['label'] == '基本信息'
    assert tabs[0]['name'] == '1'
    assert tabs[0]['icon'] == 'lucide:user'
    assert tabs[1]['name'] == 'detail'
    assert 'title' not in tabs[0]
    assert 'tabPosition' not in items[0]['props']


def test_normalize_zq_tabs_keeps_existing_tab_children():
    items = [
        {
            'type': 'zq-tabs',
            'label': '',
            'props': {},
            'items': [
                {
                    'label': '基本信息',
                    'name': 'basic',
                    'icon': 'lucide:file-text',
                    'children': [
                        {'type': 'input', 'field': 'title', 'label': '标题', 'props': {}},
                    ],
                },
            ],
            'children': [
                {'type': 'input', 'field': 'code', 'label': '编码', 'props': {}},
            ],
        },
    ]
    _normalize_items(items)
    children = items[0]['items'][0]['children']
    assert [child['field'] for child in children] == ['title', 'code']
