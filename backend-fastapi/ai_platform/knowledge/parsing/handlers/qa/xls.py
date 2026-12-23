"""QA XLS 导入"""
import logging
from typing import Callable, List, Optional

import xlrd

from ai_platform.knowledge.parsing.base import BaseQAHandler, get_title_row_index_dict, handler_result_to_documents, match_file_ext
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)


class XlsQaHandler(BaseQAHandler):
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
                title_row = sheet.row_values(0)
                idx_map = get_title_row_index_dict(title_row)
                paragraphs = []
                for r in range(1, sheet.nrows):
                    row = sheet.row_values(r)
                    content_idx = idx_map.get('content')
                    if content_idx is None or content_idx >= len(row) or not str(row[content_idx]).strip():
                        continue
                    title_idx = idx_map.get('title')
                    problem_idx = idx_map.get('problem_list')
                    title = str(row[title_idx])[:255] if title_idx is not None and title_idx < len(row) else ''
                    content = str(row[content_idx])[:102400]
                    problems_raw = str(row[problem_idx]) if problem_idx is not None and problem_idx < len(row) else ''
                    problems = [{'content': p[:255]} for p in problems_raw.split('\n') if p.strip()]
                    paragraphs.append({'title': title, 'content': content, 'problem_list': problems})
                results.append({'name': sheet.name, 'content': paragraphs})
            return handler_result_to_documents(results, file.name)
        except Exception as e:
            logger.error(f'QA XLS 解析失败: {e}')
            return [ParsedDocument(name=file.name, paragraphs=[])]
