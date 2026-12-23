"""Table CSV 导入"""
import csv
import io
import logging
from typing import Callable, List, Optional

from charset_normalizer import detect

from ai_platform.knowledge.parsing.base import BaseTableHandler, handler_result_to_documents, match_file_ext
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)


class CsvTableHandler(BaseTableHandler):
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        return match_file_ext(file, '.csv')

    async def handle(self, file, get_buffer, save_image=None) -> List[ParsedDocument]:
        buffer = get_buffer(file)
        try:
            encoding = detect(buffer)['encoding'] or 'utf-8'
            reader = csv.reader(io.TextIOWrapper(io.BytesIO(buffer), encoding=encoding))
            try:
                headers = next(reader)
            except StopIteration:
                return [ParsedDocument(name=file.name, paragraphs=[])]
            paragraphs = []
            for row in reader:
                pairs = []
                for i, h in enumerate(headers):
                    val = row[i] if i < len(row) else ''
                    pairs.append(f'{h}: {val}')
                paragraphs.append({'title': '', 'content': '; '.join(pairs)})
            return handler_result_to_documents({'name': file.name, 'content': paragraphs}, file.name)
        except Exception as e:
            logger.error(f'Table CSV 解析失败: {e}')
            return [ParsedDocument(name=file.name, paragraphs=[])]
