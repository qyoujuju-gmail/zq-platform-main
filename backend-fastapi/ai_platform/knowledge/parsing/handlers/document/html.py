"""HTML 文档解析"""
import logging
import re
import traceback
from typing import Callable, List, Optional

from charset_normalizer import detect

from ai_platform.knowledge.parsing.base import BaseDocumentHandler, handler_result_to_documents, match_file_ext
from ai_platform.knowledge.parsing.split_model import get_split_model
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)


def _get_encoding(buffer: bytes) -> str:
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(buffer, 'html.parser')
    for meta in soup.find_all('meta'):
        if meta.attrs and meta.attrs.get('charset'):
            return meta.attrs['charset']
    detected = detect(buffer)
    return detected['encoding'] or 'utf-8'


class HtmlHandler(BaseDocumentHandler):
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        return match_file_ext(file, '.html', '.htm')

    async def handle(self, file, get_buffer, *, limit=4096, with_filter=False, save_image=None, patterns=None) -> List[ParsedDocument]:
        from bs4 import BeautifulSoup
        from markdownify import markdownify
        buffer = get_buffer(file)
        try:
            encoding = _get_encoding(buffer)
            content = buffer.decode(encoding, errors='ignore')
            soup = BeautifulSoup(content, 'html.parser')
            for a in soup.find_all('a', href=re.compile('^#')):
                a.unwrap()
            md = markdownify(str(soup), heading_style='ATX')
            split_model = get_split_model(
                file.name, with_filter=with_filter, limit=limit, patterns=patterns, prefer_md=True,
            )
            raw = {'name': file.name, 'content': split_model.parse(md)}
            return handler_result_to_documents(raw, file.name)
        except Exception as e:
            logger.error(f'HTML 解析失败 {file.name}: {e}\n{traceback.format_exc()}')
            return [ParsedDocument(name=file.name, paragraphs=[])]
