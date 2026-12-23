"""从自定义区块 templateHtml 中的 fd-field 收集可写字段（与前端 parseScriptTemplate 对齐）"""
from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from typing import Any, Optional, Set

SELF_CLOSING_TAGS = (
    'fd-field',
    'fd-col',
    'fd-tab-pane',
    'fd-collapse-item',
    'fd-step-pane',
    'fd-menu-item',
)

CONTAINER_FD_TYPES = frozenset(
    {
        'grid',
        'tabs',
        'zq-tabs',
        'collapse',
        'zq-collapse',
        'steps',
        'button-dropdown',
        'sub-table',
        'custom-block',
    }
)

LAYOUT_CHILD_TAGS = frozenset(
    {
        'fd-col',
        'fd-tab-pane',
        'fd-collapse-item',
        'fd-step-pane',
        'fd-menu-item',
        'div',
    }
)


def normalize_fd_self_closing(html: str) -> str:
    result = html or ''
    for tag in SELF_CLOSING_TAGS:
        result = re.sub(
            rf'<({tag})\b([^>]*?)/\s*>',
            rf'<\1\2></\1>',
            result,
            flags=re.IGNORECASE,
        )
    return result


def _parse_props(attrs: dict[str, str]) -> dict[str, Any]:
    raw = attrs.get('props')
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


def _is_virtual_field(attrs: dict[str, str]) -> bool:
    return bool(_parse_props(attrs).get('isVirtualField'))


class _TemplateTreeParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root: dict[str, Any] = {'tag': 'root', 'attrs': {}, 'children': []}
        self._stack: list[dict[str, Any]] = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        node = {
            'tag': tag.lower(),
            'attrs': {key: (value or '') for key, value in attrs},
            'children': [],
        }
        self._stack[-1]['children'].append(node)
        self._stack.append(node)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        for index in range(len(self._stack) - 1, 0, -1):
            if self._stack[index]['tag'] == tag:
                del self._stack[index:]
                return


def _parse_template_tree(template_html: str) -> dict[str, Any]:
    parser = _TemplateTreeParser()
    parser.feed(f'<div id="__fd_root__">{template_html}</div>')
    parser.close()
    for child in parser.root['children']:
        if child['tag'] == 'div' and child['attrs'].get('id') == '__fd_root__':
            return child
    return {'tag': 'div', 'attrs': {}, 'children': []}


def collect_fd_fields_from_template(
    template_html: str,
    *,
    table_type: str = 'main',
    sub_table_name: Optional[str] = None,
    type_filter: Optional[Set[str]] = None,
    any_table: bool = False,
) -> Set[str]:
    """收集 template 内 fd-field 对应的数据库字段名。

    :param type_filter: 若指定，仅收集 type 落在该集合内的字段
    :param any_table: 为 True 时忽略主/子表归属，收集全部匹配字段名
    """
    fields: Set[str] = set()
    trimmed = (template_html or '').strip()
    if not trimmed:
        return fields

    root = _parse_template_tree(normalize_fd_self_closing(trimmed))

    def add_field(field_name: str, in_sub_table: Optional[str]) -> None:
        if not field_name:
            return
        if any_table:
            fields.add(field_name)
            return
        if table_type == 'main' and in_sub_table is None:
            fields.add(field_name)
        elif table_type == 'sub' and in_sub_table == sub_table_name:
            fields.add(field_name)

    def walk(parent: dict[str, Any], in_sub_table: Optional[str]) -> None:
        for child in parent.get('children', []):
            tag = child.get('tag', '')
            if tag == 'fd-field':
                attrs = child.get('attrs', {})
                field_type = (attrs.get('type') or 'input').strip()
                field_name = (attrs.get('field') or '').strip()

                if field_type == 'sub-table' and field_name:
                    walk(child, field_name)
                    continue

                if field_type in CONTAINER_FD_TYPES:
                    walk(child, in_sub_table)
                    continue

                if field_name and not _is_virtual_field(attrs):
                    if type_filter is None or field_type in type_filter:
                        add_field(field_name, in_sub_table)
                continue

            if tag in LAYOUT_CHILD_TAGS:
                walk(child, in_sub_table)

    walk(root, None)
    return fields
