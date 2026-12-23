"""
Handler 基类与 QA/Table 公共工具
"""
from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List, Optional

from .types import ImportMode, ParagraphDraft, ParseFile, ParsedDocument


def match_file_ext(file: ParseFile, *extensions: str) -> bool:
    """按文件名或 ParseFile.file_ext 匹配扩展名"""
    normalized = tuple(
        ext.lower() if ext.startswith('.') else f'.{ext.lower()}'
        for ext in extensions
    )
    if any(file.lower_name.endswith(ext) for ext in normalized):
        return True
    file_ext = (file.file_ext or '').lower()
    if file_ext and not file_ext.startswith('.'):
        file_ext = f'.{file_ext}'
    return file_ext in normalized


# QA 列名映射（参考  base_parse_qa_handle.py）
def get_title_row_index_dict(title_row_list: List) -> Dict[str, int]:
    title_row_index_dict: Dict[str, int] = {}
    if len(title_row_list) == 1:
        title_row_index_dict['content'] = 0
    elif len(title_row_list) == 2:
        title_row_index_dict['title'] = 0
        title_row_index_dict['content'] = 1
    else:
        title_row_index_dict['title'] = 0
        title_row_index_dict['content'] = 1
        title_row_index_dict['problem_list'] = 2
    for index, title_row in enumerate(title_row_list):
        title_row = '' if title_row is None else str(title_row)
        if title_row.startswith('分段标题'):
            title_row_index_dict['title'] = index
        elif title_row.startswith('分段内容'):
            title_row_index_dict['content'] = index
        elif title_row.startswith('问题'):
            title_row_index_dict['problem_list'] = index
    return title_row_index_dict


def get_row_value(row, title_row_index_dict: Dict[str, int], field: str):
    index = title_row_index_dict.get(field)
    if index is None:
        return None
    if (len(row) - 1) >= index:
        return row[index]
    return None


def handler_result_to_documents(
    raw: Any,
    default_name: str,
) -> List[ParsedDocument]:
    """将 handler 返回的 {name, content: [{title, content}]} 转为 ParsedDocument 列表"""
    if raw is None:
        return []
    if isinstance(raw, dict):
        items = [raw]
    elif isinstance(raw, list):
        items = raw
    else:
        return []
    docs = []
    for item in items:
        name = item.get('name') or default_name
        paragraphs = []
        for p in item.get('content') or item.get('paragraphs') or []:
            if isinstance(p, dict):
                paragraphs.append(ParagraphDraft(
                    title=str(p.get('title') or ''),
                    content=str(p.get('content') or ''),
                    problem_list=[
                        s for s in (
                            str(x.get('content') if isinstance(x, dict) else x)
                            for x in (p.get('problem_list') or [])
                        )
                        if s.strip()
                    ],
                ))
        docs.append(ParsedDocument(name=name, paragraphs=paragraphs))
    return docs


class BaseDocumentHandler(ABC):
    @abstractmethod
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        pass

    @abstractmethod
    async def handle(
        self,
        file: ParseFile,
        get_buffer: Callable,
        *,
        limit: int,
        with_filter: bool,
        save_image: Optional[Callable] = None,
        patterns: Optional[List[str]] = None,
    ) -> List[ParsedDocument]:
        pass


class BaseQAHandler(ABC):
    @abstractmethod
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        pass

    @abstractmethod
    async def handle(
        self,
        file: ParseFile,
        get_buffer: Callable,
        save_image: Optional[Callable] = None,
    ) -> List[ParsedDocument]:
        pass


class BaseTableHandler(ABC):
    @abstractmethod
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        pass

    @abstractmethod
    async def handle(
        self,
        file: ParseFile,
        get_buffer: Callable,
        save_image: Optional[Callable] = None,
    ) -> List[ParsedDocument]:
        pass
