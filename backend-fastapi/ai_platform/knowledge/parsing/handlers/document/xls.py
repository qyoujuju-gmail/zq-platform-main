"""XLS 文档解析"""
import io
import logging
import traceback
from typing import Callable, List, Optional

import xlrd

from ai_platform.knowledge.parsing.base import BaseDocumentHandler, handler_result_to_documents, match_file_ext
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)


def _row_to_md(row):
    return '| ' + ' | '.join(
        str(cell).replace('\n', '<br>').replace('|', '&#124;') for cell in row
    ) + ' |\n'


class XlsHandler(BaseDocumentHandler):
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        if not match_file_ext(file, '.xls'):
            return False
        buffer = get_buffer(file)
        try:
            return xlrd.inspect_format(content=buffer) == 'xls'
        except Exception:
            return False

    async def handle(self, file, get_buffer, *, limit=4096, with_filter=False, save_image=None, patterns=None) -> List[ParsedDocument]:
        buffer = get_buffer(file)
        results = []
        try:
            book = xlrd.open_workbook(file_contents=buffer)
            for sheet in book.sheets():
                if sheet.nrows == 0:
                    continue
                title_row = sheet.row_values(0)
                title_md = _row_to_md(title_row)
                title_md += '| ' + ' | '.join(['---'] * len(title_row)) + ' |\n'
                paragraphs, chunk = [], ''
                for r in range(1, sheet.nrows):
                    row_md = _row_to_md(sheet.row_values(r))
                    if not chunk:
                        chunk = title_md + row_md
                    elif len(chunk) + len(row_md) < limit:
                        chunk += row_md
                    else:
                        paragraphs.append({'title': '', 'content': chunk})
                        chunk = title_md + row_md
                if chunk:
                    paragraphs.append({'title': '', 'content': chunk})
                results.append({'name': sheet.name, 'content': paragraphs})
            return handler_result_to_documents(results, file.name)
        except Exception as e:
            logger.error(f'XLS 解析失败 {file.name}: {e}\n{traceback.format_exc()}')
            return [ParsedDocument(name=file.name, paragraphs=[])]
