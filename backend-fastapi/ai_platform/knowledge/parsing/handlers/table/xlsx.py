"""Table XLSX 导入"""
import io
import logging
from typing import Callable, List, Optional

import openpyxl

from ai_platform.knowledge.parsing.base import BaseTableHandler, handler_result_to_documents, match_file_ext
from ai_platform.knowledge.parsing.common import post_cell_image_ref, xlsx_embed_cells_images
from ai_platform.knowledge.parsing.types import ParseFile, ParsedDocument

logger = logging.getLogger(__name__)


class XlsxTableHandler(BaseTableHandler):
    def support(self, file: ParseFile, get_buffer: Callable) -> bool:
        return match_file_ext(file, '.xlsx')

    async def handle(self, file, get_buffer, save_image=None) -> List[ParsedDocument]:
        buffer = get_buffer(file)
        results = []
        try:
            image_dict = xlsx_embed_cells_images(buffer)
            if image_dict and save_image:
                await save_image(list(image_dict.values()))
            wb = openpyxl.load_workbook(io.BytesIO(buffer), data_only=True)
            for sheetname in wb.sheetnames:
                ws = wb[sheetname]
                headers = []
                for idx, cell in enumerate(ws[1]):
                    headers.append(cell.value if cell.value is not None else f' col{idx + 1}')
                paragraphs = []
                for row in ws.iter_rows(min_row=2, values_only=False):
                    row_data = {}
                    for col_idx, cell in enumerate(row):
                        cell_value = cell.value
                        if cell_value is None:
                            for merged in ws.merged_cells.ranges:
                                if cell.coordinate in merged:
                                    cell_value = ws.cell(merged.min_row, merged.min_col).value
                                    break
                        if cell_value is None:
                            cell_value = ''
                        cell_value = post_cell_image_ref(
                            str(cell_value),
                            image_dict,
                            lambda img: '![image](embedded)',
                        )
                        if col_idx < len(headers):
                            row_data[headers[col_idx]] = cell_value
                    paragraphs.append({
                        'title': '',
                        'content': '; '.join(f'{k}: {v}' for k, v in row_data.items()),
                    })
                results.append({'name': sheetname, 'content': paragraphs})
            return handler_result_to_documents(results, file.name)
        except Exception as e:
            logger.error(f'Table XLSX 解析失败: {e}')
            return [ParsedDocument(name=file.name, paragraphs=[])]
