"""Table XLS 导入"""
import logging
from typing import Callable, List, Optional

import xlrd

from ai_platform.knowledge.parsing.base import BaseTableHandler, handler_result_to_documents, match_file_ext
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)


class XlsTableHandler(BaseTableHandler):
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        if not match_file_ext(file, '.xls'):
            return False
        try:
            return xlrd.inspect_format(content=get_buffer(file)) == 'xls'
        except Exception:
            return False

    async def handle(self, file, get_buffer, save_image=None) -> List[ParsedDocument]:
        buffer = get_buffer(file)
        results = []
        try:
            book = xlrd.open_workbook(file_contents=buffer)
            for sheet in book.sheets():
                if sheet.nrows == 0:
                    continue
                headers = sheet.row_values(0)
                paragraphs = []
                for r in range(1, sheet.nrows):
                    row = sheet.row_values(r)
                    pairs = [f'{headers[i]}: {row[i] if i < len(row) else ""}' for i in range(len(headers))]
                    paragraphs.append({'title': '', 'content': '; '.join(pairs)})
                results.append({'name': sheet.name, 'content': paragraphs})
            return handler_result_to_documents(results, file.name)
        except Exception as e:
            logger.error(f'Table XLS 解析失败: {e}')
            return [ParsedDocument(name=file.name, paragraphs=[])]
