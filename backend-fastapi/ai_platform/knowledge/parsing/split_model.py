"""
标题树分段模型（参考  split_model.py）
"""
import re
from typing import Dict, List, Optional, Pattern, Union

import jieba

PatternType = Union[str, Pattern]


def smart_split_paragraph(content: str, limit: int) -> List[str]:
    if len(content) <= limit:
        return [content]
    result = []
    start = 0
    while start < len(content):
        end = start + limit
        if end >= len(content):
            result.append(content[start:])
            break
        best_split = end
        split_chars = ['。', '.', '!', '!', '?', '?']
        for i in range(end - 1, start + limit // 2, -1):
            if content[i] in split_chars:
                best_split = i + 1
                break
        result.append(content[start:best_split])
        start = best_split
    return [text for text in result if text.strip()]


def _mask_code_blocks(text: str) -> str:
    result = list(text)
    for match in re.finditer(r'```[^\n]*\n.*?```', text, re.DOTALL):
        start, end = match.start(), match.end()
        try:
            inner_start = text.index('\n', start) + 1
            closing_fence_start = text.rindex('```', start, end)
        except ValueError:
            continue
        for i in range(inner_start, closing_fence_start):
            if result[i] != '\n':
                result[i] = ' '
    return ''.join(result)


def _re_findall(pattern: PatternType, text: str) -> List[str]:
    if pattern is None:
        return []
    if isinstance(pattern, str) and (not pattern or not pattern.strip()):
        return []
    try:
        result = re.findall(pattern, text, flags=0)
    except re.error:
        return []
    flat = []
    for row in result:
        flat.extend(row if isinstance(row, tuple) else [row])
    return [r for r in flat if r]


def _to_tree_obj(content, state='title'):
    return {'content': content, 'state': state}


def _filter_special_char(content: str) -> str:
    replace_map = {
        re.compile(r'\n+'): '\n',
        re.compile(r' +'): ' ',
        re.compile(r'#+'): '',
        re.compile(r'\t+'): '',
    }
    for key, value in replace_map.items():
        content = re.sub(key, value, content)
    return content


def _parse_level(text, pattern: PatternType):
    masked_text = _mask_code_blocks(text)
    level_content_list = [
        _to_tree_obj(r[0:255])
        for r in _re_findall(pattern, masked_text) if r
    ]
    filtered = [
        item for item in level_content_list
        if item['content'].strip(' ') and item['content'].replace('#', '').strip(' ')
    ]
    return filtered


def _parse_title_level(text, patterns: List[PatternType], index: int):
    if index >= len(patterns):
        return []
    result = _parse_level(text, patterns[index])
    if len(result) == 0 and len(patterns) > index:
        return _parse_title_level(text, patterns, index + 1)
    return result


def _safe_index(text: str, sub: str, start: int = 0, default: int = -1) -> int:
    if not sub:
        return default
    try:
        return text.index(sub, start)
    except ValueError:
        stripped_sub = sub.lstrip()
        if stripped_sub != sub:
            try:
                return text.index(stripped_sub, start)
            except ValueError:
                pass
        return default


def _get_level_block(text, level_content_list, level_content_index, cursor):
    start_content = level_content_list[level_content_index].get('content')
    next_content = (
        level_content_list[level_content_index + 1].get('content')
        if level_content_index + 1 < len(level_content_list) else None
    )
    start_index = _safe_index(text, start_content, cursor)
    if start_index < 0:
        return '', cursor
    if next_content is not None:
        end_index = _safe_index(text, next_content, start_index + 1)
        if end_index < 0:
            end_index = len(text)
    else:
        end_index = len(text)
    return text[start_index + len(start_content):end_index], end_index


def _to_flat_obj(parent_chain, content: str, state: str):
    return {'parent_chain': parent_chain, 'level': len(parent_chain), 'content': content, 'state': state}


def _flat(tree_data_list, parent_chain, result):
    for tree_data in tree_data_list:
        p = parent_chain.copy()
        p.append(tree_data)
        result.append(_to_flat_obj(parent_chain, tree_data['content'], tree_data['state']))
        children = tree_data.get('children')
        if children:
            _flat(children, p, result)
    return result


def _result_tree_to_paragraph(result_tree, result, parent_chain, with_filter: bool):
    for item in result_tree:
        if item.get('state') == 'block':
            result.append({
                'title': ' '.join(parent_chain),
                'content': _filter_special_char(item.get('content')) if with_filter else item.get('content'),
            })
        children = item.get('children')
        if children:
            _result_tree_to_paragraph(children, result, [*parent_chain, item.get('content', '')], with_filter)
    return result


DEFAULT_MD_PATTERNS = [
    re.compile(r'(?<=^)# .*|(?<=\n)# .*'),
    re.compile(r'(?<=\n)(?<!#)## (?!#).*|(?<=^)(?<!#)## (?!#).*'),
    re.compile(r'(?<=\n)(?<!#)### (?!#).*|(?<=^)(?<!#)### (?!#).*'),
    re.compile(r'(?<=\n)(?<!#)#### (?!#).*|(?<=^)(?<!#)#### (?!#).*'),
    re.compile(r'(?<=\n)(?<!#)##### (?!#).*|(?<=^)(?<!#)##### (?!#).*'),
    re.compile(r'(?<=\n)(?<!#)###### (?!#).*|(?<=^)(?<!#)###### (?!#).*'),
]

DEFAULT_PATTERNS = [re.compile(r'(?<!\n)\n\n+')]


class SplitModel:
    def __init__(self, content_level_pattern, with_filter=True, limit=100000):
        self.content_level_pattern = content_level_pattern
        self.with_filter = with_filter
        limit = int(limit) if limit is not None else 100000
        self.limit = max(50, min(limit, 100000))

    def parse_to_tree(self, text: str, index=0):
        level_content_list = _parse_title_level(text, self.content_level_pattern, index)
        if len(level_content_list) == 0:
            return [_to_tree_obj(row, 'block') for row in smart_split_paragraph(text, limit=self.limit)]
        if index == 0 and level_content_list:
            first = level_content_list[0]['content'].lstrip()
            if first and _safe_index(text.lstrip(), first, 0, 0) != 0:
                level_content_list.insert(0, _to_tree_obj(''))
        cursor = 0
        level_title_content_list = [item for item in level_content_list if item.get('state') == 'title']
        for i in range(len(level_title_content_list)):
            start_content = level_title_content_list[i].get('content')
            start_idx = _safe_index(text, start_content, cursor)
            if start_idx < 0:
                continue
            if cursor < start_idx:
                for row in smart_split_paragraph(text[cursor:start_idx], limit=self.limit):
                    level_content_list.insert(0, _to_tree_obj(row, 'block'))
            block, cursor = _get_level_block(text, level_title_content_list, i, cursor)
            if len(block) == 0:
                continue
            children = self.parse_to_tree(text=block, index=index + 1)
            level_title_content_list[i]['children'] = children
            if children:
                first_child_idx = _safe_index(
                    block.lstrip(), children[0]['content'].lstrip(), 0, 0,
                )
                if first_child_idx != 0:
                    inner = self.parse_to_tree(block[:first_child_idx], index + 1)
                    level_title_content_list[i]['children'].extend(inner)
        return level_content_list

    def parse(self, text: str) -> List[Dict]:
        text = text.replace('\r\n', '\n').replace('\r', '\n').replace('\0', '')
        result_tree = self.parse_to_tree(text, 0)
        result = _result_tree_to_paragraph(result_tree, [], [], self.with_filter)
        title_list = list({row.get('title') for row in result})
        cleaned = []
        for row in result:
            item = self._post_reset_paragraph(row, title_list)
            if item.get('content') and len(item.get('content', '').strip()) > 0:
                cleaned.append(item)
        return cleaned

    def _post_reset_paragraph(self, paragraph: Dict, title_list: List[str]) -> Dict:
        result = self._content_is_null(paragraph, title_list)
        title = result.get('title', '')
        for ch in ['#', '\n', '\r']:
            title = title.replace(ch, '')
        result['title'] = title
        if 'title' in result and len(result.get('title', '')) > 255:
            t = result['title']
            result = {**result, 'title': t[:255], 'content': t[255:] + result.get('content', '')}
        return result

    @staticmethod
    def _content_is_null(paragraph: Dict, title_list: List[str]) -> Dict:
        title = paragraph.get('title')
        content = paragraph.get('content')
        if (not content or not str(content).strip()) and title:
            dup = [t for t in title_list if t and title in t and t != title]
            if dup:
                return {'title': '', 'content': ''}
            return {'title': '', 'content': title}
        return paragraph


def get_split_model(
    filename: str,
    with_filter: bool = False,
    limit: int = 4096,
    patterns: Optional[List[str]] = None,
    *,
    prefer_md: bool = False,
) -> SplitModel:
    from .split_patterns import get_patterns_for_file
    pattern_list = get_patterns_for_file(filename, patterns, prefer_md=prefer_md)
    return SplitModel(pattern_list, with_filter=with_filter, limit=limit)


def paragraphs_from_split(
    content: str,
    filename: str,
    limit: int = 4096,
    with_filter: bool = False,
    patterns: Optional[List[str]] = None,
):
    """便捷方法：文本 → 段落列表"""
    model = get_split_model(
        filename, with_filter=with_filter, limit=limit, patterns=patterns,
    )
    return model.parse(content)
