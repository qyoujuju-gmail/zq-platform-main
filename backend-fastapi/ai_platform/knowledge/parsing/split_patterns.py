"""
分段正则预设（对齐 MaxKB split_pattern）
"""
import re
from typing import List, Optional, Pattern

from .split_model import DEFAULT_MD_PATTERNS, DEFAULT_PATTERNS

SPLIT_PATTERN_PRESETS: dict[str, str] = {
    'h1': r'(?<=^)# .*|(?<=\n)# .*',
    'h2': r'(?<=\n)(?<!#)## (?!#).*|(?<=^)(?<!#)## (?!#).*',
    'h3': r'(?<=\n)(?<!#)### (?!#).*|(?<=^)(?<!#)### (?!#).*',
    'h4': r'(?<=\n)(?<!#)#### (?!#).*|(?<=^)(?<!#)#### (?!#).*',
    'h5': r'(?<=\n)(?<!#)##### (?!#).*|(?<=^)(?<!#)##### (?!#).*',
    'h6': r'(?<=\n)(?<!#)###### (?!#).*|(?<=^)(?<!#)###### (?!#).*',
    'dash': r'(?<! )- .*',
    'space': r'(?<! ) (?! )',
    'semicolon': r'(?<!；)；(?!；)',
    'comma': r'(?<!，)，(?!，)',
    'period': r'(?<!。)。(?!。)',
    'newline': r'(?<!\n)\n(?!\n)',
    'blank_line': r'(?<!\n)\n\n(?!\n)',
}


def list_split_patterns() -> List[dict]:
    """返回预设列表，label 为 i18n key"""
    return [
        {'key': key, 'label': f'ai-platform.knowledge.splitPattern.{key}', 'pattern': pattern}
        for key, pattern in SPLIT_PATTERN_PRESETS.items()
    ]


def _compile_pattern(value: str) -> Optional[Pattern]:
    if not value or not value.strip():
        return None
    try:
        return re.compile(value)
    except re.error:
        return None


def resolve_patterns(
    pattern_list: Optional[List[str]] = None,
    *,
    filename: str = '',
) -> Optional[List[Pattern]]:
    """
    将 preset key 或正则字符串解析为编译后的 pattern 列表。
    空列表/None 时返回 None，由调用方按文件类型使用默认 pattern。
    """
    if not pattern_list:
        return None

    compiled: List[Pattern] = []
    for item in pattern_list:
        if not item or not str(item).strip():
            continue
        key = str(item).strip()
        if key in SPLIT_PATTERN_PRESETS:
            pat = _compile_pattern(SPLIT_PATTERN_PRESETS[key])
        else:
            pat = _compile_pattern(key)
        if pat is not None:
            compiled.append(pat)

    return compiled or None


def get_patterns_for_file(
    filename: str,
    pattern_list: Optional[List[str]] = None,
    *,
    prefer_md: bool = False,
) -> List[Pattern]:
    """按用户 patterns 或文件扩展名返回最终 pattern 列表"""
    resolved = resolve_patterns(pattern_list, filename=filename)
    if resolved:
        return resolved
    name = (filename or '').lower()
    if prefer_md or name.endswith(('.md', '.markdown')):
        return DEFAULT_MD_PATTERNS
    return DEFAULT_PATTERNS
