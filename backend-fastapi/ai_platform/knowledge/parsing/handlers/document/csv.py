"""CSV 文档解析"""
import csv
import io
import logging
import traceback
from typing import Callable, List, Optional

from charset_normalizer import detect

from ai_platform.knowledge.parsing.base import BaseDocumentHandler, handler_result_to_documents, match_file_ext
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)


def _post_cell(cell_value):
    return str(cell_value).replace('\n', '<br>').replace('|', '&#124;')


def _row_to_md(row):
    return '| ' + ' | '.join([_post_cell(c) if c is not None else '' for c in row]) + ' |\n'


class CsvHandler(BaseDocumentHandler):
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        return match_file_ext(file, '.csv')

    async def handle(self, file, get_buffer, *, limit=4096, with_filter=False, save_image=None, patterns=None) -> List[ParsedDocument]:
        buffer = get_buffer(file)
        paragraphs = []
        try:
            encoding = detect(buffer)['encoding'] or 'utf-8'
            reader = csv.reader(io.TextIOWrapper(io.BytesIO(buffer), encoding=encoding))
            try:
                title_row = next(reader)
            except StopIteration:
                return [ParsedDocument(name=file.name, paragraphs=[])]
            title_md = _row_to_md(title_row)
            title_md += '| ' + ' | '.join(['---'] * len(title_row)) + ' |\n'
            chunk = ''
            for row in reader:
                row_md = _row_to_md(row)
                if not chunk:
                    chunk = title_md + row_md
                elif len(chunk) + len(row_md) < limit:
                    chunk += row_md
                else:
                    paragraphs.append({'title': '', 'content': chunk})
                    chunk = title_md + row_md
            if chunk:
                paragraphs.append({'title': '', 'content': chunk})
            return handler_result_to_documents({'name': file.name, 'content': paragraphs}, file.name)
        except Exception as e:
            logger.error(f'CSV 解析失败 {file.name}: {e}\n{traceback.format_exc()}')
            return [ParsedDocument(name=file.name, paragraphs=[])]
