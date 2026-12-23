"""QA XLSX 导入"""
import io
import logging
from typing import Callable, List, Optional

import openpyxl

from ai_platform.knowledge.parsing.base import BaseQAHandler, get_row_value, get_title_row_index_dict, handler_result_to_documents, match_file_ext
from ai_platform.knowledge.parsing.common import post_cell_image_ref, xlsx_embed_cells_images
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)


class XlsxQaHandler(BaseQAHandler):
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        return match_file_ext(file, '.xlsx')

    async def handle(self, file, get_buffer, save_image=None) -> List[ParsedDocument]:
        buffer = get_buffer(file)
        results = []
        try:
            image_dict = xlsx_embed_cells_images(buffer)
            if image_dict and save_image:
                await save_image(list(image_dict.values()))
            wb = openpyxl.load_workbook(io.BytesIO(buffer), read_only=True, data_only=True)
            for sheet in wb.worksheets:
                rows = list(sheet.iter_rows())
                if not rows:
                    continue
                title_row = [c.value for c in rows[0]]
                idx_map = get_title_row_index_dict(title_row)
                paragraphs = []
                for row in rows[1:]:
                    content_cell = get_row_value(row, idx_map, 'content')
                    if content_cell is None or content_cell.value is None:
                        continue
                    title_cell = get_row_value(row, idx_map, 'title')
                    problem_cell = get_row_value(row, idx_map, 'problem_list')
                    content = post_cell_image_ref(
                        str(content_cell.value),
                        image_dict,
                        lambda img: '![image](embedded)',
                    )
                    problems = [
                        {'content': p[:255]}
                        for p in str(problem_cell.value if problem_cell and problem_cell.value else '').split('\n')
                        if p.strip()
                    ]
                    paragraphs.append({
                        'title': str(title_cell.value if title_cell and title_cell.value else '')[:255],
                        'content': content[:102400],
                        'problem_list': problems,
                    })
                doc_name = file.name if len(wb.worksheets) == 1 else sheet.title
                results.append({'name': doc_name, 'content': paragraphs})
            wb.close()
            return handler_result_to_documents(results, file.name)
        except Exception as e:
            logger.error(f'QA XLSX 解析失败: {e}')
            return [ParsedDocument(name=file.name, paragraphs=[])]
