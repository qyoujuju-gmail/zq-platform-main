"""
文档解析数据类型
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class ImportMode(str, Enum):
    """导入模式"""
    DOCUMENT = 'document'
    QA = 'qa'
    TABLE = 'table'
    WEB = 'web'


@dataclass
class ParseFile:
    """解析用文件对象（解耦 FileManager）"""
    name: str
    buffer: bytes
    file_ext: str = ''
    mime_type: str = ''

    @property
    def lower_name(self) -> str:
        return self.name.lower()


@dataclass
class ParagraphDraft:
    """解析产出的段落草稿"""
    title: str = ''
    content: str = ''
    problem_list: List[str] = field(default_factory=list)
    page_number: Optional[int] = None
    extra_metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ParsedDocument:
    """解析产出的逻辑文档（ZIP/Excel 可能多个）"""
    name: str
    paragraphs: List[ParagraphDraft] = field(default_factory=list)
    source_meta: Dict[str, Any] = field(default_factory=dict)
    markdown_text: str = ''


@dataclass
class ParseResult:
    """解析层统一输出"""
    documents: List[ParsedDocument] = field(default_factory=list)
    images: List[str] = field(default_factory=list)
    parser_used: str = ''
    ocr_used: bool = False

    @property
    def is_empty(self) -> bool:
        if not self.documents:
            return True
        for doc in self.documents:
            if (doc.markdown_text or '').strip():
                return False
            for para in doc.paragraphs:
                if (para.content or '').strip():
                    return False
                if (para.title or '').strip():
                    return False
                if any(str(p).strip() for p in (para.problem_list or [])):
                    return False
        return True

    def primary_markdown(self) -> str:
        """合并为单文档 Markdown 文本（供旧分块路径使用）"""
        parts: List[str] = []
        for doc in self.documents:
            if doc.markdown_text:
                parts.append(doc.markdown_text)
                continue
            for para in doc.paragraphs:
                block = ''
                if para.title:
                    block += f"## {para.title}\n\n"
                block += para.content
                if block.strip():
                    parts.append(block)
        return '\n\n'.join(parts).strip()
