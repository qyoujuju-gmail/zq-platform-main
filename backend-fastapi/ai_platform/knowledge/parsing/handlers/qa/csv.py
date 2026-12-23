"""QA CSV 导入"""
import csv
import io
import logging
from typing import Callable, List, Optional

from charset_normalizer import detect

from ai_platform.knowledge.parsing.base import BaseQAHandler, get_row_value, get_title_row_index_dict, handler_result_to_documents, match_file_ext
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)


class CsvQaHandler(BaseQAHandler):
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        return match_file_ext(file, '.csv')

    async def handle(self, file, get_buffer, save_image=None) -> List[ParsedDocument]:
        buffer = get_buffer(file)
        try:
            encoding = detect(buffer)['encoding'] or 'utf-8'
            reader = csv.reader(io.TextIOWrapper(io.BytesIO(buffer), encoding=encoding))
            try:
                title_row = next(reader)
            except StopIteration:
                return [ParsedDocument(name=file.name, paragraphs=[])]
            idx_map = get_title_row_index_dict(title_row)
            paragraphs = []
            for row in reader:
                content_cell = get_row_value(row, idx_map, 'content')
                if content_cell is None or not str(content_cell).strip():
                    continue
                title_cell = get_row_value(row, idx_map, 'title')
                problem_cell = get_row_value(row, idx_map, 'problem_list')
                problems = [
                    {'content': p[:255]} for p in str(problem_cell or '').split('\n') if p.strip()
                ]
                paragraphs.append({
                    'title': str(title_cell or '')[:255],
                    'content': str(content_cell)[:102400],
                    'problem_list': problems,
                })
            return handler_result_to_documents({'name': file.name, 'content': paragraphs}, file.name)
        except Exception as e:
            logger.error(f'QA CSV 解析失败: {e}')
            return [ParsedDocument(name=file.name, paragraphs=[])]
